// A pessoa escolhida em "Atribuir tarefa" (SPEC-038, cenário 3.1). A rota leva só o
// id: o nome e a URL assinada da foto não vão no endereço. O resto fica aqui, em
// memória, até outra pessoa ser escolhida.

import { memberDetailOf } from "@/features/tasks/team/team-panel-model";

let target = null;

/**
 * Guarda a pessoa do painel no formato do responsável do formulário, com o cargo e a
 * propriedade em `detail` (TAR 38.15).
 */
export function setAssignTarget(member) {
  const { id, name, jobTitleName, photoUrl } = member;
  target = { id, name, jobTitleName, photoUrl, detail: memberDetailOf(member) };
}

/** A pessoa guardada, se for a da rota; `null` depois de recarregar a página. */
export function assignTargetOf(id) {
  return target?.id === id ? target : null;
}
