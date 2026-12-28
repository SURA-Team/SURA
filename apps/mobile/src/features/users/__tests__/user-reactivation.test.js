// Modelo do formulário da reativação (SPEC-016, data-model.md, seção 3; research
// D10 e D11).
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "chave-gerada") }));

const { ApiRequestError } = require("@/services/http/errors");
const {
  EMPTY_REACTIVATION_FORM,
  FORBIDDEN_DIALOG,
  OFFLINE_MESSAGE,
  REACTIVATION_OUTCOME,
  changeReactivationField,
  clearReactivationErrors,
  confirmReactivation,
  getConfirmationTexts,
  getReactivatedNotice,
  getReactivationOutcome,
  isReactivationDirty,
  toReactivationInput,
  validateReactivation,
} = require("../user-reactivation");

const FABIO = { id: "user-39", name: "Fábio Siqueira" };
const FILLED = { propertyId: "p1", sectorId: "s1", jobTitleId: "j1", idempotencyKey: null };
const NAMES = { propertyName: "Rede Andrade Manaus", sectorName: "Recepção" };

const outcomeOf = (code, status, details) =>
  getReactivationOutcome(new ApiRequestError(code, { code, status, details }), FABIO, NAMES);

describe("campos do vínculo (cenário 1.1)", () => {
  it("sem nada escolhido, pede os três campos (USR 16.10)", () => {
    expect(validateReactivation(EMPTY_REACTIVATION_FORM)).toEqual({
      propertyId: "Escolha a propriedade.",
      sectorId: "Escolha o setor.",
      jobTitleId: "Escolha o cargo.",
    });
    expect(validateReactivation({ ...FILLED, jobTitleId: "" })).toEqual({
      jobTitleId: "Escolha o cargo.",
    });
    expect(validateReactivation(FILLED)).toEqual({});
  });

  it("trocar a propriedade limpa setor e cargo; trocar o setor limpa só o cargo", () => {
    expect(changeReactivationField(FILLED, "propertyId", "p2")).toMatchObject({
      propertyId: "p2",
      sectorId: "",
      jobTitleId: "",
    });
    expect(changeReactivationField(FILLED, "sectorId", "s2")).toMatchObject({
      propertyId: "p1",
      sectorId: "s2",
      jobTitleId: "",
    });
  });

  it("a troca da propriedade tira também o erro do cargo que ela limpou", () => {
    const next = changeReactivationField(FILLED, "propertyId", "p2");

    expect(
      clearReactivationErrors({ jobTitleId: { message: "erro" } }, "propertyId", FILLED, next),
    ).toEqual({});
  });

  it("só fica com alterações quando há algo escolhido", () => {
    expect(isReactivationDirty(EMPTY_REACTIVATION_FORM)).toBe(false);
    expect(isReactivationDirty({ ...EMPTY_REACTIVATION_FORM, idempotencyKey: "k" })).toBe(false);
    expect(isReactivationDirty({ ...EMPTY_REACTIVATION_FORM, propertyId: "p1" })).toBe(true);
  });

  it("o corpo leva só o `officialLink`, sem a chave", () => {
    expect(toReactivationInput({ ...FILLED, idempotencyKey: "k" })).toEqual({
      officialLink: { propertyId: "p1", sectorId: "s1", jobTitleId: "j1" },
    });
  });
});

describe("chave idempotente (cenário 2.4, research D10)", () => {
  it("nasce na confirmação, com o UUID do expo-crypto", () => {
    expect(EMPTY_REACTIVATION_FORM.idempotencyKey).toBeNull();
    expect(confirmReactivation(FILLED).idempotencyKey).toBe("chave-gerada");
  });

  it("confirmar de novo sem editar mantém a mesma chave", () => {
    const newKey = jest.fn(() => "outra");
    const confirmed = { ...FILLED, idempotencyKey: "k1" };

    expect(confirmReactivation(confirmed, newKey)).toBe(confirmed);
    expect(newKey).not.toHaveBeenCalled();
  });

  it("uma edição a descarta; escolher o mesmo valor, não", () => {
    const confirmed = { ...FILLED, idempotencyKey: "k1" };

    expect(changeReactivationField(confirmed, "jobTitleId", "j2").idempotencyKey).toBeNull();
    expect(changeReactivationField(confirmed, "jobTitleId", "j1")).toBe(confirmed);
  });
});

describe("textos da confirmação e do aviso (cenário 1.1)", () => {
  it("citam o vínculo na forma da DEC-078 q1, sem gênero", () => {
    expect(
      getConfirmationTexts(FABIO, {
        property: { name: "Rede Andrade Manaus" },
        sector: { name: "Recepção" },
        jobTitle: { name: "Recepcionista" },
      }),
    ).toEqual({
      title: "Reativar Fábio Siqueira?",
      description:
        "O usuário volta a ter acesso como Recepcionista no setor Recepção, na propriedade Rede Andrade Manaus. Uma nova senha temporária será enviada por e-mail.",
    });
    expect(getReactivatedNotice(FABIO)).toBe(
      "O acesso de Fábio Siqueira foi reativado. A senha temporária foi enviada por e-mail.",
    );
  });
});

describe("resultado de cada resposta (research D11)", () => {
  it("cenário 2.1: `USER_INVALID_STATE` avisa que já está ativo (USR 16.12)", () => {
    expect(outcomeOf("USER_INVALID_STATE", 409)).toEqual({
      type: REACTIVATION_OUTCOME.ALREADY_ACTIVE,
      dialog: {
        iconName: "info",
        title: "Este usuário já está ativo",
        description: "O acesso de Fábio Siqueira já está ativo. Nada foi alterado.",
        actionLabel: "Voltar aos detalhes",
      },
    });
  });

  it("cenário 1.5: sem nome, não diz que já está ativo, porque o cadastro pode estar pendente", () => {
    const error = new ApiRequestError("x", { code: "USER_INVALID_STATE", status: 409 });

    expect(getReactivationOutcome(error, { email: "debora.campos@gmail.com" })).toEqual({
      type: REACTIVATION_OUTCOME.ALREADY_ACTIVE,
      dialog: {
        iconName: "info",
        title: "Ação indisponível",
        description: "Esta ação não está disponível para a situação atual do usuário.",
        actionLabel: "Voltar aos detalhes",
      },
    });
  });

  it.each([
    ["propertyId", "Escolha a propriedade."],
    ["sectorId", "Este setor não está ativo na propriedade Rede Andrade Manaus. Escolha outro."],
    ["jobTitleId", "Este cargo não faz parte do setor Recepção. Escolha outro."],
  ])("cenário 2.2: a recusa de `%s` vai ao campo (USR 16.11)", (field, message) => {
    expect(outcomeOf("VALIDATION_ERROR", 400, { field })).toEqual({
      type: REACTIVATION_OUTCOME.FIELD,
      field,
      message,
    });
  });

  it("cenário 2.2: cargo sem perfil vai ao campo Cargo com o texto do convite (DEC-108 q2)", () => {
    expect(outcomeOf("JOB_TITLE_WITHOUT_ROLES", 409)).toEqual({
      type: REACTIVATION_OUTCOME.FIELD,
      field: "jobTitleId",
      message:
        "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos.",
      showJobTitleRolesLink: true,
    });
  });

  it("cenário 2.3: `FORBIDDEN` não mostra o nome técnico da permissão (USR 16.15)", () => {
    const outcome = outcomeOf("FORBIDDEN", 403, {
      requiredPermission: "users.users.reactivate",
    });

    expect(outcome).toEqual({ type: REACTIVATION_OUTCOME.FORBIDDEN, dialog: FORBIDDEN_DIALOG });
    expect(JSON.stringify(outcome)).not.toContain("users.users.reactivate");
  });

  it("`USER_NOT_FOUND` leva ao estado de usuário não encontrado", () => {
    expect(outcomeOf("USER_NOT_FOUND", 404)).toEqual({ type: REACTIVATION_OUTCOME.NOT_FOUND });
  });

  it.each([
    ["SERVICE_UNAVAILABLE", 503, undefined],
    ["INTERNAL_SERVER_ERROR", 500, undefined],
    ["VALIDATION_ERROR", 400, { field: "Idempotency-Key" }],
  ])("cenário 2.4: `%s` (%s) pode ser repetido com a mesma chave (USR 16.13)", (code, status, details) => {
    const outcome = outcomeOf(code, status, details);

    expect(outcome).toEqual({
      type: REACTIVATION_OUTCOME.UNAVAILABLE,
      dialog: {
        iconName: "alert-triangle",
        title: "Não foi possível concluir agora",
        description:
          "A reativação não foi concluída e o acesso de Fábio Siqueira continua inativo. Você pode tentar novamente sem problema.",
        actionLabel: "Tentar novamente",
      },
    });
  });

  it("cenário 2.4: só `IDEMPOTENCY_KEY_REUSED` pede uma chave nova", () => {
    expect(outcomeOf("IDEMPOTENCY_KEY_REUSED", 409)).toMatchObject({
      type: REACTIVATION_OUTCOME.UNAVAILABLE,
      renewKey: true,
    });
  });

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])("cenário 2.4: `%s` mostra a faixa (USR 16.16)", (code) => {
    expect(outcomeOf(code, 0)).toEqual({
      type: REACTIVATION_OUTCOME.OFFLINE,
      message: OFFLINE_MESSAGE,
    });
  });
});
