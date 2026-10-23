const {
  EMPTY_INVITATION_VALUES,
  INVITATION_FEEDBACK,
  applyInvitationScope,
  changeInvitationField,
  describeLockedFields,
  clearChangedFieldErrors,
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

  it("indica cada campo ausente com a mensagem do USR 02.8", () => {
    expect(validateInvitationForm(EMPTY_INVITATION_VALUES, { today: TODAY })).toEqual({
      email: "Informe um e-mail válido.",
      propertyId: "Selecione a propriedade.",
      sectorId: "Selecione o setor.",
      jobTitleId: "Selecione o cargo.",
      admissionDate: "Informe a data de admissão.",
    });
  });

  it.each(["31/12/1999", "21/10/2026", "99/99/9999"])("recusa a data %s", (admissionDate) => {
    expect(validateInvitationForm({ ...VALID, admissionDate }, { today: TODAY })).toEqual({
      admissionDate: "Informe uma data entre 01/01/2000 e hoje.",
    });
  });

  it.each(["01/01/2000", "20/10/2026"])("aceita o limite %s", (admissionDate) => {
    expect(validateInvitationForm({ ...VALID, admissionDate }, { today: TODAY })).toEqual({});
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
    expect(describeLockedFields({ propertyId: "p" })).toBe(
      "Você só pode convidar para a propriedade do seu escopo.",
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
  it.each([
    ["USER_EMAIL_ALREADY_IN_USE", "error", "Este e-mail já tem um acesso na rede."],
    ["USER_INVITATION_ALREADY_PENDING", "warning", "Já existe um convite pendente para este e-mail."],
    ["USER_EMAIL_BELONGS_TO_INACTIVE_USER", "warning", "Este e-mail pertence a um usuário inativo."],
  ])("%s destaca o e-mail", (code, tone, message) => {
    expect(getInvitationErrorFeedback({ code })).toEqual(
      expect.objectContaining({ type: INVITATION_FEEDBACK.FIELD, field: "email", tone, message }),
    );
  });

  it("oferece o link para os convites pendentes", () => {
    expect(
      getInvitationErrorFeedback({ code: "USER_INVITATION_ALREADY_PENDING" })
        .showPendingInvitationsLink,
    ).toBe(true);
  });

  it("leva o VALIDATION_ERROR ao campo do contrato", () => {
    expect(
      getInvitationErrorFeedback({
        code: "VALIDATION_ERROR",
        details: { field: "officialLink.jobTitleId" },
      }),
    ).toEqual(
      expect.objectContaining({
        field: "jobTitleId",
        message: "Este cargo não pertence ao setor escolhido.",
      }),
    );
  });

  // TASK-USER-019: repetir o envio seria recusado de novo, então não é falha
  // de conexão.
  it("leva o JOB_TITLE_WITHOUT_ROLES ao cargo, com o link para os perfis", () => {
    expect(getInvitationErrorFeedback({ code: "JOB_TITLE_WITHOUT_ROLES" })).toEqual({
      type: INVITATION_FEEDBACK.FIELD,
      field: "jobTitleId",
      tone: "error",
      message:
        "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos.",
      showJobTitleRolesLink: true,
    });
  });

  it("trata indisponibilidade e falha de conexão como não enviado", () => {
    expect(getInvitationErrorFeedback({ code: "SERVICE_UNAVAILABLE" }).type).toBe(
      INVITATION_FEEDBACK.UNAVAILABLE,
    );
    expect(getInvitationErrorFeedback(new Error("rede")).type).toBe(
      INVITATION_FEEDBACK.UNAVAILABLE,
    );
    expect(getInvitationErrorFeedback({ code: "FORBIDDEN" }).type).toBe(
      INVITATION_FEEDBACK.FORBIDDEN,
    );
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
