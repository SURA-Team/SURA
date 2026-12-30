// Textos e estados das telas de pasta (SPEC-002, T039; frames ARQ 02.01 a 02.16 e
// 02.49). As regras de acesso são do servidor; aqui só a escolha da tela e os textos.

const {
  FOLDER_LOAD_STATES,
  FOLDER_NAME_MAX_LENGTH,
  describeAccessSummary,
  describeCreateLocation,
  describeDeleteRefusal,
  describeEmergencyRemaining,
  describeLocation,
  describeOwnerLong,
  describeOwnerShort,
  describeParent,
  folderErrorState,
  folderFormError,
  groupFoldersByOwner,
  nameConflictMessage,
  validateFolderName,
} = require("../folder-model");
const { describeGrant, unitChoices } = require("../folder-access-model");

const FINANCE = { propertyId: "property-sede", propertyName: "Sede Curitiba", sectorId: "s-fin", sectorName: "Financeiro" };
const BATEL = { propertyId: "property-batel", propertyName: "Hotel Batel" };
const CONTRACTS = [{ id: "folder-contratos", name: "Contratos" }];

describe("estado da tela pela resposta do servidor", () => {
  it("FOLDER_ACCESS_DENIED vira sem acesso, com a razão (ARQ 02.07)", () => {
    expect(folderErrorState({ code: "FOLDER_ACCESS_DENIED", details: { reason: "adminOnly" } })).toEqual({
      state: FOLDER_LOAD_STATES.DENIED,
      reason: "adminOnly",
    });
    expect(folderErrorState({ code: "FOLDER_ACCESS_DENIED" }).reason).toBe("folderAccess");
  });

  it("pasta inexistente, sem permissão e falha viram estados próprios (ARQ 02.06)", () => {
    expect(folderErrorState({ code: "FOLDER_NOT_FOUND" }).state).toBe(FOLDER_LOAD_STATES.NOT_FOUND);
    expect(folderErrorState({ code: "FORBIDDEN" }).state).toBe(FOLDER_LOAD_STATES.FORBIDDEN);
    expect(folderErrorState({ code: "SERVICE_UNAVAILABLE" }).state).toBe(FOLDER_LOAD_STATES.ERROR);
    expect(folderErrorState(undefined).state).toBe(FOLDER_LOAD_STATES.ERROR);
  });
});

describe("unidade dona e resumo de quem acessa", () => {
  it("nomeia a unidade dona na lista e no conteúdo (ARQ 02.01, 02.02 e 02.49)", () => {
    expect(describeOwnerShort(FINANCE)).toBe("do Financeiro");
    expect(describeOwnerShort(BATEL)).toBe("do Hotel Batel");
    expect(describeOwnerLong(FINANCE)).toBe("do setor Financeiro");
    expect(describeOwnerLong(BATEL)).toBe("do Hotel Batel");
  });

  it("agrupa as pastas pela unidade dona na visão da Diretoria (ARQ 02.08)", () => {
    const groups = groupFoldersByOwner([
      { id: "a", ownerUnit: FINANCE },
      { id: "b", ownerUnit: BATEL },
      { id: "c", ownerUnit: FINANCE },
    ]);
    expect(groups.map((group) => group.label)).toEqual(["SEDE CURITIBA · FINANCEIRO", "HOTEL BATEL"]);
    expect(groups[0].folders.map((folder) => folder.id)).toEqual(["a", "c"]);
  });

  it("resume as concessões e conta só as pessoas vigentes (ARQ 02.02 e 02.09)", () => {
    const grants = [
      { type: "role", roleName: "Gestor" },
      { type: "property", propertyName: "Hotel Batel" },
      { type: "user", userName: "Ana", expired: false },
      { type: "user", userName: "Bia", expired: true },
    ];
    expect(describeAccessSummary(grants)).toBe("Gestor e Hotel Batel");
    expect(describeAccessSummary(grants, { withExceptions: true })).toBe("Gestor, Hotel Batel e 1 pessoa (exceção)");
    expect(describeAccessSummary([])).toBe("só a unidade dona");
  });
});

describe("setor da sede e setor de outra propriedade (ARQ 02.17 e 02.22)", () => {
  const property = (propertyId, propertyName, type, sectorName) => ({
    propertyId,
    propertyName,
    type,
    sectors: [{ sectorId: `sector-${propertyId}`, sectorName }],
  });
  const SEDE = property("property-sede", "Sede Curitiba", "headquarters", "Compras");
  const HOTEL = property("property-batel", "Hotel Batel", "hotel", "Recepção");
  const sectorsOf = (properties, search) =>
    unitChoices({ properties }, [], search)
      .filter((choice) => choice.grant.type === "propertySector")
      .map((choice) => `${choice.title}: ${choice.subtitle}`);

  it("em \"Dar acesso\", só o setor da sede diz \"Setor da sede\"", () => {
    expect(sectorsOf([HOTEL, SEDE])).toEqual(["Recepção: Setor · Hotel Batel", "Compras: Setor da sede"]);
  });

  it("com mais de uma sede, os setores ficam com o nome da propriedade", () => {
    const other = property("property-sede-2", "Sede Londrina", "headquarters", "Compras");
    expect(sectorsOf([SEDE, other])).toEqual(["Compras: Setor · Sede Curitiba", "Compras: Setor · Sede Londrina"]);
  });

  it("a busca pelo nome da sede ainda acha os setores dela", () => {
    expect(sectorsOf([HOTEL, SEDE], "curitiba")).toEqual(["Compras: Setor da sede"]);
  });

  it("na lista, só diz \"Setor da sede\" quando o tipo da propriedade é conhecido", () => {
    const grant = {
      type: "propertySector",
      propertyId: "property-sede",
      propertyName: "Sede Curitiba",
      sectorName: "Compras",
    };
    expect(describeGrant(grant).subtitle).toBe("Setor · Sede Curitiba");
    expect(describeGrant(grant, [HOTEL, SEDE]).subtitle).toBe("Setor da sede");
    expect(describeGrant({ ...grant, propertyId: "property-batel", propertyName: "Hotel Batel" }, [HOTEL, SEDE]).subtitle).toBe(
      "Setor · Hotel Batel",
    );
  });
});

describe("criar, renomear e excluir", () => {
  it("recusa o nome vazio ou longo demais antes de chamar o servidor (ARQ 02.10)", () => {
    expect(validateFolderName("   ").error).toBe("Informe o nome da pasta.");
    expect(validateFolderName("a".repeat(FOLDER_NAME_MAX_LENGTH + 1)).error).toBe(
      `Use até ${FOLDER_NAME_MAX_LENGTH} caracteres.`,
    );
    expect(validateFolderName("  Notas   2026 ")).toEqual({ name: "Notas 2026", error: null });
  });

  it("diz onde a pasta será criada e que o acesso não é herdado (ARQ 02.10)", () => {
    expect(describeCreateLocation(CONTRACTS, FINANCE)).toBe(
      "A pasta será criada em Arquivos › Contratos, no setor Financeiro. Quem acessa a pasta de cima não acessa esta automaticamente.",
    );
    expect(describeCreateLocation([])).toBe("A pasta será criada em Arquivos.");
  });

  it("cita a pasta de cima no nome repetido, na criação e na renomeação (ARQ 02.11, US1-c12)", () => {
    expect(describeLocation(CONTRACTS)).toBe("Arquivos › Contratos");
    expect(describeParent(CONTRACTS)).toBe("Contratos");
    expect(describeParent([])).toBe("Arquivos");
    expect(nameConflictMessage("2026", CONTRACTS)).toBe('Já existe uma pasta "2026" em Contratos. Escolha outro nome.');
    expect(folderFormError({ code: "FOLDER_NAME_ALREADY_EXISTS" }, "Fiscal", [])).toBe(
      'Já existe uma pasta "Fiscal" em Arquivos. Escolha outro nome.',
    );
    expect(folderFormError({ code: "VALIDATION_ERROR", details: { field: "name" } }, "x", [])).toBe(
      "Revise o nome da pasta.",
    );
    expect(folderFormError({ code: "SERVICE_UNAVAILABLE" }, "x", [])).toBeNull();
  });

  it("explica a exclusão recusada sem as quantidades, que o contrato não traz (ARQ 02.14)", () => {
    expect(describeDeleteRefusal({ hasFiles: true, hasSubfolders: true })).toBe(
      "Só pastas vazias podem ser excluídas. Tire os arquivos e as subpastas antes. Arquivos em verificação também contam. Nada foi removido.",
    );
    expect(describeDeleteRefusal({ hasFiles: true })).toContain("Tire os arquivos antes.");
  });
});

describe("tempo restante do acesso de emergência (ARQ 02.40)", () => {
  it("mostra o fim e os minutos que faltam e some quando o prazo acaba", () => {
    const now = Date.parse("2026-12-11T14:04:00Z");
    const expiresAt = new Date(now + 58 * 60000).toISOString();
    expect(describeEmergencyRemaining(expiresAt, now)).toMatch(/^Termina às \d{2}:\d{2} \(faltam 58 min\)$/);
    expect(describeEmergencyRemaining(new Date(now - 1000).toISOString(), now)).toBeNull();
    expect(describeEmergencyRemaining(undefined, now)).toBeNull();
  });
});
