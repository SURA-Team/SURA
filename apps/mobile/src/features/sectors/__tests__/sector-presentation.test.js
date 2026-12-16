import {
  SECTOR_WITHOUT_PRESENCE_LABEL,
  describeBlockingPropertyTypes,
  describeLeavingJobTitles,
  describePendingInvitationsEffect,
  getBlockingPropertyTypeLabels,
  getJobTitleInitials,
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
  getSectorPresenceLabel,
  getSectorStatusPresentation,
  getSectorTypeLabel,
  isHeadquartersOnly,
} from "../sector-presentation";

describe("formatSectorPropertiesCount", () => {
  it("usa o nome do que é contado quando a presença é um tipo só", () => {
    expect(formatSectorPropertiesCount(70, ["hotels"])).toBe("70 hotéis");
    expect(formatSectorPropertiesCount(2, ["headquarters"])).toBe("2 sedes");
  });

  it("concorda com o singular", () => {
    expect(formatSectorPropertiesCount(1, ["hotels"])).toBe("1 hotel");
    expect(formatSectorPropertiesCount(1, ["headquarters"])).toBe("1 sede");
  });

  it("conta propriedades nos dois tipos ou sem presença", () => {
    expect(formatSectorPropertiesCount(30, ["hotels", "headquarters"])).toBe(
      "30 propriedades",
    );
    expect(formatSectorPropertiesCount(0, [])).toBe("0 propriedades");
  });
});

describe("formatCollaboratorsCount", () => {
  it("concorda com o número", () => {
    expect(formatCollaboratorsCount(1)).toBe("1 colaborador");
    expect(formatCollaboratorsCount(999)).toBe("999 colaboradores");
  });
});

describe("getSectorPresenceLabel (ADR-017)", () => {
  it("mostra a lista: Hotéis, Sedes ou Hotéis e sedes", () => {
    expect(getSectorPresenceLabel(["hotels"])).toBe("Hotéis");
    expect(getSectorPresenceLabel(["headquarters"])).toBe("Sedes");
    expect(getSectorPresenceLabel(["headquarters", "hotels"])).toBe("Hotéis e sedes");
  });

  it("dá o texto das Mensagens ao setor sem vínculo, sem erro", () => {
    expect(SECTOR_WITHOUT_PRESENCE_LABEL).toBe("Não vinculado a hotéis nem a sedes");
    expect(getSectorPresenceLabel([])).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
    expect(getSectorPresenceLabel(undefined)).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
    expect(getSectorPresenceLabel(["outro"])).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
  });
});

describe("isHeadquartersOnly", () => {
  it("só é verdadeiro com presença exclusiva em sedes", () => {
    expect(isHeadquartersOnly(["headquarters"])).toBe(true);
    expect(isHeadquartersOnly(["hotels", "headquarters"])).toBe(false);
    expect(isHeadquartersOnly([])).toBe(false);
  });
});

describe("rótulos", () => {
  it("traduz o tipo, com um texto para o que não se conhece", () => {
    expect(getSectorTypeLabel("administrative")).toBe("Administrativo");
    // O mesmo rótulo do contrato (getSectorFormOptions) e do relatório.
    expect(getSectorTypeLabel("support")).toBe("Suporte");
    expect(getSectorTypeLabel("x")).toBe("Não informado");
  });

  it("trata status desconhecido como inativo", () => {
    expect(getSectorStatusPresentation("active").label).toBe("Ativo");
    expect(getSectorStatusPresentation("x").label).toBe("Inativo");
  });
});

// SPEC-006, história 4 (D16); seção 5 de
// specs/006-setores/contracts/regras-do-aplicativo.md.
describe("edição: troca de nome e comparação de versões", () => {
  const {
    describeSectorVersionChanges,
    hasSectorNameChanged,
  } = require("../sector-presentation");

  it("só o tipo mudou: sem pop-up", () => {
    expect(hasSectorNameChanged("Recepção", "Recepção")).toBe(false);
  });

  it("nome com espaço a mais nas pontas: sem pop-up", () => {
    expect(hasSectorNameChanged("Recepção", "  Recepção ")).toBe(false);
  });

  it("nome novo: pop-up", () => {
    expect(hasSectorNameChanged("Recepção", "Recepção Central")).toBe(true);
  });

  it("lista só os campos que diferem, com o valor anterior e o novo", () => {
    expect(
      describeSectorVersionChanges(
        { name: "Recepção", type: "operational" },
        { name: "Recepção", type: "support" },
      ),
    ).toEqual([
      {
        field: "type",
        label: "Tipo",
        before: getSectorTypeLabel("operational"),
        after: getSectorTypeLabel("support"),
      },
    ]);
    expect(
      describeSectorVersionChanges(
        { name: "Recepção", type: "operational" },
        { name: "Recepção Central", type: "operational" },
      ),
    ).toEqual([{ field: "name", label: "Nome", before: "Recepção", after: "Recepção Central" }]);
  });

  it("sem diferença, ou sem a versão atual, nenhum campo", () => {
    const sector = { name: "Recepção", type: "operational" };

    expect(describeSectorVersionChanges(sector, { ...sector })).toEqual([]);
    expect(describeSectorVersionChanges(sector, null)).toEqual([]);
  });
});

describe("inativação (SPEC-006, história 3; regras do aplicativo, seção 3)", () => {
  it("linha dos cargos na confirmação com n = 0, 1 e 3 e com a lista sem carregar", () => {
    expect(describeLeavingJobTitles(0)).toBeNull();
    expect(describeLeavingJobTitles(null)).toBeNull();
    expect(describeLeavingJobTitles(undefined)).toBeNull();
    expect(describeLeavingJobTitles(1)).toBe(
      "1 cargo sai da lista deste setor e continua ativo nos demais setores.",
    );
    expect(describeLeavingJobTitles(3)).toBe(
      "3 cargos saem da lista deste setor e continuam ativos nos demais setores.",
    );
  });

  it("bloqueio com `[hotel]`, `[headquarters]` e `[hotel, headquarters]`", () => {
    expect(describeBlockingPropertyTypes(["hotel"])).toBe("Hotel");
    expect(describeBlockingPropertyTypes(["headquarters"])).toBe("Sede");
    expect(describeBlockingPropertyTypes(["headquarters", "hotel"])).toBe("Hotel e Sede");
    expect(getBlockingPropertyTypeLabels(["hotel", "headquarters"])).toEqual(["Hotel", "Sede"]);
    expect(getBlockingPropertyTypeLabels(undefined)).toEqual([]);
  });

  it("complemento dos convites com 0, 1 e 4", () => {
    expect(describePendingInvitationsEffect(0)).toBeNull();
    expect(describePendingInvitationsEffect(1)).toBe(
      "Ao inativar, 1 convite pendente será cancelado.",
    );
    expect(describePendingInvitationsEffect(4)).toBe(
      "Ao inativar, 4 convites pendentes serão cancelados.",
    );
  });

  it("sigla do cargo a partir do nome, como no SET 06.32", () => {
    expect(getJobTitleInitials("Gerente de Recepção")).toBe("GR");
    expect(getJobTitleInitials("Recepcionista Sênior")).toBe("RS");
    expect(getJobTitleInitials("Recepcionista")).toBe("RE");
    expect(getJobTitleInitials("Concierge")).toBe("CO");
    expect(getJobTitleInitials("  auxiliar   noturno ")).toBe("AN");
    expect(getJobTitleInitials("")).toBe("?");
  });
});
