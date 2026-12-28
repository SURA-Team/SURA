// Modelo do detalhe da tarefa (SPEC-036, T049; frames TAR 36.11 a 36.16).
import {
  assigneeLineOf,
  boxLabelOf,
  creatorLineOf,
  datesLabelOf,
  detailActionsOf,
  detailBadgeOf,
  detailBadgesOf,
  isManagerView,
  offlineMessageOf,
  PERSON_NAME_UNAVAILABLE,
  returnNoteOf,
} from "../task-detail-model";
import { taskBadgeLabelOf } from "@/features/tasks/components/TaskStatusBadge";
import { TASK_BADGES } from "@/features/tasks/my-tasks-model";

const ANA = { id: "ana", name: "Ana Souza", jobTitleName: "Governanta" };
const BRUNO = { id: "bruno", name: "Bruno Lima", photoUrl: "https://exemplo/foto" };
const TASK = {
  status: "todo",
  reminder: false,
  returned: false,
  createdById: "ana",
  createdBy: ANA,
  assigneeId: "bruno",
  assignee: BRUNO,
};
const REMINDER = { ...TASK, reminder: true, assigneeId: "ana", assignee: ANA };
const RETURNED = { ...TASK, returned: true, assigneeId: undefined, assignee: undefined };

describe("selo e aba", () => {
  it.each([
    [{ status: "todo" }, "A fazer"],
    [{ status: "inProgress" }, "Em andamento"],
    [{ status: "done" }, "Concluída"],
    [{ status: "todo", returned: true }, "Devolvida"],
    [{ status: "done", returned: true }, "Concluída"],
  ])("%j mostra %s", (changes, label) => {
    expect(taskBadgeLabelOf(detailBadgeOf({ ...TASK, ...changes }))).toBe(label);
  });

  it("diz a aba de quem está vendo", () => {
    expect(boxLabelOf(TASK, "bruno")).toBe("Recebida");
    expect(boxLabelOf(TASK, "ana")).toBe("Enviada");
    expect(boxLabelOf(RETURNED, "ana")).toBe("Enviada");
    expect(boxLabelOf(REMINDER, "ana")).toBe("Lembrete · só você vê");
  });

  it.each([
    ["a tarefa", TASK, TASK_BADGES.TODO],
    ["em andamento", { ...TASK, status: "inProgress" }, TASK_BADGES.IN_PROGRESS],
    ["o lembrete", REMINDER, TASK_BADGES.TODO],
    ["a devolvida", RETURNED, TASK_BADGES.RETURNED],
  ])("%s com o prazo vencido mostra também Atrasada (TAR 36.21)", (_, task, badge) => {
    expect(detailBadgesOf({ ...task, overdue: true })).toEqual([badge, TASK_BADGES.OVERDUE]);
    expect(detailBadgesOf({ ...task, overdue: false })).toEqual([badge]);
  });

  it("a concluída não mostra Atrasada", () => {
    expect(detailBadgesOf({ ...TASK, status: "done", overdue: true })).toEqual([TASK_BADGES.DONE]);
  });
});

describe("pessoas", () => {
  it("mostra o nome e o cargo, e Você para quem está vendo", () => {
    expect(assigneeLineOf(TASK, "ana")).toEqual({
      name: "Bruno Lima",
      detail: undefined,
      avatarName: "Bruno Lima",
      photoUrl: "https://exemplo/foto",
    });
    expect(assigneeLineOf(TASK, "bruno")).toMatchObject({ name: "Você", avatarName: "Bruno Lima" });
    expect(creatorLineOf(TASK, "bruno")).toMatchObject({ name: "Ana Souza", detail: "Governanta" });
    expect(creatorLineOf(TASK, "ana")).toMatchObject({ name: "Você", detail: "Você criou" });
  });

  it("no lembrete, só o responsável; na devolvida, ninguém", () => {
    expect(assigneeLineOf(REMINDER, "ana")).toMatchObject({
      name: "Você",
      detail: "Lembrete pessoal",
    });
    expect(creatorLineOf(REMINDER, "ana")).toBeNull();
    expect(assigneeLineOf(RETURNED, "ana")).toBeNull();
  });

  it("sem o nome, avisa que está indisponível", () => {
    expect(assigneeLineOf({ ...TASK, assignee: undefined }, "ana").name).toBe(
      PERSON_NAME_UNAVAILABLE,
    );
  });
});

describe("pelo Painel da equipe (SPEC-038, TAR 38.13 e 38.14)", () => {
  it("diz de quem é, ou que foi criada por quem vê", () => {
    expect(boxLabelOf(TASK, "gestor", { isTeam: true })).toBe("Equipe · Bruno Lima");
    expect(boxLabelOf({ ...TASK, assignee: undefined }, "gestor", { isTeam: true })).toBe("Equipe");
    expect(boxLabelOf(TASK, "ana", { isTeam: true })).toBe("Equipe · criada por você");
    expect(boxLabelOf(TASK, "ana")).toBe("Enviada");
  });

  it("só o gestor não tem papel na tarefa", () => {
    expect(isManagerView(TASK, "gestor")).toBe(true);
    expect(isManagerView(TASK, "ana")).toBe(false);
    expect(isManagerView(TASK, "bruno")).toBe(false);
  });
});

describe("datas", () => {
  // Datas no fuso do aparelho, para o teste não depender dele.
  const now = new Date(2026, 11, 4, 15, 0);
  const createdAt = new Date(2026, 11, 2, 8, 15).toISOString();

  it.each([
    [undefined, "Criada em 02/12 às 08:15"],
    [new Date(2026, 11, 3, 17, 20), "Criada em 02/12 às 08:15 · Concluída ontem às 17:20"],
    [new Date(2026, 11, 2, 9, 0), "Criada em 02/12 às 08:15 · Concluída em 02/12 às 09:00"],
  ])("com a conclusão em %s", (completedAt, label) => {
    expect(datesLabelOf({ createdAt, completedAt: completedAt?.toISOString() }, now)).toBe(label);
  });

  it("a criada hoje diz hoje (TAR 38.14)", () => {
    const today = new Date(2026, 11, 4, 7, 30).toISOString();

    expect(datesLabelOf({ createdAt: today }, now)).toBe("Criada hoje às 07:30");
  });
});

describe("devolvida (TAR 36.24)", () => {
  const now = new Date(2026, 11, 4, 15, 0);
  const returnInfo = {
    returnedById: "bruno",
    returnedBy: BRUNO,
    returnedAt: new Date(2026, 11, 3, 17, 40).toISOString(),
    reason: "Estou de folga.",
  };
  const task = {
    ...RETURNED,
    createdAt: new Date(2026, 11, 1, 14, 30).toISOString(),
    returnInfo,
  };

  it("diz quem devolveu e o motivo, também na concluída", () => {
    expect(returnNoteOf(task)).toBe("Bruno Lima devolveu: “Estou de folga.”");
    expect(returnNoteOf({ ...task, status: "done" })).toBe(returnNoteOf(task));
    expect(returnNoteOf({ ...task, returnInfo: { ...returnInfo, returnedBy: undefined } })).toBe(
      "Devolvida: “Estou de folga.”",
    );
    expect(returnNoteOf(TASK)).toBeNull();
  });

  it("mostra quando foi devolvida e, depois, concluída", () => {
    expect(datesLabelOf(task, now)).toBe("Criada em 01/12 às 14:30 · Devolvida ontem às 17:40");
    const completedAt = new Date(2026, 11, 4, 9, 0).toISOString();
    expect(datesLabelOf({ ...task, status: "done", completedAt }, now)).toBe(
      "Criada em 01/12 às 14:30 · Devolvida ontem às 17:40 · Concluída hoje às 09:00",
    );
  });

  it("troca Editar por Atribuir, só enquanto está aberta", () => {
    expect(detailActionsOf(RETURNED, "ana")).toMatchObject({ canAssign: true, canEdit: false });
    expect(detailActionsOf(TASK, "ana")).toMatchObject({ canAssign: false, canEdit: true });
    expect(detailActionsOf({ ...RETURNED, status: "done" }, "ana")).toMatchObject({
      canAssign: false,
      canEdit: false,
      canReopen: true,
    });
  });
});

describe("faixa de sem conexão (TAR 36.16)", () => {
  it.each([
    [null, "Sem internet. Você vê o que já carregou."],
    [{ canReopen: true }, "Sem internet. Reabrir volta quando a internet voltar."],
    [
      { canComplete: true, canEdit: true },
      "Sem internet. Concluir e editar voltam quando a internet voltar.",
    ],
    [
      { canComplete: true, canChangeProgress: true, canEdit: true },
      "Sem internet. Concluir, mudar o status e editar voltam quando a internet voltar.",
    ],
    [
      { canComplete: true, canChangeProgress: true, canReturn: true },
      "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.",
    ],
    [
      { canReopen: true, canDelete: true },
      "Sem internet. Reabrir e excluir voltam quando a internet voltar.",
    ],
  ])("%j", (actions, message) => {
    expect(offlineMessageOf(actions)).toBe(message);
  });
});
