const {
  EMPTY_REGISTRATION,
  MESSAGES,
  REGISTRATION_FEEDBACK,
  STEP,
  describePhotoFile,
  getRegistrationErrorFeedback,
  isPostalCodeComplete,
  maskCpf,
  maskPhone,
  maskPostalCode,
  splitCityState,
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
  cityState: "Curitiba / PR",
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

  it("indica cada campo da etapa Dados com a mensagem do USR 03.13", () => {
    expect(validateDataStep({ ...EMPTY_REGISTRATION, cpf: "111.111.111-11", phone: "9999" })).toEqual({
      firstName: MESSAGES.REQUIRED,
      lastName: MESSAGES.REQUIRED,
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

  it("exige CEP completo e cidade com UF", () => {
    expect(
      validateAddressStep({ ...FILLED, postalCode: "8001", cityState: "Curitiba" }),
    ).toEqual({ postalCode: MESSAGES.POSTAL_CODE_INVALID, cityState: MESSAGES.CITY_STATE });
  });

  it("separa cidade e UF", () => {
    expect(splitCityState("São Paulo - sp")).toEqual({ city: "São Paulo", state: "SP" });
    expect(splitCityState("Curitiba")).toBeNull();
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
  it("CPF já usado volta à etapa Dados com o link para entrar", () => {
    expect(getRegistrationErrorFeedback({ code: "USER_CPF_ALREADY_IN_USE" })).toEqual(
      expect.objectContaining({
        field: "cpf",
        step: STEP.DATA,
        message: MESSAGES.CPF_IN_USE,
        showSignInLink: true,
      }),
    );
  });

  it("leva o VALIDATION_ERROR à etapa do campo", () => {
    expect(
      getRegistrationErrorFeedback({ code: "VALIDATION_ERROR", details: { field: "address.state" } }),
    ).toEqual(expect.objectContaining({ field: "cityState", step: STEP.ADDRESS }));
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

  it("descreve o arquivo da foto", () => {
    expect(describePhotoFile({ fileName: "marina.jpg", fileSize: 1.8 * 1024 * 1024 })).toBe(
      "marina.jpg · 1,8 MB",
    );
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
