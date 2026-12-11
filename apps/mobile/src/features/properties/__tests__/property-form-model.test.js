const {
  INITIAL_PROPERTY_FORM_VALUES,
  PROPERTY_EDIT_SECTIONS,
  PROPERTY_FORM_STEPS,
  findFirstInvalidStep,
  findStepByField,
  hasStepChanges,
  mergeStepValues,
  maskDocument,
  maskPhone,
  maskZipCode,
  toPropertyFormValues,
  toPropertyInput,
  toPropertyUpdateInput,
  readSubmitError,
  getFormErrorNotice,
  validatePropertyFormStep,
  composeAddressLine,
  separateAddressLine,
  splitAddressLine,
} = require("../property-form-model");
const {
  MOCK_PROPERTIES,
} = require("../../../services/mocks/fixtures/properties-fixtures");

const VALID_VALUES = Object.freeze({
  ...INITIAL_PROPERTY_FORM_VALUES,
  name: "Rede Andrade Curitiba",
  type: "hotel",
  document: "10.039.558/0001-34",
  status: "active",
  zipCode: "80420-100",
  stateCode: "PR",
  city: "Curitiba",
  street: "R. Bento Viana",
  number: "1250",
  complement: "",
  district: "",
  managerId: "manager-ana-prado",
  managerName: "Ana Prado",
  managerQuery: "Ana Prado",
});

describe("etapas do cadastro (SPEC-005, FR-026; DEC-082 q1)", () => {
  it("são Dados, Endereço, Contato e Revisão, e a Revisão guarda a foto", () => {
    expect(PROPERTY_FORM_STEPS.map((step) => step.label)).toEqual([
      "Dados",
      "Endereço",
      "Contato",
      "Revisão",
    ]);
    expect(PROPERTY_FORM_STEPS[3].fields).toEqual(["photo", "photoDescription"]);
  });
});

describe("máscaras", () => {
  it("formata o CNPJ conforme o usuário digita", () => {
    expect(maskDocument("10")).toBe("10");
    expect(maskDocument("100395")).toBe("10.039.5");
    expect(maskDocument("10039558000134")).toBe("10.039.558/0001-34");
  });

  it("descarta o que passar de 14 caracteres no CNPJ", () => {
    expect(maskDocument("100395580001349999")).toBe("10.039.558/0001-34");
  });

  it("mantém as letras do CNPJ, em maiúsculas (SPEC-021)", () => {
    expect(maskDocument("12abc34501de35")).toBe("12.ABC.345/01DE-35");
    expect(maskDocument("12ABC3")).toBe("12.ABC.3");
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

  it("ignora o que não for dígito, exceto as letras do CNPJ", () => {
    expect(maskDocument("1#0.0-3/9 ç")).toBe("10.039");
    expect(maskPhone("(41) 9")).toBe("(41) 9");
  });

  it("aceita o telefone com o prefixo +55, colado ou digitado (SPEC-021, US2)", () => {
    expect(maskPhone("+55 41 99999-8888")).toBe("(41) 99999-8888");
    expect(maskPhone("+5541999998888")).toBe("(41) 99999-8888");
    expect(maskPhone("+55 (41) 3333-4444")).toBe("(41) 3333-4444");
    expect(maskPhone("+")).toBe("+");
    expect(maskPhone("+5")).toBe("+5");
    expect(maskPhone("+55")).toBe("+55");
    expect(maskPhone("+554")).toBe("(4");
  });

  it("trata o 55 sem o + como DDD", () => {
    expect(maskPhone("55999998888")).toBe("(55) 99999-8888");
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

  // SPEC-021, história 1, cenários 1 e 5.
  it.each([
    "10.039.558/0001-35",
    "00.000.000/0000-00",
    "11.111.111/1111-11",
    "12.ABC.345/01DE-36",
    "10.039.558/0001-3",
  ])("recusa o CNPJ %p e bloqueia o avanço", (document) => {
    const errors = validatePropertyFormStep(0, { ...VALID_VALUES, document });

    expect(errors).toEqual({ document: "Informe um CNPJ válido." });
    expect(findFirstInvalidStep({ ...VALID_VALUES, document })).toBe(0);
  });

  it("aceita o CNPJ com letras, digitado em minúsculas", () => {
    const values = { ...VALID_VALUES, document: "12.abc.345/01de-35" };

    expect(validatePropertyFormStep(0, values)).toEqual({});
    expect(toPropertyInput(values).document).toBe("12ABC34501DE35");
  });

  it("não reclama de telefone e e-mail vazios, que são opcionais", () => {
    const errors = validatePropertyFormStep(2, VALID_VALUES);

    expect(errors).toEqual({});
  });

  // SPEC-021, história 2, cenários 1 e 4.
  it.each(["(20) 99999-8888", "(41) 89999-8888", "(01) 3333-4444"])(
    "recusa o telefone %p",
    (phone) => {
      expect(validatePropertyFormStep(2, { ...VALID_VALUES, phone })).toEqual({
        phone: "Informe um telefone válido.",
      });
    },
  );

  it("envia o telefone válido só com os dígitos", () => {
    const values = { ...VALID_VALUES, phone: "(41) 99999-8888" };

    expect(validatePropertyFormStep(2, values)).toEqual({});
    expect(toPropertyInput(values).phone).toBe("41999998888");
  });

  // SPEC-021, história 3, cenários 1 e 5.
  it.each(["8001-000", "8001A-000", "80010-0000"])("recusa o CEP %p", (zipCode) => {
    expect(validatePropertyFormStep(1, { ...VALID_VALUES, zipCode })).toEqual({
      zipCode: "Confira o CEP: são 8 números.",
    });
  });

  it("aceita o CEP de formato válido que o ViaCEP não encontra e envia os 8 dígitos", () => {
    const values = { ...VALID_VALUES, zipCode: "00000-000" };

    expect(validatePropertyFormStep(1, values)).toEqual({});
    expect(toPropertyInput(values).zipCode).toBe("00000000");
  });

  describe("responsável", () => {
    it("recusa texto digitado sem sugestão escolhida (RN-ORG-198)", () => {
      const errors = validatePropertyFormStep(2, {
        ...VALID_VALUES,
        managerId: "",
        managerQuery: "Ana Pra",
      });

      expect(errors.managerId).toBe("Escolha uma das opções.");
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

describe("toPropertyFormValues", () => {
  const PROPERTY = Object.freeze({
    id: "property-1",
    name: "Sede Curitiba",
    type: "headquarters",
    document: "46905193000120",
    status: "active",
    zipCode: "80420100",
    stateCode: "PR",
    state: "Paraná",
    city: "Curitiba",
    addressLine: "R. Bento Viana, 1250 — Batel",
    managerId: "manager-ana-prado",
    managerName: "Ana Prado",
    phone: "4133330190",
    email: "sede.curitiba@redeandrade.com.br",
    notes: "",
    photoFileId: "file-headquarters-1",
    photoUrl: "mock-asset://headquarters-1",
    photoDescription: "Fachada principal",
  });

  it("preenche o formulário com o que está gravado", () => {
    expect(toPropertyFormValues(PROPERTY)).toEqual(
      expect.objectContaining({
        name: "Sede Curitiba",
        type: "headquarters",
        status: "active",
        city: "Curitiba",
        email: "sede.curitiba@redeandrade.com.br",
        photoDescription: "Fachada principal",
      }),
    );
  });

  it("usa a sigla do estado, que é o valor da opção", () => {
    expect(toPropertyFormValues(PROPERTY).stateCode).toBe("PR");
  });

  it("reaplica as máscaras sobre o que vem cru do serviço", () => {
    const values = toPropertyFormValues(PROPERTY);

    expect(values.zipCode).toBe("80420-100");
    expect(values.phone).toBe("(41) 3333-0190");
  });

  it("mostra o responsável no campo de busca sem perder o identificador", () => {
    const values = toPropertyFormValues(PROPERTY);

    expect(values.managerId).toBe("manager-ana-prado");
    expect(values.managerQuery).toBe("Ana Prado");
    expect(values.managerName).toBe("Ana Prado");
  });

  it("marca a foto gravada como a atual", () => {
    expect(toPropertyFormValues(PROPERTY).photo).toEqual({
      fileId: "file-headquarters-1",
      uri: "mock-asset://headquarters-1",
      isCurrent: true,
    });
  });

  it("deixa a foto vazia quando a propriedade não tem nenhuma", () => {
    const values = toPropertyFormValues({
      ...PROPERTY,
      photoFileId: undefined,
      photoUrl: undefined,
    });

    expect(values.photo).toBeNull();
  });

  it("resulta num formulário válido em todas as etapas", () => {
    const values = toPropertyFormValues(PROPERTY);

    expect(findFirstInvalidStep(values)).toBe(-1);
  });

  it("cai nos valores vazios quando não há propriedade", () => {
    expect(toPropertyFormValues(null)).toEqual(INITIAL_PROPERTY_FORM_VALUES);
  });

  // Abrir a edição e ser barrado por um campo que o usuário nunca tocou seria um
  // beco sem saída, então nenhuma propriedade do dataset pode nascer inválida.
  it("abre qualquer propriedade do dataset num formulário já válido", () => {
    MOCK_PROPERTIES.forEach((property) => {
      expect(findFirstInvalidStep(toPropertyFormValues(property))).toBe(-1);
    });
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
    expect(findStepByField("stateCode")).toBe(1);
    expect(findStepByField("managerId")).toBe(2);
    expect(findStepByField("photoDescription")).toBe(3);
    expect(findStepByField("campo-inexistente")).toBe(-1);
  });
});

describe("conversão para o contrato", () => {
  const WITH_OPTIONALS = Object.freeze({
    ...VALID_VALUES,
    phone: "(41) 3333-0190",
    email: " sede@redeandrade.com.br ",
    notes: "",
    photo: { fileId: "file-9", uri: "file:///x.jpg" },
    photoDescription: "Fachada",
  });

  it("monta o `PropertyInput` só com dígitos e sem os opcionais vazios", () => {
    expect(toPropertyInput(WITH_OPTIONALS)).toEqual({
      type: "hotel",
      name: "Rede Andrade Curitiba",
      document: "10039558000134",
      zipCode: "80420100",
      stateCode: "PR",
      city: "Curitiba",
      addressLine: "R. Bento Viana, 1250",
      managerId: "manager-ana-prado",
      phone: "4133330190",
      email: "sede@redeandrade.com.br",
      photoFileId: "file-9",
      photoDescription: "Fachada",
    });
  });

  it("nunca envia `type` na edição (ADR-017)", () => {
    expect(toPropertyUpdateInput(WITH_OPTIONALS).type).toBeUndefined();
  });

  it("sem foto, não envia `photoFileId` nem a descrição", () => {
    const input = toPropertyUpdateInput({ ...WITH_OPTIONALS, photo: null });

    expect(input.photoFileId).toBeUndefined();
    expect(input.photoDescription).toBeUndefined();
  });

  it("não envia campos que o contrato não aceita", () => {
    const input = toPropertyInput(WITH_OPTIONALS);

    ["managerQuery", "managerName", "photo", "state"].forEach((field) => {
      expect(input).not.toHaveProperty(field);
    });
  });
});

describe("situação (ADR-037; SPEC-005, história 1)", () => {
  it.each(["active", "inactive"])(
    "o cadastro e a edição não enviam a situação %s",
    (status) => {
      const values = { ...VALID_VALUES, status };

      expect(toPropertyInput(values)).not.toHaveProperty("status");
      expect(toPropertyUpdateInput(values)).not.toHaveProperty("status");
    },
  );

  it("a etapa Dados não pede a situação", () => {
    expect(PROPERTY_FORM_STEPS[0].fields).not.toContain("status");
    expect(validatePropertyFormStep(0, { ...VALID_VALUES, status: "" })).toEqual({});
  });
});

describe("erros de envio", () => {
  const { ApiRequestError } = require("../../../services/http/errors");

  it("aponta o CNPJ em `PROPERTY_ALREADY_EXISTS` (PROP 02.7)", () => {
    const error = new ApiRequestError("x", { status: 409, code: "PROPERTY_ALREADY_EXISTS" });

    expect(readSubmitError(error)).toEqual({
      field: "document",
      fieldMessage: "Este CNPJ já está cadastrado em outra propriedade.",
    });
  });

  it("aponta o campo de `VALIDATION_ERROR`, traduzindo `photoFileId`", () => {
    const error = (field) =>
      new ApiRequestError("x", { status: 400, code: "VALIDATION_ERROR", details: { field } });

    expect(readSubmitError(error("stateCode"))).toMatchObject({
      field: "stateCode",
      fieldMessage: "Escolha uma das opções.",
    });
    expect(readSubmitError(error("photoFileId")).field).toBe("photo");
    expect(readSubmitError(error("desconhecido"))).toEqual({
      message: "Confira os campos preenchidos e tente de novo.",
    });
  });

  it("usa o texto do aviso conforme a quantidade de campos", () => {
    expect(getFormErrorNotice({})).toBeNull();
    expect(getFormErrorNotice({ name: "x" })).toBe("Corrija o campo destacado para continuar.");
    expect(getFormErrorNotice({ name: "x", city: "y" })).toBe(
      "Corrija os campos destacados para continuar.",
    );
    // Na edição, "para salvar" (PROP 05.34).
    expect(getFormErrorNotice({ name: "x", city: "y" }, { action: "salvar" })).toBe(
      "Corrija os campos destacados para salvar.",
    );
  });
});

describe("edição por seção", () => {
  it("tem uma seção para cada etapa, na mesma ordem, com Foto no lugar de Revisão", () => {
    expect(PROPERTY_EDIT_SECTIONS.map((section) => section.key)).toEqual([
      "data",
      "address",
      "contact",
      "photo",
    ]);
    PROPERTY_EDIT_SECTIONS.forEach((section, index) => {
      expect(section.step).toBe(index);
    });
  });

  it("só aponta mudança nos campos da própria seção", () => {
    const edited = { ...VALID_VALUES, city: "Londrina" };

    expect(hasStepChanges(0, edited, VALID_VALUES)).toBe(false);
    expect(hasStepChanges(1, edited, VALID_VALUES)).toBe(true);
    expect(hasStepChanges(1, VALID_VALUES, VALID_VALUES)).toBe(false);
  });

  it("considera a foto atual inalterada enquanto for o mesmo objeto", () => {
    const photo = { fileId: "file-1", uri: null, isCurrent: true };
    const saved = { ...VALID_VALUES, photo };

    expect(hasStepChanges(3, { ...saved }, saved)).toBe(false);
    expect(hasStepChanges(3, { ...saved, photo: null }, saved)).toBe(true);
  });

  it("envia só a seção salva, com as demais como estão gravadas", () => {
    const edited = { ...VALID_VALUES, name: "Outro nome", city: "Londrina" };

    expect(mergeStepValues(1, edited, VALID_VALUES)).toEqual({
      ...VALID_VALUES,
      city: "Londrina",
    });
  });
});

// TASK-ORG-025; seção 5.2.1 da especificação de UX/UI.
describe("endereço em campos separados", () => {
  it("exige só Logradouro; Número, Complemento e Bairro são opcionais (RN-ORG-198)", () => {
    const errors = validatePropertyFormStep(1, { ...VALID_VALUES, street: " ", number: "" });

    expect(errors).toEqual({ street: "Informe o logradouro." });
  });

  it("sem número, compõe e separa \"<logradouro> — <bairro>\" (RN-ORG-198; D7)", () => {
    const address = { street: "Rua XV", number: "", complement: "", district: "Centro" };

    expect(composeAddressLine(address)).toBe("Rua XV — Centro");
    expect(splitAddressLine("Rua XV — Centro")).toEqual(address);
    expect(separateAddressLine("Rua XV — Centro")).toEqual({ ...address, addressReference: "" });
  });

  it("compõe `addressLine` como `<logradouro>, <número>, <complemento> — <bairro>`", () => {
    const address = { street: "Rua XV", number: "10", complement: "Sala 2", district: "Centro" };

    expect(composeAddressLine(address)).toBe("Rua XV, 10, Sala 2 — Centro");
    expect(composeAddressLine({ ...address, complement: " " })).toBe("Rua XV, 10 — Centro");
    expect(composeAddressLine({ ...address, complement: "", district: "" })).toBe("Rua XV, 10");
  });

  it("o `PropertyInput` leva o `addressLine` composto", () => {
    const values = { ...VALID_VALUES, complement: "Bloco B", district: "Batel" };

    expect(toPropertyInput(values).addressLine).toBe("R. Bento Viana, 1250, Bloco B — Batel");
  });

  it("separa o endereço gravado no formato composto", () => {
    expect(splitAddressLine("Rua XV, 10, Sala 2 — Centro")).toEqual({
      street: "Rua XV",
      number: "10",
      complement: "Sala 2",
      district: "Centro",
    });
    expect(splitAddressLine("Avenida Central, 120 — Centro")).toEqual({
      street: "Avenida Central",
      number: "120",
      complement: "",
      district: "Centro",
    });
    expect(splitAddressLine("Rua X, 10, Bloco B - Apto 3 — Centro")).toEqual({
      street: "Rua X",
      number: "10",
      complement: "Bloco B - Apto 3",
      district: "Centro",
    });
  });

  it("indica que não reconhece o endereço fora do formato, sem pô-lo em Logradouro (D7)", () => {
    expect(splitAddressLine("Rodovia BR-101 km 20")).toBeNull();
    expect(splitAddressLine("R. Bento Viana, 1250 – Batel")).toBeNull();
  });

  it("salvar outra seção não reescreve o `addressLine` gravado (cenário 7)", () => {
    const values = toPropertyFormValues({
      name: "X",
      document: "46905193000120",
      zipCode: "80420100",
      addressLine: "Rua A,10",
    });

    expect(toPropertyUpdateInput(values).addressLine).toBe("Rua A,10");
    // Alterar a seção Endereço substitui o texto pelo composto (FR-012).
    expect(
      toPropertyUpdateInput({ ...values, street: "Rua A", number: "12" }).addressLine,
    ).toBe("Rua A, 12");
  });

  it("aponta Logradouro quando o servidor recusa `addressLine`", () => {
    const { ApiRequestError } = require("../../../services/http/errors");
    const error = new ApiRequestError("x", {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "addressLine" },
    });

    expect(readSubmitError(error)).toEqual(expect.objectContaining({ field: "street" }));
  });
});

// SPEC-005, história 2, cenários 7 e 8; tabela da seção 1 de
// specs/005-propriedades/contracts/regras-do-aplicativo.md (D7).
describe("endereço gravado: regra de ida e volta", () => {
  const EMPTY = { street: "", number: "", complement: "", district: "" };

  it.each([
    [
      "Avenida Central, 120 — Centro",
      { street: "Avenida Central", number: "120", complement: "", district: "Centro" },
    ],
    [
      "Rua das Flores, 45, Sala 2 — Batel",
      { street: "Rua das Flores", number: "45", complement: "Sala 2", district: "Batel" },
    ],
    [
      "Rodovia BR-277, km 10, Galpão 3, Fundos — Distrito Industrial",
      {
        street: "Rodovia BR-277",
        number: "km 10",
        complement: "Galpão 3, Fundos",
        district: "Distrito Industrial",
      },
    ],
    [
      "Avenida Central, 120",
      { street: "Avenida Central", number: "120", complement: "", district: "" },
    ],
    [
      "Rua XV de Novembro — Centro",
      { street: "Rua XV de Novembro", number: "", complement: "", district: "Centro" },
    ],
  ])("separa %p nos quatro campos, sem referência", (addressLine, fields) => {
    expect(separateAddressLine(addressLine)).toEqual({ ...fields, addressReference: "" });
  });

  it.each([
    ["Rua XV de Novembro 300 - Centro", "sem número separado"],
    ["R. Bento Viana, 1250 – Batel", "travessão solto no número"],
    ["Rua A,  10 — Centro", "não volta ao mesmo texto"],
    ["Rodovia BR-101 km 20", "sem número nem bairro"],
  ])("não separa %p (%s): campos vazios e o texto como referência", (addressLine) => {
    expect(separateAddressLine(addressLine)).toEqual({
      ...EMPTY,
      addressReference: addressLine,
    });
  });

  it("sem endereço gravado, campos vazios e sem referência", () => {
    expect(separateAddressLine("")).toEqual({ ...EMPTY, addressReference: "" });
    expect(separateAddressLine(undefined)).toEqual({ ...EMPTY, addressReference: "" });
  });

  it("o formulário da edição traz a referência do endereço fora do formato (cenário 8)", () => {
    const values = toPropertyFormValues({
      name: "X",
      document: "46905193000120",
      zipCode: "80420100",
      stateCode: "PR",
      city: "Curitiba",
      addressLine: "Rua XV de Novembro 300 - Centro",
    });

    expect(values).toEqual(
      expect.objectContaining({
        ...EMPTY,
        zipCode: "80420-100",
        stateCode: "PR",
        city: "Curitiba",
        savedAddressLine: "Rua XV de Novembro 300 - Centro",
        addressReference: "Rua XV de Novembro 300 - Centro",
      }),
    );
  });

  it("compõe o texto no formato `<logradouro>, <número>, <complemento> — <bairro>` (cenário 7)", () => {
    const values = toPropertyFormValues({
      name: "X",
      document: "46905193000120",
      zipCode: "80420100",
      addressLine: "Rua XV de Novembro 300 - Centro",
    });

    expect(
      toPropertyUpdateInput({
        ...values,
        street: "Rua XV de Novembro",
        number: "300",
        district: "Centro",
      }).addressLine,
    ).toBe("Rua XV de Novembro, 300 — Centro");
  });
});
