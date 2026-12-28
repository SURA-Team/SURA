import { HISTORY_ACTIONS } from "../../history/history-constants";
import { sectorsOfType } from "./properties-fixtures";

// Histórico simulado da estrutura (SPEC-012), no formato `HistoryEntry` do
// contrato `estrutura-organizacional.openapi.yaml`. Os itens são gerados de forma
// determinística a partir do registro, com datas relativas a `now`, e cobrem os
// casos que a tela trata: nome de quem fez e de referência `null`, origem do
// efeito automático, foto, vínculos e mais de uma página.

const DAY_MS = 86400000;
const MINUTE_MS = 60000;

const HELENA = Object.freeze({ id: "manager-helena-vasques", name: "Helena Vasques" });
const CAMILA = Object.freeze({ id: "manager-camila-antunes", name: "Camila Antunes" });
const BRUNO = Object.freeze({ id: "manager-bruno-salgado", name: "Bruno Salgado" });
// O Serviço de Usuários não respondeu na gravação (FR-014).
const UNNAMED = Object.freeze({ id: "manager-diego-fontes", name: null });

/** Quem fez, quando o mock grava um item na execução atual. */
export const MOCK_HISTORY_ACTOR = HELENA;

function daysAgo(now, days, minutes = 0) {
  return new Date(now.getTime() - days * DAY_MS - minutes * MINUTE_MS).toISOString();
}

function change(field, previousValue, newValue) {
  return { field, previousValue, newValue };
}

function refsOf(records) {
  return records.map(({ id, name }) => ({ id, name: name ?? null }));
}

/** Lista de referências: identificadores nos valores e nomes à parte. */
function listChange(field, previous, next) {
  return {
    ...change(
      field,
      previous.map(({ id }) => id),
      next.map(({ id }) => id),
    ),
    previousReferences: refsOf(previous),
    newReferences: refsOf(next),
  };
}

/**
 * Troca de responsáveis, com o principal na primeira posição e gravado à parte
 * (SPEC-012, pesquisa D17). Sem `primary`, o principal é o primeiro de cada lista.
 *
 * @param {{ previous?: string | null, next?: string | null }} [primary]
 */
export function managersChange(previous, next, primary = {}) {
  return {
    ...listChange("managers", previous, next),
    previousPrimaryId: "previous" in primary ? primary.previous : (previous[0]?.id ?? null),
    newPrimaryId: "next" in primary ? primary.next : (next[0]?.id ?? null),
  };
}

/** Cargo superior: um identificador ou `null`. */
function parentChange(previous, next) {
  return {
    ...change("parentJobTitleId", previous?.id ?? null, next?.id ?? null),
    previousReferences: previous ? refsOf([previous]) : [],
    newReferences: next ? refsOf([next]) : [],
  };
}

/**
 * Transforma `[dias atrás, minutos, ação, quem, campos, origem]` em itens do
 * mais recente para o mais antigo. `reason` é sempre `null`: hoje nenhuma
 * operação de Estrutura Organizacional recebe motivo.
 */
function buildEntries(subject, now, rows) {
  return rows
    .map(([days, minutes, action, actor, changes = [], origin], index) => ({
      id: `history-${subject}-${index + 1}`,
      occurredAt: daysAgo(now, days, minutes),
      action,
      actor: { ...actor },
      changes,
      reason: null,
      ...(origin ? { origin } : {}),
    }))
    .sort((a, b) => Date.parse(b.occurredAt) - Date.parse(a.occurredAt));
}

/** Só o cadastro: o registro criado na execução atual. */
export function buildCreatedHistory(subject, now = new Date()) {
  return buildEntries(subject, now, [[0, 0, HISTORY_ACTIONS.CREATED, HELENA]]);
}

export function buildPropertyHistory(property, now = new Date()) {
  const { CREATED, UPDATED, INACTIVATED, ACTIVATED, MANAGERS_CHANGED, LINKS_CHANGED } =
    HISTORY_ACTIONS;
  const sectors = sectorsOfType(property.type);
  const managers = property.managers?.length ? property.managers : [CAMILA];
  const isInactive = property.status === "inactive";

  return buildEntries(property.id, now, [
    ...(isInactive
      ? [
          [0, 20, INACTIVATED, HELENA],
          [0, 20, MANAGERS_CHANGED, HELENA, [managersChange(managers, [])], "propertyInactivated"],
        ]
      : []),
    [
      0,
      35,
      UPDATED,
      HELENA,
      [
        change("phone", "4130001000", property.phone),
        change("email", "contato@redeandrade.com.br", property.email),
      ],
    ],
    [
      1,
      10,
      LINKS_CHANGED,
      BRUNO,
      [listChange("sectors", sectors.slice(0, -1), sectors)],
      "propertyTypeSectorsChanged",
    ],
    [3, 0, MANAGERS_CHANGED, HELENA, [managersChange([BRUNO, ...managers.slice(1)], managers)]],
    [
      7,
      0,
      UPDATED,
      CAMILA,
      [
        change("photoFileId", null, property.photoFileId ?? "file-fachada"),
        change("photoDescription", null, property.photoDescription ?? "Fachada"),
      ],
    ],
    [
      12,
      0,
      UPDATED,
      UNNAMED,
      [
        change("zipCode", "80010000", property.zipCode),
        change("stateCode", "PR", property.stateCode),
        change("city", "Curitiba", property.city),
        change("addressLine", "Rua XV de Novembro, 10 — Centro", property.addressLine),
      ],
    ],
    [
      20,
      0,
      MANAGERS_CHANGED,
      CAMILA,
      [managersChange([{ id: "manager-antigo", name: null }], [BRUNO])],
      "userInactivated",
    ],
    [33, 0, UPDATED, BRUNO, [change("notes", "Reforma na entrada.", null)]],
    [45, 0, ACTIVATED, HELENA],
    [45, 0, MANAGERS_CHANGED, HELENA, [managersChange([], [{ id: "manager-antigo", name: null }])]],
    [60, 0, INACTIVATED, HELENA],
    [75, 0, UPDATED, CAMILA, [change("document", "11222333000181", property.document)]],
    [
      90,
      0,
      MANAGERS_CHANGED,
      HELENA,
      [managersChange([BRUNO, CAMILA], [CAMILA])],
      "userTransferred",
    ],
    [120, 0, UPDATED, CAMILA, [change("name", `${property.name} Antiga`, property.name)]],
    [400, 0, CREATED, HELENA],
  ]);
}

/** `jobTitles`: cargos que o setor lista hoje, `{ id, name }`. */
export function buildSectorHistory(sector, { jobTitles = [], propertyTypes = [] } = {}, now = new Date()) {
  const { CREATED, UPDATED, INACTIVATED, ACTIVATED, LINKS_CHANGED } = HISTORY_ACTIONS;
  const removedJobTitle = { id: "job-title-removido", name: "Auxiliar de Setor" };
  const isInactive = sector.status === "inactive";

  return buildEntries(sector.id, now, [
    ...(isInactive
      ? [
          [0, 50, INACTIVATED, HELENA],
          [
            0,
            50,
            LINKS_CHANGED,
            HELENA,
            [listChange("jobTitles", [removedJobTitle], [])],
            "sectorInactivated",
          ],
        ]
      : [
          [
            1,
            25,
            LINKS_CHANGED,
            CAMILA,
            [listChange("jobTitles", [removedJobTitle, ...jobTitles], jobTitles)],
          ],
        ]),
    [8, 0, UPDATED, HELENA, [change("type", "support", sector.type)]],
    ...(propertyTypes.length > 0
      ? [[15, 0, LINKS_CHANGED, BRUNO, [change("propertyTypes", [], propertyTypes)]]]
      : []),
    [40, 0, ACTIVATED, HELENA],
    [52, 0, INACTIVATED, UNNAMED],
    [80, 0, UPDATED, HELENA, [change("name", `Setor de ${sector.name}`, sector.name)]],
    [400, 0, CREATED, HELENA],
  ]);
}

/** `parent`: o cargo superior; `sectors`: os setores que listam o cargo. */
export function buildJobTitleHistory(jobTitle, { parent = null, sectors = [] } = {}, now = new Date()) {
  const { CREATED, UPDATED, INACTIVATED, ACTIVATED, LINKS_CHANGED } = HISTORY_ACTIONS;
  const previousParent = { id: "job-title-removido", name: "Coordenador Regional" };
  const isInactive = jobTitle.status === "inactive";

  return buildEntries(jobTitle.id, now, [
    ...(isInactive ? [[0, 45, INACTIVATED, HELENA]] : []),
    [
      1,
      15,
      LINKS_CHANGED,
      HELENA,
      [parentChange(previousParent, parent)],
      "parentJobTitleInactivated",
    ],
    [9, 0, UPDATED, CAMILA, [change("description", null, jobTitle.description ?? "Descrição")]],
    ...(sectors.length > 0
      ? [[18, 0, LINKS_CHANGED, BRUNO, [listChange("sectors", [], sectors)]]]
      : []),
    [41, 0, ACTIVATED, HELENA],
    [55, 0, INACTIVATED, UNNAMED],
    [70, 0, LINKS_CHANGED, HELENA, [parentChange(null, previousParent)]],
    [95, 0, UPDATED, HELENA, [change("name", `${jobTitle.name} I`, jobTitle.name)]],
    [400, 0, CREATED, HELENA],
  ]);
}

/** Trocas de responsáveis do setor na propriedade; `team`: `{ id, name }`. */
export function buildPropertySectorHistory(subject, { team = [], isInactive = false } = {}, now = new Date()) {
  const { MANAGERS_CHANGED } = HISTORY_ACTIONS;
  const [first, second = HELENA, third = CAMILA] = team;
  const former = { id: "user-antigo", name: "Roberto Lima" };
  const current = first ? [first] : [];

  return buildEntries(subject, now, [
    ...(isInactive && first
      ? [[0, 20, MANAGERS_CHANGED, HELENA, [managersChange(current, [])], "propertyInactivated"]]
      : []),
    [0, 40, MANAGERS_CHANGED, HELENA, [managersChange([second, ...current], current)]],
    [2, 30, MANAGERS_CHANGED, CAMILA, [managersChange([second], [second, ...current])]],
    [6, 0, MANAGERS_CHANGED, HELENA, [managersChange([former, second], [second])], "userTransferred"],
    [11, 0, MANAGERS_CHANGED, UNNAMED, [managersChange([former], [former, second])]],
    [25, 0, MANAGERS_CHANGED, BRUNO, [managersChange([third, former], [former])], "userInactivated"],
    [64, 0, MANAGERS_CHANGED, HELENA, [managersChange([], [third, former])]],
  ]);
}
