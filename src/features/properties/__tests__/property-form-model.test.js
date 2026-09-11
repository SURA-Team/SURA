const {
  INITIAL_PROPERTY_FORM_VALUES,
  PROPERTY_FORM_STEPS,
  findFirstInvalidStep,
  findStepByField,
  maskDocument,
  maskPhone,
  maskZipCode,
  validatePropertyFormStep,
} = require("../property-form-model");

const VALID_VALUES = Object.freeze({
  ...INITIAL_PROPERTY_FORM_VALUES,
  name: "Rede Andrade Curitiba",
  type: "hotel",
  document: "10.039.558/0001-64",
  status: "active",
  zipCode: "80420-100",
  state: "PR",
  city: "Curitiba",
  addressLine: "R. Bento Viana, 1250",
  managerId: "manager-ana-prado",
});

describe("máscaras", () => {
  it("formata o CNPJ conforme o usuário digita", () => {
    expect(maskDocument("10")).toBe("10");
    expect(maskDocument("100395")).toBe("10.039.5");
    expect(maskDocument("10039558000164")).toBe("10.039.558/0001-64");
  });

  it("descarta o que passar de 14 dígitos no CNPJ", () => {
    expect(maskDocument("100395580001649999")).toBe("10.039.558/0001-64");
  });

  it("formata o CEP", () => {
    expect(maskZipCode("80420")).toBe("80420");
    expect(maskZipCode("80420100")).toBe("80420-100");
    expect(maskZipCode("804201009")).toBe("80420-100");
  });

  it("formata telefone fixo e celular", () => {
    expect(maskPhone("4133330000")).toBe("(41) 3333-0000");
    expect(maskPhone("41999990000")).toBe("(41) 99999-0000");
  });

  it("ignora o que não for dígito", () => {
    expect(maskDocument("abc10def039")).toBe("10.039");
    expect(maskPhone("(41) 9")).toBe("(41) 9");
  });
});

describe("validatePropertyFormStep", () => {
  it("aceita um formulário completo em todas as etapas", () => {
    PROPERTY_FORM_STEPS.forEach((_step, index) => {
      expect(validatePropertyFormStep(index, VALID_VALUES)).toEqual({});
    });
  });

  it("aponta os campos obrigatórios da etapa de dados", () => {
    const errors = validatePropertyFormStep(0, INITIAL_PROPERTY_FORM_VALUES);

    expect(Object.keys(errors).sort()).toEqual(["document", "name", "type"]);
  });

  it("não reclama de telefone e e-mail vazios, que são opcionais", () => {
    const errors = validatePropertyFormStep(2, VALID_VALUES);

    expect(errors).toEqual({});
  });

  describe("responsável", () => {
    it("recusa texto digitado sem sugestão escolhida", () => {
      const errors = validatePropertyFormStep(2, {
        ...VALID_VALUES,
        managerId: "",
        managerQuery: "Ana Pra",
      });

      expect(errors.managerId).toBe(
        "Escolha um responsável entre as sugestões.",
      );
    });

    it("pede a busca quando o campo está vazio", () => {
      const errors = validatePropertyFormStep(2, {
        ...VALID_VALUES,
        managerId: "",
        managerQuery: "   ",
      });

      expect(errors.managerId).toBe("Busque e selecione o responsável.");
    });

    it("aceita quando há um identificador escolhido", () => {
      const errors = validatePropertyFormStep(2, {
        ...VALID_VALUES,
        managerId: "manager-ana-prado",
        managerQuery: "Ana Prado",
      });

      expect(errors.managerId).toBeUndefined();
    });
  });

  it("reclama de telefone e e-mail preenchidos pela metade", () => {
    const errors = validatePropertyFormStep(2, {
      ...VALID_VALUES,
      phone: "(41) 9",
      email: "sem-arroba",
    });

    expect(errors.phone).toBeDefined();
    expect(errors.email).toBeDefined();
  });
});

describe("navegação entre etapas", () => {
  it("encontra a primeira etapa inválida", () => {
    expect(findFirstInvalidStep(INITIAL_PROPERTY_FORM_VALUES)).toBe(0);
    expect(findFirstInvalidStep({ ...VALID_VALUES, city: "" })).toBe(1);
    expect(findFirstInvalidStep(VALID_VALUES)).toBe(-1);
  });

  it("localiza a etapa de um campo recusado pelo serviço", () => {
    expect(findStepByField("document")).toBe(0);
    expect(findStepByField("state")).toBe(1);
    expect(findStepByField("managerId")).toBe(2);
    expect(findStepByField("photoDescription")).toBe(3);
    expect(findStepByField("campo-inexistente")).toBe(-1);
  });
});
