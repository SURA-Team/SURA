import {
  relativeDayOf,
  shortDate,
  TASK_BADGES,
  timeLabelOf,
} from "@/features/tasks/my-tasks-model";
import { taskActionsOf } from "@/features/tasks/task-actions-model";
import { TASK_STATUS } from "@/services/tasks/tasks-service";

// Modelo do detalhe da tarefa (SPEC-036, histórias 3 a 5; frames TAR 36.11 a 36.16 e
// 36.24; pelo Painel da equipe, SPEC-038, TAR 38.13 e 38.14): os textos que a tela monta
// com o que o servidor manda.

// PENDENTE (UX/UI): a pessoa sem nome, com o Serviço de Usuários fora do ar, não
// está nos frames das tarefas; o texto é o dos responsáveis da propriedade.
export const PERSON_NAME_UNAVAILABLE = "Nome indisponível no momento";

/** Selo do detalhe: a devolvida e concluída mostra "Concluída" (DEC-052 q3). */
export function detailBadgeOf(task) {
  if (task.status === TASK_STATUS.DONE) return TASK_BADGES.DONE;
  if (task.returned) return TASK_BADGES.RETURNED;

  return task.status === TASK_STATUS.IN_PROGRESS ? TASK_BADGES.IN_PROGRESS : TASK_BADGES.TODO;
}

/**
 * Se quem vê a tarefa é o gestor do responsável, sem papel nela (SPEC-038, cenário 2.3).
 * O servidor só mostra a tarefa a quem criou, ao responsável e ao gestor dele.
 */
export const isManagerView = (task, userId) =>
  task.createdById !== userId && task.assigneeId !== userId;

/**
 * Os selos do detalhe. Pelo Painel da equipe, a atrasada mostra também "Atrasada" (TAR
 * 38.13 e 38.14); em Minhas tarefas, o atraso só aparece no prazo.
 */
export function detailBadgesOf(task, { isTeam = false } = {}) {
  const badge = detailBadgeOf(task);

  return isTeam && task.overdue && badge !== TASK_BADGES.DONE
    ? [badge, TASK_BADGES.OVERDUE]
    : [badge];
}

/**
 * De que aba a tarefa é, para quem está vendo, ou de quem da equipe, pelo painel (TAR
 * 38.13 e 38.14).
 *
 * @param {boolean} [options.isTeam] aberta pelo Painel da equipe, ou vista só como
 * gestor.
 */
export function boxLabelOf(task, userId, { isTeam = false } = {}) {
  if (task.reminder) return "Lembrete · só você vê";
  if (isTeam && task.createdById === userId) return "Equipe · criada por você";
  if (isTeam) return task.assignee ? `Equipe · ${task.assignee.name}` : "Equipe";

  return task.assigneeId === userId ? "Recebida" : "Enviada";
}

/**
 * Uma pessoa do detalhe: `{ name, detail, avatarName, photoUrl }`. O nome do
 * avatar é o de verdade, também quando a linha diz "Você".
 */
function personLine(person, { isSelf, detail }) {
  return {
    name: isSelf ? "Você" : (person?.name ?? PERSON_NAME_UNAVAILABLE),
    detail: detail ?? person?.jobTitleName,
    avatarName: person?.name,
    photoUrl: person?.photoUrl,
  };
}

/**
 * O responsável, com o cargo, ou `null` na devolvida. A propriedade, que os frames
 * mostram ao lado do cargo, não vem na resposta (D23).
 */
export function assigneeLineOf(task, userId) {
  if (!task.assigneeId) return null;

  return personLine(task.assignee, {
    isSelf: task.assigneeId === userId,
    detail: task.reminder ? "Lembrete pessoal" : undefined,
  });
}

/** Quem criou, ou `null` no lembrete, que não tem essa linha (TAR 36.14). */
export function creatorLineOf(task, userId) {
  if (task.reminder) return null;
  const isSelf = task.createdById === userId;

  return personLine(task.createdBy, { isSelf, detail: isSelf ? "Você criou" : undefined });
}

/**
 * Aviso da devolvida, com quem devolveu e o motivo (TAR 36.24), ou `null`. Continua
 * na concluída sem novo responsável (DEC-052 q3).
 */
export function returnNoteOf(task) {
  if (!task.returned || !task.returnInfo) return null;
  const { returnedBy, reason } = task.returnInfo;
  // PENDENTE (UX/UI): sem o nome, com o Serviço de Usuários fora do ar, não está
  // nos frames.
  const start = returnedBy ? `${returnedBy.name} devolveu` : "Devolvida";

  return `${start}: “${reason}”`;
}

/** "Concluída ontem às 17:20" ou "Concluída em 01/12 às 09:05". */
function eventLabelOf(verb, timestamp, now) {
  const date = new Date(timestamp);
  const day = relativeDayOf(date, now)?.toLowerCase() ?? `em ${shortDate(date, now)}`;

  return `${verb} ${day} às ${timeLabelOf(date)}`;
}

/**
 * "Criada em 01/12 às 14:30 · Devolvida ontem às 17:40 · Concluída hoje às 09:00", ou
 * "Criada hoje às 07:30" (TAR 38.14).
 */
export function datesLabelOf(task, now = new Date()) {
  const created = new Date(task.createdAt);
  const isToday = relativeDayOf(created, now) === relativeDayOf(now, now);
  const createdDay = isToday ? "hoje" : `em ${shortDate(created, now)}`;
  const labels = [`Criada ${createdDay} às ${timeLabelOf(created)}`];
  if (task.returned && task.returnInfo) {
    labels.push(eventLabelOf("Devolvida", task.returnInfo.returnedAt, now));
  }
  if (task.completedAt) labels.push(eventLabelOf("Concluída", task.completedAt, now));

  return labels.join(" · ");
}

/**
 * Ações do detalhe: as de `taskActionsOf`, com "Atribuir a outra pessoa"
 * (`canAssign`) no lugar de Editar na devolvida (TAR 36.24).
 */
export function detailActionsOf(task, userId) {
  const actions = taskActionsOf(task, userId);
  const canAssign = actions.canEdit && task.returned;

  return { ...actions, canAssign, canEdit: actions.canEdit && !canAssign };
}

const ACTION_LABELS = Object.freeze([
  ["canComplete", "concluir"],
  ["canReopen", "reabrir"],
  ["canChangeProgress", "mudar o status"],
  ["canEdit", "editar"],
  ["canAssign", "atribuir"],
  ["canReturn", "devolver"],
  ["canDelete", "excluir"],
]);

/**
 * Faixa de sem conexão (TAR 36.16), só com as ações que a tela mostra a quem vê.
 *
 * @param {object | null} actions de `detailActionsOf`; `null` sem permissão de alterar.
 */
export function offlineMessageOf(actions) {
  const labels = ACTION_LABELS.filter(([name]) => actions?.[name]).map(([, label]) => label);
  if (labels.length === 0) return "Sem internet. Você vê o que já carregou.";

  const last = labels.pop();
  const list = labels.length > 0 ? `${labels.join(", ")} e ${last}` : last;
  const verb = labels.length > 0 ? "voltam" : "volta";

  return `Sem internet. ${list.charAt(0).toUpperCase()}${list.slice(1)} ${verb} quando a internet voltar.`;
}
