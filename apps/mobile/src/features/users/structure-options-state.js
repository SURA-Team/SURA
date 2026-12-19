import { isNetworkFailure } from "@/services/http/network-failure";

// Estado das opções de propriedade, setor e cargo que vêm do servidor
// (SPEC-019): o convite (USR 19.05 a 19.07) e o filtro da lista (USR 19.01 a
// 19.04) mostram cada um destes estados.

export const OPTIONS_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  // 403: quem pergunta não tem a permissão da tela (H2.6 e H3.3).
  FORBIDDEN: "forbidden",
  // O servidor respondeu com erro, como o 503 com Estrutura fora do ar (FR-014).
  UNAVAILABLE: "unavailable",
  // Sem resposta: sem internet (USR 19.04 e 19.07).
  OFFLINE: "offline",
});

/**
 * Estado das opções a partir da carga (`useServiceLoad`). Só a falta de resposta
 * (`isNetworkFailure`) é "sem internet"; qualquer outra falha, fora o 403, é
 * "indisponível".
 */
export function getOptionsState({ data, error, isLoading }) {
  // "Tentar novamente" volta ao carregamento (USR 19.01 e 19.05): o erro
  // anterior só vale até a nova resposta chegar.
  if (isLoading) return OPTIONS_STATE.LOADING;
  if (error) {
    if (error.code === "FORBIDDEN" || error.status === 403) return OPTIONS_STATE.FORBIDDEN;
    if (isNetworkFailure(error)) return OPTIONS_STATE.OFFLINE;

    return OPTIONS_STATE.UNAVAILABLE;
  }
  if (!data) return OPTIONS_STATE.LOADING;

  return OPTIONS_STATE.READY;
}

/** Os campos de onde trabalha ficam bloqueados como "Indisponível". */
export function isOptionsBlocked(state) {
  return state === OPTIONS_STATE.UNAVAILABLE || state === OPTIONS_STATE.OFFLINE;
}

/**
 * Campos do vínculo sem nenhuma opção no alcance (DEC-070 q2, USR 19.22). Setor
 * e cargo só contam depois de escolhido o campo acima deles.
 *
 * @param {{ properties: unknown[], sectors: unknown[], jobTitles: unknown[] }} choices
 *   `getInvitationChoices`.
 * @param {{ propertyId?: string, sectorId?: string }} values
 * @returns {{ propertyId?: true, sectorId?: true, jobTitleId?: true }}
 */
export function getEmptyOptionFields(choices, values) {
  const empty = {};
  if (choices.properties.length === 0) empty.propertyId = true;
  if (values.propertyId && choices.sectors.length === 0) empty.sectorId = true;
  if (values.sectorId && choices.jobTitles.length === 0) empty.jobTitleId = true;

  return empty;
}

/** Textos dos frames da SPEC-019. */
export const OPTIONS_TEXTS = Object.freeze({
  loading: "Carregando as opções…",
  unavailableValue: "Indisponível",
  noOptions: "Nenhuma opção disponível",
  // USR 19.21 e 19.22.
  noLowerJobTitles: "Não há cargos abaixo do seu neste setor.",
  invitation: Object.freeze({
    // USR 19.06.
    unavailableTitle: "Opções indisponíveis",
    unavailableDescription:
      "Não foi possível carregar propriedades, setores e cargos agora. Os campos ficam bloqueados até as opções voltarem.",
    // USR 19.07, sem "O rascunho continua salvo." enquanto a SPEC-014 não for
    // entregue (DEC-114 q5).
    offline: "Sem internet. Os campos de onde trabalha voltam quando a internet voltar.",
  }),
  filter: Object.freeze({
    // USR 19.03. O painel da SPEC-015 tem o período de cadastro, então o texto
    // fica com "e data" (DEC-114 q11).
    unavailable:
      "Não foi possível carregar propriedades, setores e cargos. Os filtros de situação e data continuam funcionando.",
    // USR 19.04.
    offline: "Sem internet. As opções voltam quando a internet voltar.",
  }),
});
