// Modelo da central e do sino (SPEC-040, T072; NOTIF 40.01 a 40.03).
const {
  appendPage,
  bellAccessibilityLabel,
  dayGroupLabel,
  formatBellCount,
  formatNotificationTime,
  groupNotificationsByDay,
  groupNotificationsForCenter,
  markItemsAsRead,
  moduleLabel,
  notificationIcon,
  notificationMeta,
} = require("../notification-list-model");

const NOW = new Date(2026, 11, 17, 15, 0);
const at = (day, hour, minute = 0) => new Date(2026, 11, day, hour, minute).toISOString();

it("agrupa em HOJE, ONTEM e o dia, na ordem recebida", () => {
  const groups = groupNotificationsByDay(
    [
      { id: "a", occurredAt: at(17, 10, 31) },
      { id: "b", occurredAt: at(17, 9, 12) },
      { id: "c", occurredAt: at(16, 18) },
      { id: "d", occurredAt: at(12, 8) },
    ],
    NOW,
  );
  expect(groups.map((group) => [group.label, group.items.map((item) => item.id)])).toEqual([
    ["HOJE", ["a", "b"]],
    ["ONTEM", ["c"]],
    ["12 DE DEZEMBRO", ["d"]],
  ]);
  expect(dayGroupLabel(at(1, 8), NOW)).toBe("1 DE DEZEMBRO");
});

describe("central aberta pelo push agrupado (DEC-115 q2)", () => {
  const GROUP = "f".repeat(64);
  const items = [
    { id: "a", occurredAt: at(17, 10, 31) },
    { id: "g1", occurredAt: at(16, 19), groupId: GROUP },
    { id: "c", occurredAt: at(16, 18) },
    { id: "g2", occurredAt: at(16, 17), groupId: GROUP },
    { id: "x", occurredAt: at(12, 8), groupId: "e".repeat(64) },
  ];

  it("põe os avisos do grupo no topo, na ordem recebida, e o resto por dia", () => {
    const groups = groupNotificationsForCenter(items, { groupId: GROUP, now: NOW });
    expect(groups.map((group) => [group.label, group.items.map((item) => item.id)])).toEqual([
      ["ONTEM", ["g1", "g2"]],
      ["HOJE", ["a"]],
      ["ONTEM", ["c"]],
      ["12 DE DEZEMBRO", ["x"]],
    ]);
    expect(groups[0].isPushGroup).toBe(true);
    expect(new Set(groups.map((group) => group.key)).size).toBe(groups.length);
  });

  it("sem groupId, ou sem aviso dele carregado, agrupa só por dia", () => {
    const byDay = groupNotificationsByDay(items, NOW);
    expect(groupNotificationsForCenter(items, { now: NOW })).toEqual(byDay);
    expect(groupNotificationsForCenter(items, { groupId: "0".repeat(64), now: NOW })).toEqual(byDay);
    expect(groupNotificationsForCenter(undefined, { groupId: GROUP, now: NOW })).toEqual([]);
  });
});

it("formata a hora como no 40.03", () => {
  expect(formatNotificationTime(at(17, 10, 31), NOW)).toBe("10:31");
  expect(formatNotificationTime(at(16, 18), NOW)).toBe("Ontem, 18:00");
  expect(formatNotificationTime(at(12, 8, 5), NOW)).toBe("12/12, 08:05");
  expect(formatNotificationTime("data inválida", NOW)).toBe("");
});

it("monta a linha de apoio com hora, módulo e autor", () => {
  expect(
    notificationMeta(
      { occurredAt: at(17, 9, 12), module: "users", actor: { id: "u", name: "Ana Souza" } },
      NOW,
    ),
  ).toBe("09:12 · Usuários · Ana Souza");
  expect(notificationMeta({ occurredAt: at(16, 18), module: "tasks" }, NOW)).toBe(
    "Ontem, 18:00 · Tarefas",
  );
  expect(notificationMeta({ occurredAt: at(17, 10, 31), module: "novo" }, NOW)).toBe("10:31");
  expect(moduleLabel("chat")).toBe("Chat");
});

it("escolhe o ícone pelo tipo, depois pelo módulo, e o sino no desconhecido", () => {
  expect(notificationIcon({ type: "files.fileReleased", module: "files" })).toBe("check-circle");
  expect(notificationIcon({ type: "files.fileRejected", module: "files" })).toBe("x-circle");
  expect(notificationIcon({ type: "files.novo", module: "files" })).toBe("file-text");
  expect(notificationIcon({ type: "users.invitationCancelled" })).toBe("user-plus");
  expect(notificationIcon({ type: "profile.photoRejected" })).toBe("user");
  expect(notificationIcon({ type: "chat.mention", module: "chat" })).toBe("at");
  expect(notificationIcon({ type: "tasks.novo", module: "tasks" })).toBe("task");
  expect(notificationIcon({ type: "x.y", module: "x" })).toBe("bell");
});

it("mostra o contador do sino com 99+ e o total exato para o leitor de tela", () => {
  expect(formatBellCount(0)).toBe("");
  expect(formatBellCount(3)).toBe("3");
  expect(formatBellCount(99)).toBe("99");
  expect(formatBellCount(120)).toBe("99+");
  expect(bellAccessibilityLabel(120)).toBe("Notificações, 120 não lidas");
  expect(bellAccessibilityLabel(1)).toBe("Notificações, 1 não lida");
  expect(bellAccessibilityLabel(0)).toBe("Notificações, nenhuma não lida");
});

it("marca como lidos e acrescenta a página seguinte sem repetir", () => {
  const items = [
    { id: "a", isRead: false },
    { id: "b", isRead: false },
  ];
  expect(markItemsAsRead(items, ["b"])).toEqual([
    { id: "a", isRead: false },
    { id: "b", isRead: true },
  ]);
  expect(appendPage(items, [{ id: "b" }, { id: "c" }]).map((item) => item.id)).toEqual([
    "a",
    "b",
    "c",
  ]);
});
