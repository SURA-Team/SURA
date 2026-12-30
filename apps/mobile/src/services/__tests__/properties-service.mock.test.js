// Mock de propriedades conforme o contrato `estrutura-organizacional.openapi.yaml`
// (TASK-ORG-012): formatos, códigos de erro e controle otimista por `ETag`.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const {
  createProperty,
  getProperty,
  getPropertyFormOptions,
  inactivateProperty,
  listProperties,
  listPropertyLinkedUsers,
  listPropertyManagers,
  lookupPropertyAddress,
  updateProperty,
} = require("../properties/properties-service");
const { resetPropertiesMock } = require("../properties/properties-service.mock");
const { withPropertyManagers } = require("../properties/property-managers");
const { uploadImage } = require("../files/files-service");
const {
  MOCK_MANAGER_CASES,
  MOCK_PROPERTIES,
  sectorsOfType,
} = require("../mocks/fixtures/properties-fixtures");
const {
  MOCK_PROPERTY_CONFLICT_NAME,
  MOCK_PROPERTY_ERROR_NAME,
  MOCK_PROPERTY_MANAGERS,
} = require("../mocks/fixtures/property-form-fixtures");
const { ROLES } = require("../permissions/roles");
const { listUsers } = require("../users/users-service");
const { listPropertyUserLinks } = require("../users/users-service.mock");
const { PENDING_INVITATION_STATUSES, USER_STATUS } = require("../users/user-status");

// Situações que contam como vínculo com a propriedade (`countPropertyLinks`).
const LINKED_STATUSES = [USER_STATUS.ACTIVE, USER_STATUS.BLOCKED, USER_STATUS.REGISTRATION_PENDING];

/** Quantos usuários da propriedade a lista de usuários traz nessas situações. */
async function usersOf(propertyId, statuses) {
  const { pagination } = await listUsers(
    { page: 1, pageSize: 100, filters: { propertyId, status: [...statuses] } },
    HR,
  );
  return pagination.totalItems;
}

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

let documentCounter = 0;

/** Os 12 primeiros caracteres mais os 2 dígitos verificadores (módulo 11). */
function withCheckDigits(base) {
  const digit = (values, weights) => {
    const sum = values.reduce((total, value, index) => total + value * weights[index], 0);
    const remainder = sum % 11;
    return remainder < 2 ? 0 : 11 - remainder;
  };
  const values = [...base].map(Number);
  const first = digit(values, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);
  const second = digit([...values, first], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]);

  return `${base}${first}${second}`;
}

/** `PropertyInput` válido, com um CNPJ inédito por chamada. */
function buildInput(overrides = {}) {
  documentCounter += 1;

  return {
    name: `Rede Andrade Teste ${documentCounter}`,
    type: "hotel",
    document: withCheckDigits(`99999${String(documentCounter).padStart(7, "0")}`),
    zipCode: "80420100",
    stateCode: "PR",
    city: "Curitiba",
    addressLine: "R. Bento Viana, 1250 — Batel",
    managers: [{ id: "manager-ana-prado" }],
    ...overrides,
  };
}

async function createInactivatable() {
  return createProperty(buildInput(), HR);
}

describe("listProperties", () => {
  it("devolve `{ items, pagination }` sem as inativas por padrão (RN-ORG-167)", async () => {
    const { items, pagination } = await listProperties({ pageSize: 100 });

    expect(items.length).toBeGreaterThan(0);
    expect(items.every((item) => item.status !== "inactive")).toBe(true);
    expect(pagination).toEqual({
      page: 1,
      pageSize: 100,
      totalItems: items.length,
      totalPages: 1,
    });
  });

  it("devolve as inativas com `status: inactive`", async () => {
    const { items } = await listProperties({
      pageSize: 100,
      filters: { status: "inactive" },
    });

    expect(items.length).toBeGreaterThan(0);
    expect(items.every((item) => item.status === "inactive")).toBe(true);
  });

  // SPEC-019, história 1 (FR-012; D3).
  it("`status: all` traz ativas e inativas, com o total real; `active` só as ativas", async () => {
    const all = await listProperties({ pageSize: 100, filters: { status: "all" } });
    const active = await listProperties({ pageSize: 100, filters: { status: "active" } });
    const inactive = await listProperties({ pageSize: 100, filters: { status: "inactive" } });

    expect(all.items.some((item) => item.status === "inactive")).toBe(true);
    expect(all.items.some((item) => item.status === "active")).toBe(true);
    expect(all.pagination.totalItems).toBe(active.items.length + inactive.items.length);
    expect(active.items.every((item) => item.status === "active")).toBe(true);
  });

  it("recusa outra situação com `VALIDATION_ERROR` em `status`", async () => {
    await expect(
      listProperties({ pageSize: 10, filters: { status: "archived" } }),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR", details: { field: "status" } });
  });

  it("busca pelo CNPJ com ou sem máscara", async () => {
    const target = MOCK_PROPERTIES[0];
    const masked = "46.905.193/0001-20";

    const byDigits = await listProperties({ search: target.document });
    const byMask = await listProperties({ search: masked });

    expect(byDigits.items.map((item) => item.id)).toContain(target.id);
    expect(byMask.items.map((item) => item.id)).toContain(target.id);
  });

  it("busca pelo nome sem diferenciar caixa e acento", async () => {
    const { items } = await listProperties({ search: "SAO PAULO" });

    expect(items.map((item) => item.name)).toContain("Sede São Paulo");
  });

  it("ordena pelo nome, A–Z por padrão e Z–A com `sortOrder: desc` (TASK-ORG-029)", async () => {
    const byName = (a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" });
    const asc = (await listProperties({ pageSize: 100 })).items.map((item) => item.name);
    const desc = (await listProperties({ pageSize: 100, sortOrder: "desc" })).items.map(
      (item) => item.name,
    );

    expect(asc).toEqual([...asc].sort(byName));
    expect(desc).toEqual([...asc].reverse());
  });

  it("ordena pela data de cadastro com `sortBy: createdAt` (AJUSTE-034)", async () => {
    const created = await createProperty(buildInput(), HR);
    const idsIn = async (sortOrder) =>
      (await listProperties({ pageSize: 100, sortBy: "createdAt", sortOrder })).items.map(
        (item) => item.id,
      );
    const newestFirst = await idsIn("desc");

    expect(newestFirst[0]).toBe(created.id);
    expect(await idsIn("asc")).toEqual([...newestFirst].reverse());
  });

  it("devolve a última página quando a pedida passa do fim", async () => {
    const { pagination } = await listProperties({ page: 999, pageSize: 6 });

    expect(pagination.page).toBe(pagination.totalPages);
  });

  it("omite `history` e `sectors` e resolve a `photoUrl`", async () => {
    const { items } = await listProperties({ pageSize: 100 });
    const withPhoto = items.find((item) => item.photoFileId);

    expect(items[0].history).toBeUndefined();
    expect(items[0].sectors).toBeUndefined();
    expect(withPhoto.photoUrl).toEqual(expect.any(String));
  });
});

describe("getProperty", () => {
  it("devolve a propriedade completa e o ETag", async () => {
    const { property, etag } = await getProperty(MOCK_PROPERTIES[0].id);

    expect(etag).toEqual(expect.any(String));
    expect(property).toEqual(
      expect.objectContaining({
        id: MOCK_PROPERTIES[0].id,
        code: "PRO-0001",
        document: "46905193000120",
        sectors: expect.arrayContaining([
          { id: expect.any(String), name: expect.any(String) },
        ]),
        jobTitlesCount: expect.any(Number),
      }),
    );
    // SPEC-012, FR-006: os 5 itens mais recentes, no formato `HistoryEntry`.
    expect(property.history).toHaveLength(5);
    expect(property.history[0]).toEqual(
      expect.objectContaining({
        id: expect.any(String),
        occurredAt: expect.stringMatching(/^\d{4}-\d{2}-\d{2}T/),
        action: expect.any(String),
        changes: expect.any(Array),
      }),
    );
  });

  it("recusa id inexistente com `PROPERTY_NOT_FOUND`", async () => {
    await expect(getProperty("nao-existe")).rejects.toMatchObject({
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  });
});

describe("opções e responsáveis", () => {
  it("entrega tipos, situações e estados", async () => {
    const options = await getPropertyFormOptions();

    expect(options.types).toEqual([
      { label: "Hotel", value: "hotel" },
      { label: "Sede", value: "headquarters" },
    ]);
    expect(options.states).toHaveLength(27);
  });

  it("`listPropertyManagers` devolve `{ items }` limitado e sem acento", async () => {
    const { items } = await listPropertyManagers({ query: "jose", limit: 3 });
    const all = await listPropertyManagers({ query: "", limit: 3 });

    expect(Array.isArray(items)).toBe(true);
    expect(all.items).toHaveLength(3);
  });
});

describe("lookupPropertyAddress (SPEC-005, história 2)", () => {
  it.each(["80010000", "80010-000"])(
    "devolve o endereço do CEP %s no formato do contrato (cenário 1)",
    async (postalCode) => {
      await expect(lookupPropertyAddress(postalCode)).resolves.toEqual({
        postalCode: "80010000",
        street: "Rua XV de Novembro",
        district: "Centro",
        city: "Curitiba",
        stateCode: "PR",
      });
    },
  );

  it("CEP geral de cidade vem sem logradouro e bairro (caso de borda)", async () => {
    await expect(lookupPropertyAddress("85960000")).resolves.toMatchObject({
      street: "",
      district: "",
      city: "Marechal Cândido Rondon",
      stateCode: "PR",
    });
  });

  it("CEP não encontrado responde `ADDRESS_NOT_FOUND` (cenário 3)", async () => {
    await expect(lookupPropertyAddress("99999999")).rejects.toMatchObject({
      status: 404,
      code: "ADDRESS_NOT_FOUND",
      message: "Não encontramos o endereço deste CEP. Preencha os dados manualmente.",
    });
  });

  it.each(["8001", "800100000", "80010-00A", ""])(
    "CEP %p fora do formato responde `VALIDATION_ERROR` (cenário 4)",
    async (postalCode) => {
      await expect(lookupPropertyAddress(postalCode)).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "postalCode" },
      });
    },
  );
});

describe("createProperty", () => {
  it("cria com código interno, sem colaboradores e com os setores do tipo (ADR-017)", async () => {
    const property = await createProperty(buildInput(), HR);

    expect(property).toEqual(
      expect.objectContaining({
        code: expect.stringMatching(/^PRO-\d{4}$/),
        status: "active",
        region: "south",
        state: "Paraná",
        collaboratorsCount: 0,
        sectors: sectorsOfType("hotel"),
      }),
    );
    expect(property.sectors.length).toBeGreaterThan(0);
  });

  it("toda propriedade do tipo tem os mesmos setores (ADR-017)", () => {
    MOCK_PROPERTIES.forEach((property) => {
      expect(property.sectors).toEqual(sectorsOfType(property.type));
    });
  });

  it("cadastra sempre Ativa, sem `status` no envio (ADR-037; SPEC-005, cenário 1)", async () => {
    await expect(createProperty(buildInput(), HR)).resolves.toMatchObject({
      status: "active",
    });
  });

  it.each(["active", "implementation", "inactive"])(
    "recusa `status` %s como campo desconhecido, sem gravar (SPEC-005, cenário 2)",
    async (status) => {
      const input = buildInput({ status });

      await expect(createProperty(input, HR)).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "status" },
      });
      await expect(
        listProperties({ search: input.document }),
      ).resolves.toMatchObject({ items: [] });
    },
  );

  it.each([
    "name",
    "type",
    "document",
    "zipCode",
    "stateCode",
    "city",
    "addressLine",
  ])("exige `%s` (RN-ORG-198)", async (field) => {
    await expect(
      createProperty(buildInput({ [field]: "" }), HR),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR", details: { field } });
  });

  it("recusa campo desconhecido, como `photoUrl` ou `code` (ADR-011)", async () => {
    await expect(
      createProperty(buildInput({ photoUrl: "https://x" }), HR),
    ).rejects.toMatchObject({ details: { field: "photoUrl" } });
    await expect(
      createProperty(buildInput({ code: "PRO-9999" }), HR),
    ).rejects.toMatchObject({ details: { field: "code" } });
  });

  // SPEC-021: o mock responde como o servidor.
  it("aceita CNPJ com máscara e letras minúsculas e grava sem máscara, em maiúsculas", async () => {
    const created = await createProperty(buildInput({ document: "12.abc.345/01de-35" }), HR);

    expect(created.document).toBe("12ABC34501DE35");
  });

  it("grava o CEP com os 8 dígitos e recusa o de outro tamanho com o motivo", async () => {
    const created = await createProperty(buildInput({ zipCode: "80.420-100" }), HR);

    expect(created.zipCode).toBe("80420100");
    await expect(createProperty(buildInput({ zipCode: "8042-100" }), HR)).rejects.toMatchObject({
      status: 400,
      details: { field: "zipCode", reason: "invalid_format" },
    });
  });

  it("grava o telefone da propriedade só com os dígitos", async () => {
    const created = await createProperty(buildInput({ phone: "+55 (41) 99999-8888" }), HR);

    expect(created.phone).toBe("41999998888");
  });

  it.each([
    ["41899998888", "invalid_format"],
    ["20999998888", "invalid_area_code"],
  ])("recusa o telefone %p com o motivo %p", async (phone, reason) => {
    await expect(createProperty(buildInput({ phone }), HR)).rejects.toMatchObject({
      status: 400,
      details: { field: "phone", reason },
    });
  });

  it.each([
    ["46905193000121", "invalid_check_digit"],
    ["00000000000000", "invalid_check_digit"],
    ["4690519300012", "invalid_format"],
  ])("recusa o CNPJ %p com o motivo %p", async (document, reason) => {
    await expect(createProperty(buildInput({ document }), HR)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "document", reason },
    });
  });

  it("recusa CNPJ repetido com `PROPERTY_ALREADY_EXISTS`", async () => {
    await expect(
      createProperty(buildInput({ document: MOCK_PROPERTIES[0].document }), HR),
    ).rejects.toMatchObject({ status: 409, code: "PROPERTY_ALREADY_EXISTS" });
  });

  it("recusa quem não pode cadastrar com `FORBIDDEN`", async () => {
    await expect(createProperty(buildInput(), MANAGER)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.properties.create" },
    });
  });

  it("dispara o erro interno pelo nome reservado", async () => {
    await expect(
      createProperty(buildInput({ name: MOCK_PROPERTY_ERROR_NAME }), HR),
    ).rejects.toMatchObject({ status: 500 });
  });

  it("devolve a `photoUrl` da foto enviada antes (ADR-015)", async () => {
    const { fileId } = await uploadImage({
      uri: "file:///foto.jpg",
      contentType: "image/jpeg",
      sizeBytes: 1024,
    });

    const property = await createProperty(
      buildInput({ photoFileId: fileId, photoDescription: "Fachada" }),
      HR,
    );

    expect(property).toMatchObject({
      photoFileId: fileId,
      photoUrl: "file:///foto.jpg",
      photoDescription: "Fachada",
    });
  });
});

describe("updateProperty", () => {
  function toUpdateInput(property, overrides = {}) {
    return {
      name: property.name,
      document: property.document,
      zipCode: property.zipCode,
      stateCode: property.stateCode,
      city: property.city,
      addressLine: property.addressLine,
      managers: property.managers?.map(({ id, primary }) => ({ id, primary })),
      ...overrides,
    };
  }

  it.each(["active", "inactive"])(
    "recusa `status` %s na edição, sem gravar (SPEC-005, cenário 2)",
    async (status) => {
      const created = await createInactivatable();
      const { property, etag } = await getProperty(created.id);

      await expect(
        updateProperty(created.id, toUpdateInput(property, { status, city: "Londrina" }), {
          etag,
          ...HR,
        }),
      ).rejects.toMatchObject({
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "status" },
      });
      await expect(getProperty(created.id)).resolves.toMatchObject({
        property: { city: "Curitiba", status: "active" },
        etag,
      });
    },
  );

  it("salva com o ETag da leitura e devolve um ETag novo", async () => {
    const created = await createInactivatable();
    const { property, etag } = await getProperty(created.id);

    const result = await updateProperty(
      created.id,
      toUpdateInput(property, { city: "Londrina" }),
      { etag, ...HR },
    );

    expect(result.property.city).toBe("Londrina");
    expect(result.etag).not.toBe(etag);
  });

  it("recusa `type`, que é imutável (ADR-017)", async () => {
    const { property, etag } = await getProperty(MOCK_PROPERTIES[1].id);

    await expect(
      updateProperty(property.id, toUpdateInput(property, { type: "hotel" }), {
        etag,
        ...HR,
      }),
    ).rejects.toMatchObject({ status: 400, details: { field: "type" } });
  });

  it("exige `If-Match` (428) e recusa versão antiga (412)", async () => {
    const created = await createInactivatable();
    const { property, etag } = await getProperty(created.id);

    await expect(
      updateProperty(created.id, toUpdateInput(property), HR),
    ).rejects.toMatchObject({ status: 428, code: "PRECONDITION_REQUIRED" });

    await updateProperty(created.id, toUpdateInput(property), { etag, ...HR });

    await expect(
      updateProperty(created.id, toUpdateInput(property), { etag, ...HR }),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("simula a edição concorrente pelo nome reservado", async () => {
    const created = await createInactivatable();
    const { property, etag } = await getProperty(created.id);

    await expect(
      updateProperty(
        created.id,
        toUpdateInput(property, { name: MOCK_PROPERTY_CONFLICT_NAME }),
        { etag, ...HR },
      ),
    ).rejects.toMatchObject({ status: 412 });
  });

  it("remove a foto quando `photoFileId` não vai no corpo", async () => {
    const { property, etag } = await getProperty(MOCK_PROPERTIES[0].id);
    expect(property.photoFileId).toBeTruthy();

    const result = await updateProperty(property.id, toUpdateInput(property), {
      etag,
      ...HR,
    });

    expect(result.property.photoFileId).toBeUndefined();
    expect(result.property.photoUrl).toBeUndefined();
  });

  it("apaga o opcional omitido, porque o `PUT` substitui a propriedade inteira", async () => {
    const { property, etag } = await getProperty(MOCK_PROPERTIES[3].id);
    expect(property.phone).toBeTruthy();
    expect(property.email).toBeTruthy();

    const result = await updateProperty(
      property.id,
      toUpdateInput(property, { email: property.email }),
      { etag, ...HR },
    );

    expect(result.property.phone).toBeUndefined();
    expect(result.property.email).toBe(property.email);
  });

  it("recusa quem não pode editar com `FORBIDDEN`", async () => {
    const { property, etag } = await getProperty(MOCK_PROPERTIES[2].id);

    await expect(
      updateProperty(property.id, toUpdateInput(property), { etag, ...MANAGER }),
    ).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.properties.update" },
    });
  });
});

describe("inactivateProperty", () => {
  it("inativa a propriedade sem vínculos", async () => {
    const created = await createInactivatable();
    const { etag } = await getProperty(created.id);

    const result = await inactivateProperty(created.id, { etag, ...HR });

    expect(result.property.status).toBe("inactive");
  });

  it("bloqueia por usuários, com os convites separados em `details.effects` (SPEC-005, D9)", async () => {
    // property-4 tem usuários e convites pendentes no mock de usuários.
    const { property, etag } = await getProperty("property-4");
    const linked = await usersOf(property.id, LINKED_STATUSES);
    const invitations = await usersOf(property.id, PENDING_INVITATION_STATUSES);

    const error = await inactivateProperty(property.id, { etag, ...HR }).catch((e) => e);

    expect(error).toMatchObject({ status: 409, code: "PROPERTY_HAS_LINKED_USERS" });
    expect(linked).toBeGreaterThan(0);
    expect(invitations).toBeGreaterThan(0);
    expect(error.details).toEqual({
      linkedUsersCount: linked,
      effects: { pendingInvitationsCount: invitations },
    });
  });

  it("o bloqueio e o detalhe batem com a lista de usuários da propriedade, em todas do mock", async () => {
    for (const fixture of MOCK_PROPERTIES) {
      const { property } = await getProperty(fixture.id);
      const linked = await usersOf(fixture.id, LINKED_STATUSES);
      const invitations = await usersOf(fixture.id, PENDING_INVITATION_STATUSES);
      const cancelled = await usersOf(fixture.id, [USER_STATUS.INVITATION_CANCELLED]);
      const listed = await listUsers(
        { page: 1, pageSize: 100, filters: { propertyId: fixture.id } },
        HR,
      );

      expect(property.collaboratorsCount).toBe(linked);
      // "Ver colaboradores" mostra os usuários com vínculo, os convites pendentes
      // e também os cancelados, que não contam no bloqueio (DEC-072 q6).
      expect(listed.pagination.totalItems).toBe(linked + invitations + cancelled);
    }
  });

  it("recusa a propriedade já inativa", async () => {
    const inactive = MOCK_PROPERTIES.find((item) => item.status === "inactive");
    const { etag } = await getProperty(inactive.id);

    await expect(
      inactivateProperty(inactive.id, { etag, ...HR }),
    ).rejects.toMatchObject({ status: 409, code: "PROPERTY_ALREADY_INACTIVE" });
  });

  it("exige `If-Match`", async () => {
    const created = await createInactivatable();

    await expect(inactivateProperty(created.id, HR)).rejects.toMatchObject({
      status: 428,
    });
  });
});

describe("uploadImage (mock do Serviço de Arquivos)", () => {
  it("recusa acima de 10 MB e tipo não aceito, como o `createFile`", async () => {
    await expect(
      uploadImage({ uri: "x", contentType: "image/jpeg", sizeBytes: 10485761 }),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR", details: { field: "sizeBytes" } });
    await expect(
      uploadImage({ uri: "x", contentType: "image/gif", sizeBytes: 10 }),
    ).rejects.toMatchObject({ details: { field: "contentType" } });
  });
});

// SPEC-013 (T002): as situações da tabela de casos
// (`contracts/casos-de-teste-dos-responsaveis.md`) que fazem sentido no app.
describe("SPEC-013 — situações da tabela de casos nas fixtures", () => {
  afterEach(() => {
    resetPropertiesMock();
  });

  const fixture = (id) => MOCK_PROPERTIES.find((property) => property.id === id);
  const idsOf = (managers) => managers.map((manager) => manager.id);

  it("P1: propriedade ativa com um responsável, o principal", () => {
    const { managers, status } = fixture(MOCK_MANAGER_CASES.P1);

    expect(status).toBe("active");
    // Com o cargo e a propriedade do vínculo dela (research D10).
    expect(managers).toEqual([
      {
        id: "manager-ana-prado",
        name: "Ana Prado",
        primary: true,
        jobTitleName: "Gerente de Hospedagem",
        linkPropertyName: "Sede Curitiba",
      },
    ]);
  });

  it("P2: propriedade ativa com dois responsáveis, o principal primeiro", () => {
    const { managers, status } = fixture(MOCK_MANAGER_CASES.P2);

    expect(status).toBe("active");
    expect(managers.map(({ name, primary }) => [name, primary])).toEqual([
      ["Carla Meneses", true],
      ["Eduarda Nogueira", false],
    ]);
  });

  it("P5: propriedade ativa com 5 responsáveis e um principal", () => {
    const { managers, status } = fixture(MOCK_MANAGER_CASES.P5);

    expect(status).toBe("active");
    expect(managers).toHaveLength(5);
    expect(managers.filter((manager) => manager.primary)).toHaveLength(1);
  });

  it("PI: propriedade inativa, sem responsáveis (RN-ORG-40)", () => {
    const property = fixture(MOCK_MANAGER_CASES.PI);

    expect(property.status).toBe("inactive");
    expect(property.managers ?? []).toEqual([]);
    expect(
      MOCK_PROPERTIES.filter((item) => item.status === "inactive").every(
        (item) => (item.managers ?? []).length === 0,
      ),
    ).toBe(true);
  });

  it("R: adicional em dois hotéis, sem ser o principal de nenhum (RN-ORG-51)", () => {
    const managedBy = MOCK_PROPERTIES.filter((property) =>
      idsOf(property.managers ?? []).includes(MOCK_MANAGER_CASES.R),
    );

    expect(managedBy.map((property) => property.type)).toEqual(["hotel", "hotel"]);
    managedBy.forEach((property) => {
      expect(property.managers.find((manager) => manager.id === MOCK_MANAGER_CASES.R).primary).toBe(
        false,
      );
    });
  });

  it("C1 e C2 são candidatos de `listPropertyManagers`, e NC não é", () => {
    const candidates = idsOf(MOCK_PROPERTY_MANAGERS);

    expect(candidates).toEqual(expect.arrayContaining([MOCK_MANAGER_CASES.C1, MOCK_MANAGER_CASES.C2]));
    expect(candidates).not.toContain(MOCK_MANAGER_CASES.NC);
  });

  it("toda propriedade ativa das fixtures tem de 1 a 5 responsáveis e exatamente um principal", () => {
    MOCK_PROPERTIES.filter((property) => property.status !== "inactive").forEach((property) => {
      expect(property.managers.length).toBeGreaterThanOrEqual(1);
      expect(property.managers.length).toBeLessThanOrEqual(5);
      expect(property.managers.filter((manager) => manager.primary)).toHaveLength(1);
      expect(property.managers[0].primary).toBe(true);
    });
  });
});

// SPEC-013 (T017): leitura de `managers`, com `managerId` e `managerName` só
// como fallback, e escrita só com `managers` (research D1).
describe("SPEC-013 — responsáveis na leitura", () => {
  afterEach(() => {
    resetPropertiesMock();
  });

  it("`getProperty` traz todos os responsáveis, o principal primeiro (cenário 1.1)", async () => {
    const { property } = await getProperty(MOCK_MANAGER_CASES.P2);

    expect(property.managers).toEqual([
      expect.objectContaining({ id: "manager-carla-meneses", name: "Carla Meneses", primary: true }),
      expect.objectContaining({ id: "manager-eduarda-nogueira", name: "Eduarda Nogueira", primary: false }),
    ]);
  });

  it("o aplicativo não vê os campos obsoletos `managerId` e `managerName`", async () => {
    const { property } = await getProperty(MOCK_MANAGER_CASES.P2);
    const { items } = await listProperties({ pageSize: 100 });

    expect(property).not.toHaveProperty("managerId");
    expect(property).not.toHaveProperty("managerName");
    items.forEach((item) => {
      expect(item).not.toHaveProperty("managerId");
      expect(item).not.toHaveProperty("managerName");
    });
  });

  it("`listProperties` traz `managers` em cada propriedade ativa, para o card", async () => {
    const { items } = await listProperties({ pageSize: 100 });
    const p2 = items.find((item) => item.id === MOCK_MANAGER_CASES.P2);

    expect(items.every((item) => item.managers.length > 0)).toBe(true);
    expect(p2.managers[0]).toEqual(expect.objectContaining({ name: "Carla Meneses", primary: true }));
  });

  it("a propriedade inativa vem sem `managers` (RN-ORG-40)", async () => {
    const { property } = await getProperty(MOCK_MANAGER_CASES.PI);

    expect(property).not.toHaveProperty("managers");
  });

  it("lê `managerId` e `managerName` só quando `managers` não vem (fallback de leitura)", () => {
    expect(withPropertyManagers({ id: "p1", managerId: "u1", managerName: "Ana" })).toEqual({
      id: "p1",
      managers: [{ id: "u1", name: "Ana", primary: true }],
    });
    expect(withPropertyManagers({ id: "p1", managerId: "u1" })).toEqual({
      id: "p1",
      managers: [{ id: "u1", primary: true }],
    });
    expect(withPropertyManagers({ id: "p1" })).toEqual({ id: "p1" });
  });

  it("com `managers`, ignora os campos obsoletos e põe o principal primeiro", () => {
    expect(
      withPropertyManagers({
        id: "p1",
        managerId: "u2",
        managerName: "Bia",
        managers: [
          { id: "u1", name: "Ana", primary: false },
          { id: "u2", name: "Bia", primary: true },
        ],
      }),
    ).toEqual({
      id: "p1",
      managers: [
        { id: "u2", name: "Bia", primary: true },
        { id: "u1", name: "Ana", primary: false },
      ],
    });
  });

  it("o responsável sem `name` continua na lista (Serviço de Usuários fora do ar)", () => {
    expect(withPropertyManagers({ managers: [{ id: "u1", primary: true }] }).managers).toEqual([
      { id: "u1", primary: true },
    ]);
  });
});

describe("SPEC-013 — responsáveis no cadastro", () => {
  const [C1, C2] = [MOCK_MANAGER_CASES.C1, MOCK_MANAGER_CASES.C2];

  afterEach(() => {
    resetPropertiesMock();
  });

  it("cadastra com C1 principal e C2 adicional; o detalhe traz os dois (cenário 1.1)", async () => {
    const created = await createProperty(
      buildInput({ managers: [{ id: C2, primary: false }, { id: C1, primary: true }] }),
      HR,
    );
    const { property } = await getProperty(created.id);

    expect(property.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1, true],
      [C2, false],
    ]);
    expect(property.managers[0].name).toBe("André Bittencourt");
  });

  it("um único item sem `primary` é o principal (cenário 1.2, RN-ORG-35)", async () => {
    const created = await createProperty(buildInput({ managers: [{ id: C1 }] }), HR);

    expect(created.managers).toEqual([
      expect.objectContaining({ id: C1, name: "André Bittencourt", primary: true }),
    ]);
  });

  it.each([
    ["sem principal", [{ id: C1 }, { id: C2 }]],
    ["com dois principais", [{ id: C1, primary: true }, { id: C2, primary: true }]],
  ])("recusa a lista %s em `managers`, sem gravar (cenário 1.3)", async (_case, managers) => {
    const before = (await listProperties({ pageSize: 100 })).pagination.totalItems;

    await expect(createProperty(buildInput({ managers }), HR)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "managers" },
    });
    expect((await listProperties({ pageSize: 100 })).pagination.totalItems).toBe(before);
  });

  it("recusa quem não é candidato e o repetido na posição do item, sem o valor (cenário 1.4)", async () => {
    await expect(
      createProperty(buildInput({ managers: [{ id: C1, primary: true }, { id: MOCK_MANAGER_CASES.NC }] }), HR),
    ).rejects.toMatchObject({ details: { field: "managers[1].id" } });
    await expect(
      createProperty(buildInput({ managers: [{ id: C1, primary: true }, { id: C1 }] }), HR),
    ).rejects.toMatchObject({ details: { field: "managers[1].id" } });
  });

  it("recusa mais de 5 responsáveis em `managers` (FR-011)", async () => {
    const six = MOCK_PROPERTY_MANAGERS.slice(0, 6).map(({ id }, index) => ({ id, primary: index === 0 }));

    await expect(createProperty(buildInput({ managers: six }), HR)).rejects.toMatchObject({
      status: 400,
      details: { field: "managers" },
    });
  });

  it.each([
    ["vazia", []],
    ["ausente", undefined],
  ])("recusa a lista %s em `managers` (RN-ORG-31)", async (_case, managers) => {
    await expect(createProperty(buildInput({ managers }), HR)).rejects.toMatchObject({
      status: 400,
      details: { field: "managers" },
    });
  });

  it("recusa `managerId`, que deixou de ser aceito (research D1)", async () => {
    await expect(
      createProperty(buildInput({ managerId: "manager-ana-prado" }), HR),
    ).rejects.toMatchObject({ status: 400, details: { field: "managerId" } });
  });
});

describe("SPEC-013 — responsáveis na edição", () => {
  afterEach(() => {
    resetPropertiesMock();
  });

  async function edit(id, managers) {
    const { property, etag } = await getProperty(id);
    const input = {
      name: property.name,
      document: property.document,
      zipCode: property.zipCode,
      stateCode: property.stateCode,
      city: property.city,
      addressLine: property.addressLine,
      ...(managers === undefined ? {} : { managers }),
    };

    return updateProperty(id, input, { etag, ...HR });
  }

  it("acrescentar um responsável mantém o principal; o novo é adicional (cenário 2.1)", async () => {
    const { property } = await edit(MOCK_MANAGER_CASES.P1, [
      { id: "manager-ana-prado", primary: true },
      { id: MOCK_MANAGER_CASES.C1, primary: false },
    ]);

    expect(property.managers.map(({ id, primary }) => [id, primary])).toEqual([
      ["manager-ana-prado", true],
      [MOCK_MANAGER_CASES.C1, false],
    ]);
  });

  it("troca o principal e mantém o anterior como adicional numa edição (cenário 2.2)", async () => {
    const { property } = await edit(MOCK_MANAGER_CASES.P2, [
      { id: "manager-carla-meneses", primary: false },
      { id: "manager-eduarda-nogueira", primary: true },
    ]);

    expect(property.managers.map(({ name, primary }) => [name, primary])).toEqual([
      ["Eduarda Nogueira", true],
      ["Carla Meneses", false],
    ]);
  });

  it("sem o principal e sem novo principal indicado, recusa e não promove ninguém (cenário 2.3)", async () => {
    await expect(
      edit(MOCK_MANAGER_CASES.P2, [
        { id: "manager-eduarda-nogueira", primary: false },
        { id: MOCK_MANAGER_CASES.C1, primary: false },
      ]),
    ).rejects.toMatchObject({ status: 400, details: { field: "managers" } });

    const { property } = await getProperty(MOCK_MANAGER_CASES.P2);
    expect(property.managers[0].name).toBe("Carla Meneses");
  });

  it.each([
    ["vazia", []],
    ["ausente", undefined],
  ])("recusa a lista %s na propriedade ativa (cenário 2.4)", async (_case, managers) => {
    await expect(edit(MOCK_MANAGER_CASES.P1, managers)).rejects.toMatchObject({
      status: 400,
      details: { field: "managers" },
    });
  });

  it("a troca de responsáveis muda a versão: a edição aberta antes recebe 412 (cenário 2.5)", async () => {
    const { etag } = await getProperty(MOCK_MANAGER_CASES.P2);

    await edit(MOCK_MANAGER_CASES.P2, [
      { id: "manager-carla-meneses", primary: true },
      { id: MOCK_MANAGER_CASES.C1, primary: false },
    ]);
    const { property } = await getProperty(MOCK_MANAGER_CASES.P2);

    await expect(
      updateProperty(
        property.id,
        {
          name: property.name,
          document: property.document,
          zipCode: property.zipCode,
          stateCode: property.stateCode,
          city: property.city,
          addressLine: property.addressLine,
          managers: [{ id: "manager-carla-meneses" }],
        },
        { etag, ...HR },
      ),
    ).rejects.toMatchObject({ status: 412, code: "PRECONDITION_FAILED" });
  });

  it("recusa o sexto responsável (cenário 2.7)", async () => {
    const { property } = await getProperty(MOCK_MANAGER_CASES.P5);

    await expect(
      edit(MOCK_MANAGER_CASES.P5, [
        ...property.managers.map(({ id, primary }) => ({ id, primary })),
        { id: MOCK_MANAGER_CASES.C1, primary: false },
      ]),
    ).rejects.toMatchObject({ status: 400, details: { field: "managers" } });
  });

  it("só confere os novos: quem já era responsável continua sem ser candidato de novo", async () => {
    const { property } = await getProperty(MOCK_MANAGER_CASES.P2);

    await expect(
      edit(
        MOCK_MANAGER_CASES.P2,
        property.managers.map(({ id, primary }) => ({ id, primary })),
      ),
    ).resolves.toMatchObject({ property: { id: MOCK_MANAGER_CASES.P2 } });
  });

  it("a propriedade inativa aceita a edição sem `managers` e recusa com itens", async () => {
    await expect(edit(MOCK_MANAGER_CASES.PI, undefined)).resolves.toMatchObject({
      property: { status: "inactive" },
    });
    await expect(
      edit(MOCK_MANAGER_CASES.PI, [{ id: MOCK_MANAGER_CASES.C1 }]),
    ).rejects.toMatchObject({ status: 400, details: { field: "managers" } });
  });

  it("a inativação encerra todos os responsáveis (RN-ORG-21)", async () => {
    const created = await createProperty(
      buildInput({ managers: [{ id: MOCK_MANAGER_CASES.C1, primary: true }, { id: MOCK_MANAGER_CASES.C2 }] }),
      HR,
    );
    const { etag } = await getProperty(created.id);

    const { property } = await inactivateProperty(created.id, { etag, ...HR });

    expect(property.status).toBe("inactive");
    expect(property).not.toHaveProperty("managers");
  });
});

// SPEC-018, T005: os colaboradores vinculados, com os usuários do mock.
describe("SPEC-018 — listPropertyLinkedUsers (mock)", () => {
  const ADMIN = { roles: [ROLES.ADMIN] };

  async function namesOf(params, context = ADMIN) {
    const { items } = await listPropertyLinkedUsers("property-4", { pageSize: 10, ...params }, context);
    return items.map((item) => item.name ?? null);
  }

  it("traz só quem tem vínculo, por nome, com quem não tem nome por último", async () => {
    // Rede Andrade Manaus também tem convites, pendentes e cancelado, que não
    // entram. Débora Campos ainda não fez o autocadastro: vem sem nome.
    expect(await namesOf()).toEqual([
      "Bruno Tavares",
      "Carlos Menezes",
      "Fernanda Lima",
      "Otávio Prates",
      "Rafael Costa",
      null,
    ]);
    expect(await usersOf("property-4", LINKED_STATUSES)).toBe(6);
  });

  it("devolve os campos do `LinkedUser`, com o setor e o cargo do vínculo", async () => {
    const { items } = await listPropertyLinkedUsers("property-4", { pageSize: 10 }, ADMIN);

    expect(items[1]).toEqual({
      id: "user-2",
      name: "Carlos Menezes",
      email: "carlos.menezes@redeandrade.com.br",
      sector: { id: "sector-recepcao", name: "Recepção" },
      jobTitle: { id: "job-title-recepcionista", name: "Recepcionista" },
    });
    expect(items[5]).not.toHaveProperty("name");
  });

  it("sem `users.personalData.read`, o e-mail não existe no objeto", () => {
    // Nenhum perfil do mock lê os vínculos sem ler os dados pessoais: a regra é
    // conferida na função que monta os itens.
    const { items } = listPropertyUserLinks("property-4", { page: 1, pageSize: 10 }, MANAGER);

    expect(items).toHaveLength(6);
    items.forEach((item) => expect(item).not.toHaveProperty("email"));
  });

  it("pagina e busca no nome, sem diferenciar maiúsculas e acentos", async () => {
    const third = await listPropertyLinkedUsers("property-4", { page: 3, pageSize: 2 }, ADMIN);

    expect(third.items.map((item) => item.name)).toEqual(["Rafael Costa", undefined]);
    expect(third.pagination).toEqual({ page: 3, pageSize: 2, totalItems: 6, totalPages: 3 });
    expect(await namesOf({ search: "OTAVIO" })).toEqual(["Otávio Prates"]);
    // Não procura no e-mail nem no cargo.
    expect(await namesOf({ search: "redeandrade" })).toEqual([]);
    expect(await namesOf({ search: "recepcionista" })).toEqual([]);
  });

  it("a quantidade de convites só vem na primeira página, sem busca", async () => {
    const pendingInvitationsCount = await usersOf("property-4", PENDING_INVITATION_STATUSES);
    const read = (params) => listPropertyLinkedUsers("property-4", { pageSize: 2, ...params }, ADMIN);

    expect(await read({ page: 1 })).toMatchObject({ pendingInvitationsCount });
    expect(await read({ page: 2 })).not.toHaveProperty("pendingInvitationsCount");
    expect(await read({ page: 1, search: "ana" })).not.toHaveProperty("pendingInvitationsCount");
  });

  it("sem `users.links.read`, recusa com a permissão que falta", async () => {
    await expect(listPropertyLinkedUsers("property-4", {}, HR)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "users.links.read" },
    });
  });

  it("responde 404 para a propriedade que não existe", async () => {
    await expect(listPropertyLinkedUsers("property-999", {}, ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "PROPERTY_NOT_FOUND",
    });
  });
});
