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
  listPropertyManagers,
  lookupPropertyAddress,
  updateProperty,
} = require("../properties/properties-service");
const { uploadImage } = require("../files/files-service");
const {
  MOCK_PROPERTIES,
  sectorsOfType,
} = require("../mocks/fixtures/properties-fixtures");
const {
  MOCK_PROPERTY_CONFLICT_NAME,
  MOCK_PROPERTY_ERROR_NAME,
} = require("../mocks/fixtures/property-form-fixtures");
const { ROLES } = require("../permissions/roles");
const { listUsers } = require("../users/users-service");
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
    managerId: "manager-ana-prado",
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
    expect(property.history[0].occurredAt).toMatch(/^\d{4}-\d{2}-\d{2}T/);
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
    "managerId",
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
      managerId: property.managerId,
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
      const listed = await listUsers(
        { page: 1, pageSize: 100, filters: { propertyId: fixture.id } },
        HR,
      );

      expect(property.collaboratorsCount).toBe(linked);
      // "Ver colaboradores" mostra os usuários com vínculo e os convites pendentes.
      expect(listed.pagination.totalItems).toBe(linked + invitations);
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
