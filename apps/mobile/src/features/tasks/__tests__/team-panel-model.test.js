// Modelo do Painel da equipe (SPEC-038; frames TAR 38.01 a 38.16): os textos, as opções
// do filtro e a classificação das falhas.
import {
  assignNoticeOf,
  canFilter,
  filterParamsOf,
  firstNameOf,
  isTeamIdle,
  memberDetailOf,
  NO_FILTER,
  openLabelOf,
  overdueLabelOf,
  propertyOptionsOf,
  sectorOptionsOf,
  subtitleOf,
  TEAM_FAILURE,
  teamFailureOf,
  teamOfflineMessageOf,
  teamTaskPersonLineOf,
  updatedLabelOf,
  withProperty,
  withSector,
} from "../team/team-panel-model";
import { ApiRequestError } from "@/services/http/errors";

const unit = (propertyId, propertyName, sectorId, sectorName) => ({
  propertyId,
  propertyName,
  sectorId,
  sectorName,
});
const BATEL_ROOMS = unit("batel", "Hotel Batel", "governanca", "Governança");
const BATEL_FRONT = unit("batel", "Hotel Batel", "recepcao", "Recepção");
const CENTRO_ROOMS = unit("centro", "Hotel Centro", "governanca", "Governança");
const people = (count) => Array.from({ length: count }, (_, index) => ({ id: `p${index}` }));

describe("linha abaixo do título", () => {
  it("de uma equipe só, diz o setor e a propriedade (TAR 38.01)", () => {
    expect(subtitleOf({ units: [BATEL_ROOMS], members: people(6) })).toBe(
      "Equipe de governança · Hotel Batel · 6 pessoas",
    );
    expect(subtitleOf({ units: [BATEL_ROOMS], members: people(1) })).toBe(
      "Equipe de governança · Hotel Batel · 1 pessoa",
    );
  });

  it("mantém a sigla do setor em maiúsculas", () => {
    const units = [unit("batel", "Hotel Batel", "ti", "TI e Sistemas")];

    expect(subtitleOf({ units, members: people(2) })).toBe(
      "Equipe de TI e sistemas · Hotel Batel · 2 pessoas",
    );
  });

  it("de mais de uma equipe, conta as equipes e as propriedades (TAR 38.08)", () => {
    expect(subtitleOf({ units: [BATEL_ROOMS, CENTRO_ROOMS], members: people(9) })).toBe(
      "2 equipes · 2 propriedades · 9 pessoas",
    );
    expect(subtitleOf({ units: [BATEL_ROOMS, BATEL_FRONT], members: people(0) })).toBe(
      "2 equipes · 1 propriedade · 0 pessoas",
    );
  });

  it("com o filtro numa equipe, diz qual (TAR 38.10)", () => {
    const units = [BATEL_ROOMS, BATEL_FRONT, CENTRO_ROOMS];

    expect(
      subtitleOf({ units, members: people(3) }, { propertyId: "batel", sectorId: "governanca" }),
    ).toBe("Governança · Hotel Batel · 3 pessoas");
    expect(
      subtitleOf({ units, members: people(5) }, { propertyId: "batel", sectorId: null }),
    ).toBe("2 equipes · 1 propriedade · 5 pessoas");
  });
});

describe("filtro", () => {
  const units = [BATEL_ROOMS, BATEL_FRONT, CENTRO_ROOMS];

  it("só aparece com mais de uma unidade (cenário 4.3)", () => {
    expect(canFilter([BATEL_ROOMS])).toBe(false);
    expect(canFilter(units)).toBe(true);
  });

  it("cada propriedade aparece uma vez, e os setores são os da escolhida", () => {
    expect(propertyOptionsOf(units)).toEqual([
      { label: "Hotel Batel", value: "batel" },
      { label: "Hotel Centro", value: "centro" },
    ]);
    expect(sectorOptionsOf(units, "batel").map(({ label }) => label)).toEqual([
      "Governança",
      "Recepção",
    ]);
  });

  it("sem propriedade, o setor diz de qual é, e escolher leva as duas", () => {
    const options = sectorOptionsOf(units, null);

    expect(options.map(({ label }) => label)).toEqual([
      "Governança · Hotel Batel",
      "Recepção · Hotel Batel",
      "Governança · Hotel Centro",
    ]);
    expect(withSector(units, options[2].value)).toEqual({
      propertyId: "centro",
      sectorId: "governanca",
    });
    expect(sectorOptionsOf([BATEL_ROOMS, BATEL_FRONT], null).map(({ label }) => label)).toEqual([
      "Governança",
      "Recepção",
    ]);
  });

  it("trocar a propriedade tira o setor da anterior", () => {
    const filter = { propertyId: "batel", sectorId: "recepcao" };

    expect(withProperty(filter, "centro")).toEqual({ propertyId: "centro", sectorId: null });
    expect(withProperty(filter, "batel")).toBe(filter);
    expect(withProperty(filter, null)).toEqual(NO_FILTER);
  });

  it("o setor só vai ao servidor com a propriedade", () => {
    expect(filterParamsOf(NO_FILTER)).toEqual({});
    expect(filterParamsOf({ propertyId: "batel", sectorId: null })).toEqual({ propertyId: "batel" });
    expect(filterParamsOf({ propertyId: "batel", sectorId: "recepcao" })).toEqual({
      propertyId: "batel",
      sectorId: "recepcao",
    });
  });
});

describe("pessoa", () => {
  const LUCIA = {
    id: "lucia",
    name: "Lúcia Martins",
    jobTitleName: "Camareira",
    propertyName: "Hotel Batel",
    openCount: 1,
    overdueCount: 0,
    canAssign: true,
  };
  const PAULA = { ...LUCIA, name: "Paula Ribeiro", propertyName: "Hotel Centro", canAssign: false };

  it("escreve os números no singular e no plural", () => {
    expect([openLabelOf(LUCIA), overdueLabelOf(LUCIA)]).toEqual(["1 aberta", "0 atrasadas"]);
    expect([
      openLabelOf({ openCount: 5 }),
      overdueLabelOf({ overdueCount: 1 }),
      overdueLabelOf({ overdueCount: 2 }),
    ]).toEqual(["5 abertas", "1 atrasada", "2 atrasadas"]);
  });

  it("mostra o cargo com a propriedade, ou só a propriedade", () => {
    expect(memberDetailOf(LUCIA)).toBe("Camareira · Hotel Batel");
    expect(memberDetailOf({ ...LUCIA, jobTitleName: undefined })).toBe("Hotel Batel");
    expect(firstNameOf(" Lúcia  Martins")).toBe("Lúcia");
  });

  it("explica por que não atribui a quem é de outra propriedade (TAR 38.16)", () => {
    expect(assignNoticeOf(PAULA, [LUCIA, PAULA])).toBe(
      "Paula Ribeiro é do Hotel Centro. Você acompanha as tarefas dessa pessoa, mas só atribui tarefas a colegas do Hotel Batel.",
    );
    expect(assignNoticeOf({ ...PAULA, propertyName: "Pousada Andrade" }, [PAULA])).toBe(
      "Paula Ribeiro é da Pousada Andrade. Você acompanha as tarefas dessa pessoa, mas só atribui tarefas a colegas da sua propriedade.",
    );
  });

  it("diz quem criou cada tarefa (TAR 38.11)", () => {
    const item = { createdBy: { id: "carla", name: "Carla Souza" } };

    expect(teamTaskPersonLineOf(item, "gestor")).toBe("De Carla Souza");
    expect(teamTaskPersonLineOf(item, "carla")).toBe("Criada por você");
    expect(teamTaskPersonLineOf({}, "gestor")).toBeNull();
  });
});

describe("hora dos dados", () => {
  // Datas no fuso do aparelho, para o teste não depender dele.
  const now = new Date(2026, 11, 14, 10, 0);
  const at = (...parts) => new Date(...parts).toISOString();

  it("mostra a hora de hoje, e o dia quando é outro", () => {
    expect(updatedLabelOf(at(2026, 11, 14, 9, 42), now)).toBe("Atualizado às 09:42");
    expect(updatedLabelOf(at(2026, 11, 13, 18, 5), now)).toBe("Atualizado ontem às 18:05");
    expect(updatedLabelOf(at(2026, 11, 12, 18, 5), now)).toBe("Atualizado em 12/12 às 18:05");
  });

  it("sem conexão, diz de quando são os dados (TAR 38.05)", () => {
    expect(teamOfflineMessageOf(at(2026, 11, 14, 9, 42), { now })).toBe(
      "Sem internet. Você vê os dados de hoje às 09:42. Atribuir tarefa volta quando a internet voltar.",
    );
    expect(teamOfflineMessageOf(at(2026, 11, 12, 9, 42), { now, canAssign: false })).toBe(
      "Sem internet. Você vê os dados de 12/12 às 09:42.",
    );
  });
});

it("a equipe sem tarefas é a que tem pessoas e nenhuma aberta nem concluída (TAR 38.03)", () => {
  const indicators = { open: 0, overdue: 0, completedLast30Days: 0, onTimePercent: null };

  expect(isTeamIdle({ indicators, members: people(2) })).toBe(true);
  expect(isTeamIdle({ indicators, members: [] })).toBe(false);
  expect(isTeamIdle({ indicators: { ...indicators, open: 1 }, members: people(2) })).toBe(false);
  expect(
    isTeamIdle({ indicators: { ...indicators, completedLast30Days: 1 }, members: people(2) }),
  ).toBe(false);
});

it.each([
  [403, "TASK_TEAM_NOT_MANAGER", TEAM_FAILURE.NOT_MANAGER],
  [403, "FORBIDDEN", TEAM_FAILURE.FORBIDDEN],
  [404, "TASK_NOT_FOUND", TEAM_FAILURE.UNAVAILABLE],
  [400, "VALIDATION_ERROR", TEAM_FAILURE.VALIDATION],
  [503, "SERVICE_UNAVAILABLE", TEAM_FAILURE.SERVER],
  [0, "NETWORK_ERROR", TEAM_FAILURE.OFFLINE],
])("classifica %s %s", (status, code, failure) => {
  expect(teamFailureOf(new ApiRequestError("Falha.", { status, code }))).toBe(failure);
});
