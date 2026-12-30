const {
  EMPTY_INVITATION_VALUES,
  INVITATION_FEEDBACK,
  applyInvitationScope,
  changeInvitationField,
  describeLockedFields,
  clearChangedFieldErrors,
  getAdmissionDateLimits,
  getInvitationErrorFeedback,
  getLockedFields,
  isInvitationDirty,
  maskDate,
  parseDisplayDate,
  requiresAdmissionYearConfirmation,
  toInvitationInput,
  validateInvitationForm,
} = require("../invitation-form-model");

const TODAY = "2026-10-20";

const VALID = Object.freeze({
  email: " Novo@Exemplo.com ",
  propertyId: "property-4",
  sectorId: "sector-recepcao",
  jobTitleId: "job-title-recepcionista",
  admissionDate: "14/10/2026",
});

describe("datas", () => {
  it("mascara enquanto digita", () => {
    expect(maskDate("1")).toBe("1");
    expect(maskDate("1410")).toBe("14/10");
    expect(maskDate("14102026999")).toBe("14/10/2026");
  });

  it("converte só datas que existem", () => {
    expect(parseDisplayDate("14/10/2026")).toBe("2026-10-14");
    expect(parseDisplayDate("31/02/2026")).toBeNull();
    expect(parseDisplayDate("14/10/26")).toBeNull();
  });
});

describe("validateInvitationForm", () => {
  it("aceita os cinco campos válidos", () => {
    expect(validateInvitationForm(VALID, { today: TODAY })).toEqual({});
  });

  it("sem propriedade, marca só ela entre os campos de onde trabalha (USR 15.24)", () => {
    expect(validateInvitationForm(EMPTY_INVITATION_VALUES, { today: TODAY })).toEqual({
      email: "Informe um e-mail válido.",
      propertyId: "Escolha a propriedade.",
      admissionDate: "Informe a data de admissão.",
    });
    expect(
      validateInvitationForm(
        { ...VALID, propertyId: "", sectorId: "", jobTitleId: "" },
        { today: TODAY },
      ),
    ).toEqual({ propertyId: "Escolha a propriedade." });
  });

  it("sem setor, marca o setor e não o cargo", () => {
    expect(
      validateInvitationForm({ ...VALID, sectorId: "", jobTitleId: "" }, { today: TODAY }),
    ).toEqual({ sectorId: "Escolha o setor." });
  });

  it("com propriedade e setor, marca o cargo ausente (USR 15.23)", () => {
    expect(validateInvitationForm({ ...VALID, jobTitleId: "" }, { today: TODAY })).toEqual({
      jobTitleId: "Escolha o cargo.",
    });
  });

  it.each(["31/12/1999", "21/10/2026", "99/99/9999"])("recusa a data %s", (admissionDate) => {
    expect(validateInvitationForm({ ...VALID, admissionDate }, { today: TODAY })).toEqual({
      admissionDate: "Use uma data entre 01/01/2000 e hoje.",
    });
  });

  it.each(["01/01/2000", "20/10/2026"])("aceita o limite %s", (admissionDate) => {
    expect(validateInvitationForm({ ...VALID, admissionDate }, { today: TODAY })).toEqual({});
  });

  it("o calendário tem os mesmos limites, de 01/01/2000 até hoje", () => {
    const now = new Date(2026, 9, 20, 15, 30);

    expect(getAdmissionDateLimits(now)).toEqual({
      minimumDate: new Date(2000, 0, 1),
      maximumDate: now,
    });
  });
});

describe("requiresAdmissionYearConfirmation", () => {
  it("pede confirmação só com ano diferente do atual", () => {
    expect(requiresAdmissionYearConfirmation("14/10/2026", { today: TODAY })).toBe(false);
    expect(requiresAdmissionYearConfirmation("14/10/2025", { today: TODAY })).toBe(true);
  });
});

describe("escopo e campos dependentes", () => {
  const scope = { propertyId: "property-1", sectorId: "sector-financeiro" };

  it("preenche e trava o que o escopo fixa", () => {
    expect(applyInvitationScope(EMPTY_INVITATION_VALUES, scope)).toEqual(
      expect.objectContaining(scope),
    );
    expect(getLockedFields(scope)).toEqual({ propertyId: true, sectorId: true });
    expect(getLockedFields({})).toEqual({ propertyId: false, sectorId: false });
    expect(describeLockedFields(scope)).toBe(
      "Você só pode convidar para a sua propriedade e o seu setor.",
    );
    expect(describeLockedFields({ propertyId: "p" })).toBe(
      "Você só pode convidar para a sua propriedade.",
    );
    expect(describeLockedFields({})).toBe("");
  });

  it("trocar a propriedade limpa setor e cargo; trocar o setor limpa o cargo", () => {
    const afterProperty = changeInvitationField(VALID, "propertyId", "property-8");
    expect(afterProperty).toEqual(expect.objectContaining({ sectorId: "", jobTitleId: "" }));

    const afterSector = changeInvitationField(VALID, "sectorId", "sector-copa");
    expect(afterSector).toEqual(
      expect.objectContaining({ propertyId: "property-4", jobTitleId: "" }),
    );
  });

  it("não limpa o setor travado", () => {
    const values = applyInvitationScope(EMPTY_INVITATION_VALUES, { sectorId: "sector-financeiro" });
    const next = changeInvitationField(values, "propertyId", "property-1", {
      sectorId: "sector-financeiro",
    });

    expect(next.sectorId).toBe("sector-financeiro");
  });

  it("considera sujo só o que foi alterado além do escopo", () => {
    const initial = applyInvitationScope(EMPTY_INVITATION_VALUES, scope);

    expect(isInvitationDirty(initial, initial)).toBe(false);
    expect(isInvitationDirty({ ...initial, email: "a" }, initial)).toBe(true);
  });
});

describe("toInvitationInput", () => {
  it("envia só e-mail normalizado, vínculo e data, sem gestor nem senha", () => {
    expect(toInvitationInput(VALID)).toEqual({
      email: "novo@exemplo.com",
      officialLink: {
        propertyId: "property-4",
        sectorId: "sector-recepcao",
        jobTitleId: "job-title-recepcionista",
      },
      admissionDate: "2026-10-14",
    });
  });
});

describe("getInvitationErrorFeedback", () => {
  const NAMES = { propertyName: "Hotel Batel", sectorName: "Recepção" };
  const refused = (field) => ({ code: "VALIDATION_ERROR", status: 400, details: { field } });

  it.each([
    ["USER_EMAIL_ALREADY_IN_USE", "Este e-mail já tem uma conta no SURA."],
    ["USER_INVITATION_ALREADY_PENDING", "Já existe um convite pendente para este e-mail."],
    ["USER_EMAIL_BELONGS_TO_INACTIVE_USER", "Este e-mail pertence a um usuário inativo."],
  ])("%s destaca o e-mail", (code, message) => {
    expect(getInvitationErrorFeedback({ code, status: 409 })).toEqual(
      expect.objectContaining({ type: INVITATION_FEEDBACK.FIELD, field: "email", message }),
    );
  });

  it("oferece o link para os convites pendentes só no convite pendente", () => {
    const link = (code) => getInvitationErrorFeedback({ code }).showPendingInvitationsLink;

    expect(link("USER_INVITATION_ALREADY_PENDING")).toBe(true);
    expect(link("USER_EMAIL_ALREADY_IN_USE")).toBeUndefined();
    expect(link("USER_EMAIL_BELONGS_TO_INACTIVE_USER")).toBeUndefined();
  });

  it("no usuário inativo, orienta a reativar em vez de convidar de novo", () => {
    expect(getInvitationErrorFeedback({ code: "USER_EMAIL_BELONGS_TO_INACTIVE_USER" }).hint).toBe(
      "Para devolver o acesso, reative o usuário em vez de convidar de novo.",
    );
  });

  it.each([
    ["email", "email", "Informe um e-mail válido."],
    ["propertyId", "propertyId", "Escolha a propriedade."],
    [
      "sectorId",
      "sectorId",
      "Este setor não está ativo na propriedade Hotel Batel. Escolha outro.",
    ],
    [
      "jobTitleId",
      "jobTitleId",
      "Este cargo não faz parte do setor Recepção. Escolha outro.",
    ],
    ["admissionDate", "admissionDate", "Use uma data entre 01/01/2000 e hoje."],
  ])("leva a recusa de `%s` ao campo %s", (contractField, field, message) => {
    expect(getInvitationErrorFeedback(refused(contractField), NAMES)).toEqual({
      type: INVITATION_FEEDBACK.FIELD,
      field,
      message,
    });
  });

  it("sem os nomes, a recusa do setor e do cargo continua legível", () => {
    expect(getInvitationErrorFeedback(refused("sectorId")).message).toBe(
      "Este setor não está ativo nesta propriedade. Escolha outro.",
    );
    expect(getInvitationErrorFeedback(refused("jobTitleId")).message).toBe(
      "Este cargo não faz parte do setor escolhido. Escolha outro.",
    );
  });

  it("trata o campo desconhecido como falha no envio", () => {
    expect(getInvitationErrorFeedback(refused("outro")).type).toBe(INVITATION_FEEDBACK.UNAVAILABLE);
  });

  // TASK-USER-019: repetir o envio seria recusado de novo, então não é falha
  // de conexão.
  it("leva o JOB_TITLE_WITHOUT_ROLES ao cargo, com o link para os perfis", () => {
    expect(getInvitationErrorFeedback({ code: "JOB_TITLE_WITHOUT_ROLES" })).toEqual({
      type: INVITATION_FEEDBACK.FIELD,
      field: "jobTitleId",
      message:
        "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos.",
      showJobTitleRolesLink: true,
    });
  });

  it("separa a falta de internet da falha no envio e da falta de permissão", () => {
    const typeOf = (error) => getInvitationErrorFeedback(error).type;

    expect(typeOf({ code: "NETWORK_ERROR", status: 0 })).toBe(INVITATION_FEEDBACK.OFFLINE);
    expect(typeOf({ code: "REQUEST_TIMEOUT" })).toBe(INVITATION_FEEDBACK.OFFLINE);
    expect(typeOf({ code: "SERVICE_UNAVAILABLE", status: 503 })).toBe(
      INVITATION_FEEDBACK.UNAVAILABLE,
    );
    expect(typeOf(new Error("inesperado"))).toBe(INVITATION_FEEDBACK.UNAVAILABLE);
    expect(typeOf({ code: "FORBIDDEN", status: 403 })).toBe(INVITATION_FEEDBACK.FORBIDDEN);
  });
});

describe("clearChangedFieldErrors", () => {
  const values = {
    email: "novo@gmail.com",
    propertyId: "property-1",
    sectorId: "sector-1",
    jobTitleId: "job-title-1",
    admissionDate: "14/10/2026",
  };
  const errors = { jobTitleId: { message: "Este cargo ainda não tem perfil." } };

  it("tira o erro do cargo quando a troca do setor limpa o cargo", () => {
    const next = { ...values, sectorId: "sector-2", jobTitleId: "" };

    expect(clearChangedFieldErrors(errors, "sectorId", values, next)).toEqual({});
  });

  it("mantém o erro do cargo quando outro campo muda sem tocar nele", () => {
    const next = { ...values, admissionDate: "15/10/2026" };

    expect(clearChangedFieldErrors(errors, "admissionDate", values, next)).toBe(errors);
  });
});
