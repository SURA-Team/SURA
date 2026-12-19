// Comandos do campo de mensagem (SPEC-030, história 5; T078). Por enquanto, só o
// /tarefa (decisão da PO de 2026-11-24): enviar "/tarefa texto" abre a criação de
// tarefa com o texto, e nada vai para a conversa (cenário 5.2). Um comando que não
// existe, como /tarefas, não é enviado e o texto fica no campo (cenário 5.5).
//
// É só o reconhecimento do texto, sem tela: o aviso de comando inexistente não tem
// frame e fica para a UX/UI desenhar (AGENTS.md, Spec-Driven Development, regra 8).

export const TASK_COMMAND = "/tarefa";

// Textos do CHAT 30.20.
export const COMMAND_TEXTS = Object.freeze({
  taskDescription: "Cria uma tarefa com o texto que você escrever",
});

export const COMMAND_TYPE = Object.freeze({ TASK: "task", UNKNOWN: "unknown" });

// A primeira palavra do texto começando por "/" e só com letras: "/tarefa",
// "/tarefas". Endereços e caminhos ("/home/pasta", "/ 2") seguem como texto.
const COMMAND_PATTERN = /^\/(\p{L}+)(?=\s|$)/u;

/**
 * O comando do texto a enviar, ou `null` para a mensagem comum.
 *
 * - `{ type: "task", text }`: o /tarefa, com o texto depois dele, sem espaços nas
 *   pontas ("" quando não há texto).
 * - `{ type: "unknown", name }`: outro comando, como "/tarefas".
 */
export function parseCommand(value) {
  const text = typeof value === "string" ? value.trimStart() : "";
  const match = COMMAND_PATTERN.exec(text);
  if (!match) return null;

  const name = `/${match[1]}`;
  if (name.toLowerCase() === TASK_COMMAND) {
    return { type: COMMAND_TYPE.TASK, text: text.slice(match[0].length).trim() };
  }

  return { type: COMMAND_TYPE.UNKNOWN, name };
}

/**
 * Se a sugestão do /tarefa aparece acima do campo (CHAT 30.20): com o texto
 * começando por "/" e a primeira palavra sendo o começo do comando, ou o comando
 * inteiro já seguido do texto.
 */
export function showsTaskCommandSuggestion(value) {
  if (typeof value !== "string" || !value.startsWith("/")) return false;
  const firstWord = value.split(/\s/u, 1)[0].toLowerCase();

  return TASK_COMMAND.startsWith(firstWord);
}

/** O texto do campo depois de escolher a sugestão: o comando inteiro e um espaço. */
export function completeTaskCommand(value) {
  const text = typeof value === "string" ? value : "";
  const firstWord = text.split(/\s/u, 1)[0];
  const rest = text.slice(firstWord.length).trimStart();

  return `${TASK_COMMAND} ${rest}`;
}
