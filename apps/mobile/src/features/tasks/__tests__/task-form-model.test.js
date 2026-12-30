// Modelo do formulário "Nova tarefa" (SPEC-035, T042; D8 e D15).
import * as Crypto from "expo-crypto";
import {
  buildTaskChanges,
  buildTaskInput,
  chatSourceOf,
  createEditTaskForm,
  createInitialTaskForm,
  fieldErrorOf,
  isPastDue,
  isUnassigned,
  maskDate,
  maskTime,
  newDueNoticeNameOf,
  singleLineTitle,
  TASK_FAILURE,
  TASK_FORM_ERRORS,
  TASK_TITLE_MAX_LENGTH,
  taskFailureOf,
  taskTextsFromMessage,
  toContractDate,
  toContractTime,
  validateTaskForm,
} from "../task-form-model";
import { ApiRequestError } from "@/services/http/errors";

// O babel-jest leva o `jest.mock` para antes dos imports.
jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => "3f6c2a1e-9d4b-4c7a-8e21-5b0f7d9a1c33"),
}));

function formWith(changes) {
  return { ...createInitialTaskForm(() => "chave-1"), ...changes };
}

describe("estado inicial e chave do pedido", () => {
  it("começa vazio e gera a chave uma vez", () => {
    const newKey = jest.fn(() => "chave-1");

    expect(createInitialTaskForm(newKey)).toEqual({
      title: "",
      description: "",
      assignee: null,
      dueDate: "",
      dueTime: "",
      source: null,
      idempotencyKey: "chave-1",
    });
    expect(newKey).toHaveBeenCalledTimes(1);
  });

  it("gera a chave com o UUID v4 do expo-crypto por padrão", () => {
    expect(createInitialTaskForm().idempotencyKey).toBe("3f6c2a1e-9d4b-4c7a-8e21-5b0f7d9a1c33");
    expect(Crypto.randomUUID).toHaveBeenCalled();
  });
});

describe("título de uma linha", () => {
  it("troca a quebra de linha por espaço", () => {
    expect(singleLineTitle("Conferir\no estoque\r\nhoje")).toBe("Conferir o estoque hoje");
  });

  it.each(["", "   "])("vazio ou só com espaços é recusado (%j)", (title) => {
    expect(validateTaskForm(formWith({ title }))).toEqual({
      title: TASK_FORM_ERRORS.TITLE_REQUIRED,
    });
  });

  it("acima de 200 caracteres é recusado", () => {
    expect(validateTaskForm(formWith({ title: "x".repeat(201) })).title).toBe(
      TASK_FORM_ERRORS.TITLE_INVALID,
    );
  });
});

describe("prazo com máscara (D15)", () => {
  it("aplica as máscaras enquanto digita", () => {
    expect(maskDate("0")).toBe("0");
    expect(maskDate("0412")).toBe("04/12");
    expect(maskDate("04/12/2026x9")).toBe("04/12/2026");
    expect(maskTime("1")).toBe("1");
    expect(maskTime("1430")).toBe("14:30");
    expect(maskTime("14:305")).toBe("14:30");
  });

  it("converte para o formato do contrato", () => {
    expect(toContractDate("04/12/2026")).toBe("2026-12-04");
    expect(toContractDate("29/02/2028")).toBe("2028-02-29");
    expect(toContractTime("00:00")).toBe("00:00");
    expect(toContractTime("23:59")).toBe("23:59");
  });

  it.each(["31/02/2026", "29/02/2026", "00/12/2026", "04/13/2026", "04/12"])(
    "recusa a data inexistente ou incompleta %s",
    (dueDate) => {
      expect(toContractDate(dueDate)).toBeNull();
      expect(validateTaskForm(formWith({ title: "Abrir", dueDate })).dueDate).toBe(
        TASK_FORM_ERRORS.DATE_INVALID,
      );
    },
  );

  it.each(["24:00", "12:60", "9:00"])("recusa a hora inexistente %s", (dueTime) => {
    expect(
      validateTaskForm(formWith({ title: "Abrir", dueDate: "04/12/2026", dueTime })).dueTime,
    ).toBe(TASK_FORM_ERRORS.TIME_INVALID);
  });

  it("recusa a hora sem data", () => {
    expect(validateTaskForm(formWith({ title: "Abrir", dueTime: "14:00" }))).toEqual({
      dueTime: TASK_FORM_ERRORS.TIME_WITHOUT_DATE,
    });
  });
});

describe("corpo do pedido", () => {
  it("só com título, sem campos vazios", () => {
    expect(buildTaskInput(formWith({ title: "  Repor toalhas ", description: "   " }))).toEqual({
      title: "Repor toalhas",
    });
  });

  it("com colega leva o assigneeId; sem colega, não", () => {
    expect(buildTaskInput(formWith({ title: "Repor", assignee: { id: "user-3", name: "Fernanda" } })))
      .toEqual({ title: "Repor", assigneeId: "user-3" });
    expect(buildTaskInput(formWith({ title: "Repor", assignee: null }))).toEqual({ title: "Repor" });
  });

  it("com descrição, data e hora", () => {
    expect(
      buildTaskInput(
        formWith({
          title: "Revisar a escala",
          description: "Folgas de dezembro",
          dueDate: "05/12/2026",
          dueTime: "13:00",
        }),
      ),
    ).toEqual({
      title: "Revisar a escala",
      description: "Folgas de dezembro",
      dueDate: "2026-12-05",
      dueTime: "13:00",
    });
  });
});

describe("prazo no passado (frame 35.04)", () => {
  const now = new Date(2026, 11, 8, 15, 30);

  it.each([
    ["07/12/2026", "", true],
    ["08/12/2026", "15:29", true],
    ["08/12/2026", "15:30", false],
    ["08/12/2026", "", false],
    ["09/12/2026", "", false],
    ["", "", false],
  ])("data %s e hora %s: %s", (dueDate, dueTime, expected) => {
    expect(isPastDue(formWith({ dueDate, dueTime }), now)).toBe(expected);
  });
});

describe("falhas do servidor", () => {
  const apiError = (status, code, details) => new ApiRequestError("x", { status, code, details });

  it("classifica a falha", () => {
    expect(taskFailureOf(apiError(0, "NETWORK_ERROR"))).toBe(TASK_FAILURE.OFFLINE);
    expect(taskFailureOf(apiError(0, "REQUEST_TIMEOUT"))).toBe(TASK_FAILURE.SERVER);
    expect(taskFailureOf(apiError(403, "FORBIDDEN"))).toBe(TASK_FAILURE.FORBIDDEN);
    expect(taskFailureOf(apiError(400, "VALIDATION_ERROR"))).toBe(TASK_FAILURE.VALIDATION);
    expect(taskFailureOf(apiError(401, "SESSION_ENDED"))).toBe(TASK_FAILURE.SESSION_ENDED);
    expect(taskFailureOf(apiError(503, "SERVICE_UNAVAILABLE"))).toBe(TASK_FAILURE.SERVER);
    expect(taskFailureOf(new Error("x"))).toBe(TASK_FAILURE.SERVER);
  });

  it("leva o 400 do servidor ao campo", () => {
    expect(fieldErrorOf(apiError(400, "VALIDATION_ERROR", { field: "title", reason: "required" })))
      .toEqual({ field: "title", error: TASK_FORM_ERRORS.TITLE_REQUIRED });
    expect(
      fieldErrorOf(
        apiError(400, "VALIDATION_ERROR", { field: "dueTime", reason: "due_time_without_date" }),
      ),
    ).toEqual({ field: "dueTime", error: TASK_FORM_ERRORS.TIME_WITHOUT_DATE });
    expect(
      fieldErrorOf(
        apiError(400, "VALIDATION_ERROR", { field: "assigneeId", reason: "assignee_not_eligible" }),
      ),
    ).toEqual({ field: "assigneeId", error: TASK_FORM_ERRORS.ASSIGNEE_NOT_ELIGIBLE });
    expect(fieldErrorOf(apiError(400, "VALIDATION_ERROR", { field: "Idempotency-Key" }))).toBeNull();
  });
});

// T083: texto da mensagem do Chat no formulário (história 3; cenário 3.3).
describe("texto da mensagem do Chat", () => {
  const SOURCE = { type: "chatMessage", conversationId: "conv-1", messageId: "msg-1" };

  it("(cenário 3.3) texto longo vai cortado ao título, sem quebra de linha, e inteiro à descrição", () => {
    const text = `Pessoal, o hóspede do 304\npediu late checkout. ${"Detalhes da conversa. ".repeat(20)}`;

    const { title, description } = taskTextsFromMessage(text);

    expect(text.length).toBeGreaterThan(TASK_TITLE_MAX_LENGTH);
    expect(title.length).toBeLessThanOrEqual(TASK_TITLE_MAX_LENGTH);
    expect(title).not.toMatch(/[\r\n]/);
    expect(title.startsWith("Pessoal, o hóspede do 304 pediu late checkout.")).toBe(true);
    expect(title).toBe(title.trim());
    expect(description).toBe(text);
  });

  it("texto curto vai inteiro aos dois", () => {
    expect(taskTextsFromMessage("Trocar a lâmpada do 204")).toEqual({
      title: "Trocar a lâmpada do 204",
      description: "Trocar a lâmpada do 204",
    });
  });

  it("o título cortado cabe na validação do formulário", () => {
    const form = createInitialTaskForm(() => "chave-1", { text: "a".repeat(500), source: SOURCE });

    expect(form.title).toHaveLength(TASK_TITLE_MAX_LENGTH);
    expect(form.description).toHaveLength(500);
    expect(validateTaskForm(form)).toEqual({});
  });

  it("abre com a origem, que vai no corpo do pedido", () => {
    const form = createInitialTaskForm(() => "chave-1", { text: "Repor toalhas", source: SOURCE });

    expect(buildTaskInput(form)).toEqual({
      title: "Repor toalhas",
      description: "Repor toalhas",
      source: SOURCE,
    });
  });

  it("sem origem, o corpo não leva `source`", () => {
    expect(buildTaskInput(formWith({ title: "Repor toalhas" }))).toEqual({ title: "Repor toalhas" });
  });

  it("monta a origem só com os dois identificadores válidos", () => {
    expect(chatSourceOf({ conversationId: "conv-1", messageId: "msg-1" })).toEqual(SOURCE);
    expect(chatSourceOf({ conversationId: ["conv-1", "outra"], messageId: "msg-1" })).toEqual(SOURCE);
    expect(chatSourceOf({ conversationId: "conv-1" })).toBeNull();
    expect(chatSourceOf({ messageId: "msg-1" })).toBeNull();
    expect(chatSourceOf({ conversationId: "", messageId: "msg-1" })).toBeNull();
    expect(chatSourceOf({ conversationId: "c".repeat(65), messageId: "msg-1" })).toBeNull();
    expect(chatSourceOf()).toBeNull();
  });
});

// SPEC-036, T050: a edição parte da tarefa e manda só o que mudou (D6).
describe("edição", () => {
  const TASK = Object.freeze({
    id: "task-1",
    title: "Levar berço",
    description: "Quarto 304",
    createdById: "user-2",
    assigneeId: "user-3",
    assignee: { id: "user-3", name: "Fernanda" },
    reminder: false,
    returned: false,
    dueDate: "2026-12-04",
    dueTime: "14:00",
    version: 3,
  });
  const { description, dueDate, dueTime, ...BARE } = TASK;
  const REMINDER = { ...BARE, assigneeId: "user-2", assignee: { id: "user-2" }, reminder: true };
  const RETURNED = { ...BARE, assigneeId: undefined, assignee: undefined, returned: true };
  const changesOf = (task, changes = {}) =>
    buildTaskChanges(task, { ...createEditTaskForm(task), ...changes });

  it("começa com os dados da tarefa", () => {
    expect(createEditTaskForm(TASK)).toEqual({
      title: "Levar berço",
      description: "Quarto 304",
      assignee: { id: "user-3", name: "Fernanda" },
      dueDate: "04/12/2026",
      dueTime: "14:00",
      source: null,
    });
    expect(createEditTaskForm(BARE)).toMatchObject({ description: "", dueDate: "", dueTime: "" });
  });

  it("o lembrete começa em Eu; a devolvida, sem responsável; e a pessoa sem nome, com o id", () => {
    expect(createEditTaskForm(REMINDER).assignee).toBeNull();
    expect(isUnassigned(createEditTaskForm(REMINDER).assignee)).toBe(false);
    expect(isUnassigned(createEditTaskForm(RETURNED).assignee)).toBe(true);
    expect(createEditTaskForm({ ...TASK, assignee: undefined }).assignee).toEqual({ id: "user-3" });
  });

  it.each([
    ["a tarefa", TASK],
    ["a tarefa sem os opcionais", BARE],
    ["o lembrete", REMINDER],
    ["a devolvida", RETURNED],
  ])("sem mudança, o corpo é vazio: %s", (_, task) => {
    expect(changesOf(task)).toEqual({});
  });

  it("leva só os campos alterados", () => {
    expect(changesOf(TASK, { title: " Levar dois berços " })).toEqual({ title: "Levar dois berços" });
    expect(changesOf(TASK, { dueTime: "15:30" })).toEqual({ dueTime: "15:30" });
    expect(changesOf(TASK, { dueDate: "05/12/2026" })).toEqual({ dueDate: "2026-12-05" });
    expect(changesOf(BARE, { description: "Novo", dueDate: "05/12/2026", dueTime: "08:00" })).toEqual(
      { description: "Novo", dueDate: "2026-12-05", dueTime: "08:00" },
    );
  });

  it("limpa com null, e limpar a data não manda a hora", () => {
    expect(changesOf(TASK, { description: "  " })).toEqual({ description: null });
    expect(changesOf(TASK, { dueTime: "" })).toEqual({ dueTime: null });
    expect(changesOf(TASK, { dueDate: "", dueTime: "" })).toEqual({ dueDate: null });
  });

  it("troca o responsável, e Eu (lembrete) manda o id de quem criou", () => {
    expect(changesOf(TASK, { assignee: { id: "user-6", name: "Caio" } })).toEqual({
      assigneeId: "user-6",
    });
    expect(changesOf(TASK, { assignee: null })).toEqual({ assigneeId: "user-2" });
    expect(changesOf(REMINDER, { assignee: { id: "user-3", name: "Fernanda" } })).toEqual({
      assigneeId: "user-3",
    });
  });

  describe("quem vai ser avisado do novo prazo (TAR 36.17)", () => {
    const noticeOf = (task, changes = {}) =>
      newDueNoticeNameOf(task, { ...createEditTaskForm(task), ...changes });

    it.each([
      ["outra data", TASK, { dueDate: "05/12/2026" }],
      ["outra hora", TASK, { dueTime: "15:30" }],
      ["sem a hora", TASK, { dueTime: "" }],
      ["o primeiro prazo", BARE, { dueDate: "05/12/2026" }],
    ])("%s avisa o colega", (_, task, changes) => {
      expect(noticeOf(task, changes)).toBe("Fernanda");
    });

    it.each([
      ["sem mudança no prazo", TASK, { title: "Outro título" }],
      ["prazo apagado", TASK, { dueDate: "", dueTime: "" }],
      ["data incompleta", TASK, { dueDate: "05/12" }],
      ["hora incompleta", TASK, { dueTime: "15" }],
      ["lembrete", REMINDER, { dueDate: "05/12/2026" }],
      ["devolvida sem novo responsável", RETURNED, { dueDate: "05/12/2026" }],
      ["colega sem nome", { ...TASK, assignee: undefined }, { dueDate: "05/12/2026" }],
      ["tarefa que vira lembrete", TASK, { assignee: null, dueDate: "05/12/2026" }],
      // Quem ganha a tarefa na mesma edição recebe só o aviso da atribuição.
      [
        "novo responsável",
        TASK,
        { assignee: { id: "user-6", name: "Caio" }, dueDate: "05/12/2026" },
      ],
    ])("%s não avisa ninguém do prazo", (_, task, changes) => {
      expect(noticeOf(task, changes)).toBeNull();
    });
  });

  it("a devolvida só manda responsável quando alguém é escolhido", () => {
    expect(changesOf(RETURNED, { title: "Outro título" })).toEqual({ title: "Outro título" });
    expect(changesOf(RETURNED, { assignee: null })).toEqual({ assigneeId: "user-2" });
  });
});
