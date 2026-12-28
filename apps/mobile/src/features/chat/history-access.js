import { HISTORY_ACTION, VIEWER_LEFT_REASON } from "@/services/chat/chat-types";

// Quem vê qual parte do histórico no aplicativo (SPEC-026, história 2, T046,
// só a lógica): o que a conversa e o histórico trazem para a tela decidir os
// avisos dos CHAT 26.08 a 26.10 e 22.19. Quem vê o quê é decidido no Serviço
// de Chat (ADR-042, item 6; pesquisa, R3); aqui só se lê o que ele devolve
// (constituição, princípio VIII).
//
// Estas funções não devolvem texto: os textos, a faixa no lugar do campo de
// escrever e os avisos do sistema ficam em `history-presentation.js`.

/**
 * Se quem pergunta não participa mais da conversa (saiu, foi removido ou foi
 * transferido): o servidor manda `viewer.leftAt` só nesse caso (D3 do plano).
 * A conversa é só para leitura: sem marca de leitura e sem envio.
 */
export function isFormerParticipant(conversation) {
  return Boolean(conversation?.viewer?.leftAt);
}

/**
 * Como terminou o último período de quem não participa mais:
 * `{ reason, leftAt }`, com `reason` de `VIEWER_LEFT_REASON` (CHAT 26.08,
 * saiu; 26.09, removido; 26.10, transferido; `inactivated`, pela inativação,
 * decisão da Tech Lead de 2026-12-14) ou `null` quando o servidor não mandou
 * um motivo do contrato. `null` para quem participa.
 */
export function departureOf(conversation) {
  if (!isFormerParticipant(conversation)) return null;

  const { leftAt, leftReason } = conversation.viewer;
  const reasons = Object.values(VIEWER_LEFT_REASON);

  return { reason: reasons.includes(leftReason) ? leftReason : null, leftAt };
}

/**
 * Se o aviso do CHAT 26.07 ("você vê as mensagens a partir de quando entrou")
 * aparece no início do histórico (decisão da Tech Lead de 2026-12-14): só no
 * topo, quando não há mais mensagens antes (`hasMoreBefore` falso), e só se
 * `viewer.joinedAt` é posterior a `createdAt` da conversa. Sem uma das datas,
 * ou com data inválida, não aparece. O texto está em `history-presentation.js`
 * (`joinedAfterStartNoticeOf`).
 */
export function showsJoinedAfterStartNotice(conversation, { hasMoreBefore } = {}) {
  if (hasMoreBefore !== false) return false;

  const joinedAt = Date.parse(conversation?.viewer?.joinedAt);
  const createdAt = Date.parse(conversation?.createdAt);

  return joinedAt > createdAt;
}

/**
 * A propriedade de destino da transferência de quem pergunta (CHAT 26.10): o
 * `toProperty` do item `participantDeparted` mais recente com `subject` igual
 * a `viewerId`. O servidor só manda `toProperty` ao próprio transferido
 * (D6 do plano). `null` sem esse item ou sem o destino, e o aviso segue sem o
 * nome.
 */
export function transferDestinationOf(items, viewerId) {
  if (!viewerId) return null;

  const departures = (items ?? []).filter(
    (item) =>
      item?.action === HISTORY_ACTION.PARTICIPANT_DEPARTED &&
      item.toProperty &&
      String(item.subject?.id) === String(viewerId),
  );
  const latest = latestByOccurredAt(departures);

  return latest ? latest.toProperty : null;
}

/**
 * O aviso de propriedade inativada mais recente do canal (CHAT 22.19, D5 do
 * plano): o item `propertyInactivated` ou `null`.
 */
export function propertyInactivationOf(items) {
  return latestByOccurredAt(
    (items ?? []).filter((item) => item?.action === HISTORY_ACTION.PROPERTY_INACTIVATED),
  );
}

function latestByOccurredAt(items) {
  let latest = null;

  for (const item of items) {
    if (!latest || Date.parse(item.occurredAt) > Date.parse(latest.occurredAt)) latest = item;
  }

  return latest;
}
