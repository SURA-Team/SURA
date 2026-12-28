const {
  EMPTY_REGISTRATION,
  MESSAGES,
  REGISTRATION_FEEDBACK,
  STEP,
  describeState,
  formatRegistrationStep,
  getRegistrationErrorFeedback,
  isPostalCodeComplete,
  maskCpf,
  maskPhone,
  maskPostalCode,
  toRegistrationInput,
  validateAddressStep,
  validateDataStep,
} = require("../registration-form-model");
const {
  NEW_PASSWORD_FEEDBACK,
  NEW_PASSWORD_MESSAGES,
  getNewPasswordErrorFeedback,
  validateNewPasswordForm,
} = require("../new-password-model");

const FILLED = Object.freeze({
  ...EMPTY_REGISTRATION,
  firstName: "Marina",
  lastName: "Souza",
  phone: "(41) 99999-8888",
  cpf: "529.982.247-25",
  postalCode: "80010-000",
  street: "Rua XV de Novembro",
  district: "Centro",
  state: "PR",
  city: "Curitiba",
  number: "1200",
});

describe("máscaras", () => {
  it("formatam enquanto se digita", () => {
    expect(maskPhone("41999998888")).toBe("(41) 99999-8888");
    expect(maskPhone("4133334444")).toBe("(41) 3333-4444");
    // Prefixo +55, colado ou digitado (SPEC-021, US2); sem o "+", 55 é DDD.
    expect(maskPhone("+55 41 99999-8888")).toBe("(41) 99999-8888");
    expect(maskPhone("+5541999998888")).toBe("(41) 99999-8888");
    expect(maskPhone("+")).toBe("+");
    expect(maskPhone("+55")).toBe("+55");
    expect(maskPhone("+554")).toBe("(4");
    expect(maskPhone("55999998888")).toBe("(55) 99999-8888");
    expect(maskCpf("52998224725")).toBe("529.982.247-25");
    expect(maskCpf("5299")).toBe("529.9");
    expect(maskPostalCode("80010000")).toBe("80010-000");
  });
});

describe("validação das etapas", () => {
  it("aceita os dados completos", () => {
    expect(validateDataStep(FILLED)).toEqual({});
    expect(validateAddressStep(FILLED)).toEqual({});
  });

  it("indica cada campo da etapa Dados com a mensagem dos USR 17.03 e 17.04", () => {
    expect(validateDataStep({ ...EMPTY_REGISTRATION, cpf: "111.111.111-11", phone: "9999" })).toEqual({
      firstName: "Informe seu nome.",
      lastName: "Informe seu sobrenome.",
      phone: MESSAGES.PHONE,
      cpf: MESSAGES.CPF,
    });
  });

  // SPEC-021, história 2, cenário 1: DDD da lista da Anatel e o 9 do celular.
  it.each(["(20) 99999-8888", "(41) 89999-8888", "(01) 3333-4444", "(41) 9999-888"])(
    "recusa o telefone %p e bloqueia o avanço",
    (phone) => {
      expect(validateDataStep({ ...FILLED, phone })).toEqual({ phone: "Informe um telefone com DDD." });
    },
  );

  it.each(["(41) 99999-8888", "(41) 3333-4444", "(55) 99999-8888"])("aceita o telefone %p", (phone) => {
    expect(validateDataStep({ ...FILLED, phone })).toEqual({});
  });

  // SPEC-021, história 3, cenários 1, 2 e 5.
  it.each(["8001-000", "8001A-000", "80010-0000"])("recusa o CEP %p e não o consulta", (postalCode) => {
    expect(validateAddressStep({ ...FILLED, postalCode })).toEqual({
      postalCode: MESSAGES.POSTAL_CODE_INVALID,
    });
    expect(isPostalCodeComplete(postalCode)).toBe(false);
  });

  it("consulta o CEP de 8 dígitos e aceita o que o ViaCEP não encontra", () => {
    expect(isPostalCodeComplete("80010-000")).toBe(true);
    // CEP de formato válido, com o endereço digitado à mão.
    expect(validateAddressStep({ ...FILLED, postalCode: "00000-000" })).toEqual({});
  });

  it("exige CEP completo, Estado e Cidade, separados (USR 17.08; T080)", () => {
    expect(
      validateAddressStep({ ...FILLED, postalCode: "8001", state: "", city: " " }),
    ).toEqual({
      postalCode: "Confira o CEP: são 8 números.",
      state: MESSAGES.REQUIRED,
      city: MESSAGES.REQUIRED,
    });
    expect(validateAddressStep({ ...FILLED, state: "XX" })).toEqual({ state: MESSAGES.REQUIRED });
  });
});

describe("toRegistrationInput", () => {
  it("monta o corpo do contrato, só com dígitos e opcionais preenchidos", () => {
    expect(toRegistrationInput(FILLED, "file-1")).toEqual({
      firstName: "Marina",
      lastName: "Souza",
      cpf: "52998224725",
      phone: "+5541999998888",
      address: {
        postalCode: "80010000",
        street: "Rua XV de Novembro",
        district: "Centro",
        city: "Curitiba",
        state: "PR",
        number: "1200",
      },
      photoFileId: "file-1",
    });
  });
});

describe("getRegistrationErrorFeedback", () => {
  it("CPF já usado volta à etapa Dados, sem o link para entrar (DEC-074 q1)", () => {
    expect(getRegistrationErrorFeedback({ code: "USER_CPF_ALREADY_IN_USE" })).toEqual({
      type: REGISTRATION_FEEDBACK.FIELD,
      errors: { cpf: "Este CPF já tem uma conta na rede." },
      step: STEP.DATA,
      showNotice: false,
    });
  });

  it("sem `fields`, leva o VALIDATION_ERROR à etapa do único `field`", () => {
    expect(
      getRegistrationErrorFeedback({ code: "VALIDATION_ERROR", details: { field: "address.state" } }),
    ).toEqual({
      type: REGISTRATION_FEEDBACK.FIELD,
      errors: { state: MESSAGES.REQUIRED },
      step: STEP.ADDRESS,
      showNotice: false,
      photoRejected: false,
    });
  });

  // SPEC-017, US2, cenário 5 (T019): todos os campos marcados, a primeira etapa
  // com campo e o aviso do USR 17.06 com campos em mais de uma etapa.
  it("com `fields` em Dados e Endereço, marca todos, abre Dados e pede o aviso", () => {
    expect(
      getRegistrationErrorFeedback({
        code: "VALIDATION_ERROR",
        details: {
          field: "address.postalCode",
          fields: ["address.postalCode", "phone", "address.city", "photoFileId"],
        },
      }),
    ).toEqual({
      type: REGISTRATION_FEEDBACK.FIELD,
      errors: {
        postalCode: "Confira o CEP: são 8 números.",
        phone: "Informe um telefone com DDD.",
        city: MESSAGES.REQUIRED,
      },
      step: STEP.DATA,
      showNotice: true,
      // A foto recusada entra na lista, sem mensagem de campo (D2).
      photoRejected: true,
    });
  });

  it("só `photoFileId` recusado leva ao Perfil no estado recusado, sem aviso nem campo (T057)", () => {
    expect(
      getRegistrationErrorFeedback({ code: "VALIDATION_ERROR", details: { field: "photoFileId" } }),
    ).toEqual({
      type: REGISTRATION_FEEDBACK.FIELD,
      errors: {},
      step: STEP.PHOTO,
      showNotice: false,
      photoRejected: true,
    });
  });

  it("com `fields` numa etapa só, não pede o aviso", () => {
    expect(
      getRegistrationErrorFeedback({
        code: "VALIDATION_ERROR",
        details: { field: "firstName", fields: ["firstName", "lastName"] },
      }),
    ).toEqual(
      expect.objectContaining({
        errors: { firstName: "Informe seu nome.", lastName: "Informe seu sobrenome." },
        step: STEP.DATA,
        showNotice: false,
      }),
    );
  });

  it("indisponibilidade e falha de conexão mantêm os dados para tentar de novo", () => {
    expect(getRegistrationErrorFeedback({ code: "SERVICE_UNAVAILABLE" }).type).toBe(
      REGISTRATION_FEEDBACK.UNAVAILABLE,
    );
    expect(getRegistrationErrorFeedback(new Error("rede")).type).toBe(REGISTRATION_FEEDBACK.UNAVAILABLE);
    expect(getRegistrationErrorFeedback({ code: "USER_INVALID_STATE" }).type).toBe(
      REGISTRATION_FEEDBACK.ALREADY_ACTIVE,
    );
  });

  it("o limite de recusas por CPF leva a Dados; outro 429 é indisponibilidade (T033, ADR-057)", () => {
    expect(
      getRegistrationErrorFeedback({ status: 429, code: "USER_CPF_ATTEMPTS_EXCEEDED", retryAfterSeconds: 60 }),
    ).toEqual({ type: REGISTRATION_FEEDBACK.CPF_ATTEMPTS, step: STEP.DATA });
    expect(getRegistrationErrorFeedback({ status: 429, code: "RATE_LIMIT_EXCEEDED" }).type).toBe(
      REGISTRATION_FEEDBACK.UNAVAILABLE,
    );
  });

  // FR-009 e SC-005 (T074): nenhum texto de erro mostra código técnico nem nome de
  // permissão, mesmo quando a resposta os traz.
  describe("sem código técnico nem nome de permissão", () => {
    const TECHNICAL = [
      /\b[A-Z]{2,}(?:_[A-Z0-9]+)+\b/, // USER_CPF_ALREADY_IN_USE, VALIDATION_ERROR
      /\b[a-z]+(?:\.[a-z][A-Za-z]*){1,}\b/, // users.users.read, address.postalCode
      /\bHTTP\b|\b[45]\d\d\b/, // status HTTP
    ];

    function strings(value) {
      if (typeof value === "string") return [value];
      if (value && typeof value === "object") return Object.values(value).flatMap(strings);
      return [];
    }

    function expectReadable(text) {
      for (const pattern of TECHNICAL) expect(text).not.toMatch(pattern);
    }

    it("nos textos de MESSAGES", () => {
      for (const text of Object.values(MESSAGES)) expectReadable(text);
    });

    it.each([
      { status: 409, code: "USER_CPF_ALREADY_IN_USE", message: "Este CPF já está cadastrado." },
      { status: 429, code: "USER_CPF_ATTEMPTS_EXCEEDED", retryAfterSeconds: 60 },
      { status: 409, code: "USER_INVALID_STATE" },
      {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "phone", reason: "invalid_area_code", fields: ["phone", "address.city", "photoFileId"] },
      },
      { status: 403, code: "FORBIDDEN", details: { requiredPermission: "users.users.read" } },
      { status: 503, code: "SERVICE_UNAVAILABLE" },
      { status: 429, code: "RATE_LIMIT_EXCEEDED" },
    ])("na resposta a $code", (error) => {
      // `type` e `step` são sinais para a tela, não texto mostrado.
      const { type: _type, step: _step, ...shown } = getRegistrationErrorFeedback(error);
      for (const text of strings(shown)) expectReadable(text);
    });
  });

  it("mostra o nome do Estado, como no USR 17.08, e a etapa da barra", () => {
    expect(describeState("PR")).toBe("Paraná");
    expect(describeState("XX")).toBe("XX");
    expect(formatRegistrationStep(STEP.PHOTO)).toBe("Etapa 3 de 4");
  });
});

describe("botão principal da etapa Perfil", () => {
  const { PHOTO_STATE, getPhotoNextAction } = require("../components/RegistrationPhotoStep");

  it("segue sem foto, bloqueia o arquivo acima de 10 MB e o envio, e vira \"Continuar sem foto\" com a recusa", () => {
    expect(getPhotoNextAction(PHOTO_STATE.EMPTY)).toEqual({ label: "Continuar: Revisão", disabled: false });
    expect(getPhotoNextAction(PHOTO_STATE.VERIFYING)).toEqual({ label: "Continuar: Revisão", disabled: false });
    expect(getPhotoNextAction(PHOTO_STATE.TOO_LARGE)).toEqual({ label: "Continuar: Revisão", disabled: true });
    expect(getPhotoNextAction(PHOTO_STATE.UPLOADING)).toEqual({ label: "Enviando foto…", disabled: true });
    expect(getPhotoNextAction(PHOTO_STATE.REJECTED)).toEqual({ label: "Continuar sem foto", disabled: false });
  });
});

describe("nova senha do primeiro acesso", () => {
  it("bloqueia senha fora da política sem repetir os requisitos como erro", () => {
    expect(validateNewPasswordForm({ newPassword: "fraca", confirmation: "fraca" })).toEqual({
      composition: true,
    });
  });

  it("exige confirmação igual", () => {
    expect(validateNewPasswordForm({ newPassword: "NovaSenha@1", confirmation: "Outra@123" })).toEqual({
      confirmation: NEW_PASSWORD_MESSAGES.MISMATCH,
    });
    expect(validateNewPasswordForm({ newPassword: "NovaSenha@1", confirmation: "NovaSenha@1" })).toEqual(
      {},
    );
  });

  it("traduz a recusa do servidor", () => {
    expect(
      getNewPasswordErrorFeedback({ code: "VALIDATION_ERROR", details: { field: "newPassword" } }),
    ).toEqual({ type: NEW_PASSWORD_FEEDBACK.FIELD, message: NEW_PASSWORD_MESSAGES.SAME_AS_TEMPORARY });
    expect(getNewPasswordErrorFeedback({ code: "AUTH_ACCESS_TOKEN_FAILED" }).type).toBe(
      NEW_PASSWORD_FEEDBACK.SESSION_ENDED,
    );
    expect(getNewPasswordErrorFeedback({ code: "SERVICE_UNAVAILABLE" }).type).toBe(
      NEW_PASSWORD_FEEDBACK.UNAVAILABLE,
    );
  });
});
