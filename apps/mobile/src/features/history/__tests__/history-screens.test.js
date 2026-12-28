// Telas do histórico da propriedade, do setor e do cargo (SPEC-012, T037;
// cenários 2.1 a 2.4 e FR-010; HIST 12.08 a 12.21): preenchido, filtrado, sem
// resultados, período inválido sem consulta, carregando, vazio, erro,
// indisponível, sem conexão, sem permissão e erro ao carregar mais.
// O serviço é substituído na fachada: nenhuma chamada de rede acontece.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test/";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/files/deliver-file", () => ({ deliverFile: jest.fn() }));

const React = require("react");
const { TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const { pickDate } = require("@/components/ui/test-support/pick-date");
const { ApiRequestError } = require("@/services/http/errors");
const historyService = require("@/services/history/history-service");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const sectorsService = require("@/services/sectors/sectors-service");
const usersService = require("@/services/users/users-service");
const PropertyHistory = require("../../../app/properties/[id]/history").default;
const SectorHistory = require("../../../app/sectors/[id]/history").default;
const JobTitleHistory = require("../../../app/job-titles/[id]/history").default;

const { HISTORY_READ } = permissionsService.PERMISSIONS;

let renderer;

function entry(id, overrides = {}) {
  return {
    id: `item-${id}`,
    occurredAt: new Date(2026, 9, 28 - (id % 28), 10, 0).toISOString(),
    action: "updated",
    actor: { id: "user-1", name: `Pessoa ${id}` },
    changes: [{ field: "phone", previousValue: "4133330100", newValue: "4133330190" }],
    reason: null,
    ...overrides,
  };
}

function page(items, { number = 1, totalItems = items.length } = {}) {
  return {
    items,
    pagination: {
      page: number,
      pageSize: 10,
      totalItems,
      totalPages: Math.max(1, Math.ceil(totalItems / 10)),
    },
  };
}

function entries(from, to) {
  return Array.from({ length: to - from + 1 }, (_, index) => entry(from + index));
}

function failure(status, code) {
  return new ApiRequestError("falha", { status, code });
}

/** Promessa resolvida pelo teste, para controlar a ordem das respostas. */
function deferred() {
  const result = {};
  result.promise = new Promise((resolve, reject) => {
    Object.assign(result, { resolve, reject });
  });
  return result;
}

function grant(...grants) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(grants.map((item) => (typeof item === "string" ? { code: item } : item)));
}

async function render(
  Screen = PropertyHistory,
  params = { id: "property-1", name: "Sede Curitiba" },
) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];
}

function pressable(label) {
  return renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  )[0];
}

async function press(node) {
  await act(async () => {
    node.props.onPress({});
  });
  await act(async () => {});
}

async function type(label, value) {
  const field = renderer.root.findAll(
    (node) => node.type === TextInput && node.props.accessibilityLabel === label,
  )[0];
  await act(async () => {
    field.props.onChangeText(value);
  });
}

/** Link sem rótulo próprio, como "Tentar novamente" da caixa de erro. */
async function pressText(text) {
  let node = renderer.root.findAll((item) => item.props.children === text)[0];
  while (node && typeof node.props.onPress !== "function") node = node.parent;
  await press(node);
}

beforeEach(() => {
  globalThis.fetch = jest.fn(() => {
    throw new Error("O teste não deve chamar a rede.");
  });
  router.replace.mockClear();
  grant(HISTORY_READ);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  delete globalThis.fetch;
});

describe.each([
  [
    "propriedade",
    PropertyHistory,
    "listPropertyHistory",
    { id: "property-1", name: "Sede Curitiba" },
    "Alterações de Sede Curitiba, da mais recente para a mais antiga.",
  ],
  [
    "setor",
    SectorHistory,
    "listSectorHistory",
    { id: "sector-1", name: "Recepção" },
    "Alterações de Recepção, da mais recente para a mais antiga.",
  ],
  [
    "cargo",
    JobTitleHistory,
    "listJobTitleHistory",
    { id: "job-title-1", name: "Gerente Financeiro" },
    "Alterações de Gerente Financeiro, da mais recente para a mais antiga.",
  ],
])("histórico: %s", (_name, Screen, operation, params, subtitle) => {
  it("mostra os itens e consulta a primeira página em todo o período (cenário 2.1)", async () => {
    const list = jest
      .spyOn(historyService, operation)
      .mockResolvedValue(page([entry(1), entry(2, { action: "created", changes: [] })]));

    await render(Screen, params);

    expect(list).toHaveBeenCalledTimes(1);
    expect(list).toHaveBeenCalledWith(
      params.id,
      { page: 1, pageSize: 10, occurredFrom: undefined, occurredTo: undefined, actions: [] },
      { roles: ["admin"] },
    );
    const shown = texts();
    expect(shown).toContain("Histórico");
    expect(shown).toContain(subtitle);
    expect(shown).toContain("Todo o período");
    expect(shown).toContain("Pessoa 1 editou o contato");
    expect(shown).toContain("Pessoa 1 · 10:00");
    expect(shown).toContain("27/10/2026");
    expect(shown).toContain("Mostrando 2 de 2 eventos");
    expect(shown).toContain("Os registros do histórico não podem ser alterados nem apagados.");
    // Só o setor na propriedade exporta.
    expect(button("Exportar CSV")).toBeUndefined();
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });

  it("sem a permissão, avisa e não consulta nada (cenário 2.4)", async () => {
    grant("structures.properties.read");
    const list = jest.spyOn(historyService, operation).mockResolvedValue(page([]));

    await render(Screen, { id: params.id });

    expect(list).not.toHaveBeenCalled();
    const shown = texts();
    expect(shown).toContain("Você não tem acesso a esta área");
    expect(shown).toContain("Peça acesso a um administrador para ver o histórico.");
    expect(shown).not.toContain("Todo o período");

    await press(button("Voltar ao início"));
    expect(router.replace).toHaveBeenCalledWith("/home");
  });
});

describe("permissão com escopo (cenário 2.7)", () => {
  it("abre a própria propriedade e recusa outra, o setor e o cargo", async () => {
    grant({ code: HISTORY_READ, scope: "property" });
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
      id: "user-1",
      officialLink: { property: { id: "property-1" }, sector: { id: "sector-1" } },
    });
    const properties = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockResolvedValue(page([entry(1)]));
    const sectors = jest.spyOn(historyService, "listSectorHistory");
    const jobTitles = jest.spyOn(historyService, "listJobTitleHistory");

    await render(PropertyHistory, { id: "property-1", name: "Sede" });
    expect(texts()).toContain("Pessoa 1 editou o contato");

    for (const [Screen, id] of [
      [PropertyHistory, "property-2"],
      [SectorHistory, "sector-1"],
      [JobTitleHistory, "job-title-1"],
    ]) {
      act(() => renderer.unmount());
      await render(Screen, { id });
      expect(texts()).toContain("Você não tem acesso a esta área");
    }
    expect(properties).toHaveBeenCalledTimes(1);
    expect(sectors).not.toHaveBeenCalled();
    expect(jobTitles).not.toHaveBeenCalled();
  });
});

describe("itens", () => {
  it("abre e fecha os campos alterados, com o valor anterior e o novo", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([entry(1)]));

    await render();
    expect(texts()).not.toContain("(41) 3333-0100");

    await press(pressable("Ver o que mudou (1): Pessoa 1 editou o contato"));
    const shown = texts();
    expect(shown).toContain("TELEFONE DE CONTATO");
    expect(shown).toContain("(41) 3333-0100");
    expect(shown).toContain("(41) 3333-0190");

    await press(pressable("Ocultar o que mudou: Pessoa 1 editou o contato"));
    expect(texts()).not.toContain("(41) 3333-0100");
  });

  it("nenhum código, identificador ou nome de campo cru chega à tela", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(
      page([
        entry(1, {
          action: "mergedByJob",
          actor: { id: "user-9", name: null },
          origin: "bulkImport",
          changes: [
            { field: "costCenter", previousValue: "cc-1", newValue: "cc-2" },
            { field: "photoFileId", previousValue: "file-1", newValue: "file-2" },
            { field: "managers", previousValue: ["user-7"], newValue: ["user-8"] },
          ],
        }),
      ]),
    );

    await render();
    await press(pressable("Ver o que mudou (3): Alteração registrada"));

    const shown = texts();
    expect(shown).toContain("Alteração registrada");
    expect(shown).toContain("Nome indisponível no momento · 10:00");
    expect(shown).toContain("Motivo: Alteração automática");
    expect(shown).toContain("OUTRO DADO");
    expect(shown).toContain("FOTO");
    expect(shown.join("\n")).not.toMatch(
      /mergedByJob|bulkImport|costCenter|cc-\d|file-\d|user-\d|photoFileId/,
    );
  });

  it("sem o nome na rota, lê o registro para o subtítulo", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([entry(1)]));
    jest.spyOn(historyService, "listSectorHistory").mockResolvedValue(page([entry(1)]));
    jest.spyOn(historyService, "listJobTitleHistory").mockResolvedValue(page([entry(1)]));
    jest
      .spyOn(propertiesService, "getProperty")
      .mockResolvedValue({ property: { id: "property-1", name: "Hotel Lapa" } });
    jest
      .spyOn(sectorsService, "getSector")
      .mockResolvedValue({ sector: { id: "sector-1", name: "Copa" } });
    jest
      .spyOn(jobTitlesService, "getJobTitle")
      .mockRejectedValue(failure(503, "SERVICE_UNAVAILABLE"));

    await render(PropertyHistory, { id: "property-1" });
    expect(texts()).toContain("Alterações de Hotel Lapa, da mais recente para a mais antiga.");
    act(() => renderer.unmount());
    await render(SectorHistory, { id: "sector-1" });
    expect(texts()).toContain("Alterações de Copa, da mais recente para a mais antiga.");
    act(() => renderer.unmount());
    // Sem o nome, a lista continua valendo.
    await render(JobTitleHistory, { id: "job-title-1" });
    expect(texts()).toContain("Alterações da mais recente para a mais antiga.");
    expect(texts()).toContain("Pessoa 1 editou o contato");
  });
});

describe("filtros (cenários 2.2 e 2.3)", () => {
  it('conta os eventos das escolhas e só aplica em "Ver N eventos"', async () => {
    const list = jest
      .spyOn(historyService, "listJobTitleHistory")
      .mockImplementation(async (_id, query) =>
        query.actions.length > 0 ? page([entry(17)]) : page(entries(1, 10), { totalItems: 14 }),
      );
    await render(JobTitleHistory, { id: "job-title-1", name: "Gerente" });

    await press(pressable("Filtros"));
    expect(texts()).toContain("Filtrar histórico");
    expect(button("Ver 14 eventos")).toBeTruthy();

    await press(pressable("30 dias"));
    await press(pressable("Cargo superior"));
    expect(button("Ver 1 evento")).toBeTruthy();
    expect(button("Limpar (1)")).toBeTruthy();
    // A lista de trás ainda é a anterior.
    expect(texts()).toContain("Mostrando 10 de 14 eventos");

    await press(button("Ver 1 evento"));
    const [, query] = list.mock.calls[list.mock.calls.length - 1];
    expect(query).toMatchObject({ page: 1, pageSize: 10, actions: ["linksChanged"] });
    expect(Date.parse(query.occurredFrom)).toBeLessThan(Date.now() - 29 * 86400000);
    const shown = texts();
    expect(shown).toContain("Pessoa 17 editou o contato");
    expect(shown).not.toContain("Pessoa 1 editou o contato");
    expect(shown).toContain("30 dias");
    expect(shown).toContain("Filtros (1)");
    expect(shown).not.toContain("Filtrar histórico");
  });

  it('sem resultado, oferece "Limpar filtros", que volta a todo o período', async () => {
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockImplementation(async (_id, query) => page(query.occurredFrom ? [] : [entry(1)]));
    await render();

    await press(pressable("Todo o período"));
    await press(pressable("7 dias"));
    await press(button("Ver 0 eventos"));

    expect(texts()).toContain("Nenhum evento para estes filtros");
    expect(texts()).toContain("Mude o período ou o tipo de evento.");

    await press(button("Limpar filtros"));
    expect(list.mock.calls[list.mock.calls.length - 1][1].occurredFrom).toBeUndefined();
    expect(texts()).toContain("Pessoa 1 editou o contato");
    expect(texts()).toContain("Todo o período");
  });

  it('o "×" da pílula retira o período', async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([entry(1)]));
    await render();

    await press(pressable("Todo o período"));
    await press(pressable("90 dias"));
    await press(button("Ver 1 evento"));
    expect(texts()).not.toContain("Todo o período");

    await press(pressable("Retirar 90 dias"));
    expect(texts()).toContain("Todo o período");
  });

  it("período invertido mostra o erro e não faz consulta nenhuma (HIST 12.17)", async () => {
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockResolvedValue(page([entry(1)]));
    await render();
    await press(pressable("Todo o período"));
    await press(pressable("Personalizado"));
    await type("De", "20102026");
    await act(async () => {});
    list.mockClear();

    await type("Até", "12102026");
    expect(texts()).toContain("A data final não pode ser antes da inicial.");

    await press(button("Ver eventos"));
    expect(texts()).toContain("Filtrar histórico");
    expect(list).not.toHaveBeenCalled();

    // Corrigida, a data final entra inteira.
    await type("Até", "22102026");
    await act(async () => {});
    await press(button("Ver 1 evento"));
    const [, query] = list.mock.calls[list.mock.calls.length - 1];
    expect(query.occurredFrom).toBe(new Date(2026, 9, 20).toISOString());
    expect(query.occurredTo).toBe(new Date(2026, 9, 22, 23, 59, 59, 999).toISOString());
    expect(texts()).toContain("20/10/2026 a 22/10/2026");
  });

  it("o período personalizado também vem do calendário (HIST 12.17)", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([entry(1)]));
    await render();
    await press(pressable("Todo o período"));
    await press(pressable("Personalizado"));

    await pickDate(renderer.root, "Abrir o calendário: De", new Date(2026, 9, 20));
    await pickDate(renderer.root, "Abrir o calendário: Até", new Date(2026, 9, 22));
    await press(button("Ver 1 evento"));

    expect(texts()).toContain("20/10/2026 a 22/10/2026");
  });

  it("o leitor de tela alcança o botão do calendário dentro da folha", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([entry(1)]));
    await render();
    await press(pressable("Todo o período"));
    await press(pressable("Personalizado"));

    // No iPhone, quem está dentro de um elemento `accessible` não é lido.
    const around = [];
    for (let node = pressable("Abrir o calendário: De").parent; node; node = node.parent) {
      if (typeof node.type === "string" && node.props.accessible) {
        around.push(node.props.accessibilityLabel);
      }
    }
    expect(around).toEqual([]);
  });

  it("data incompleta só é acusada ao aplicar, e também não consulta", async () => {
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockResolvedValue(page([entry(1)]));
    await render();
    await press(pressable("Todo o período"));
    await press(pressable("Personalizado"));
    list.mockClear();

    await type("De", "2010");
    expect(texts()).not.toContain("Informe a data no formato dd/mm/aaaa.");
    await press(button("Ver eventos"));

    expect(texts()).toContain("Informe a data no formato dd/mm/aaaa.");
    expect(list).not.toHaveBeenCalled();
  });

  it("descarta a resposta do filtro anterior que chega depois", async () => {
    const slow = deferred();
    jest.spyOn(historyService, "listPropertyHistory").mockImplementation((_id, query) => {
      if (query.pageSize === 1) return Promise.resolve(page([], { totalItems: 1 }));
      return query.actions.length > 0 ? Promise.resolve(page([entry(2)])) : slow.promise;
    });
    await render();
    expect(texts()).toContain("Carregando o histórico…");

    await press(pressable("Filtros"));
    await press(pressable("Responsáveis"));
    await press(button("Ver 1 evento"));
    expect(texts()).toContain("Pessoa 2 editou o contato");

    await act(async () => slow.resolve(page([entry(1)])));
    expect(texts()).toContain("Pessoa 2 editou o contato");
    expect(texts()).not.toContain("Pessoa 1 editou o contato");
  });

  it("descarta a resposta do registro anterior quando a rota muda", async () => {
    const slow = deferred();
    jest
      .spyOn(historyService, "listPropertyHistory")
      .mockImplementation((id) =>
        id === "property-1" ? slow.promise : Promise.resolve(page([entry(2)])),
      );
    await render();

    mockSession.params = { id: "property-2", name: "Hotel Lapa" };
    await act(async () => renderer.update(React.createElement(PropertyHistory)));
    await act(async () => slow.resolve(page([entry(1)])));

    expect(texts()).toContain("Alterações de Hotel Lapa, da mais recente para a mais antiga.");
    expect(texts()).toContain("Pessoa 2 editou o contato");
    expect(texts()).not.toContain("Pessoa 1 editou o contato");
  });
});

describe('"Mostrar mais" (HIST 12.21)', () => {
  it("soma a página seguinte sem repetir item, e o toque duplo pede uma vez só", async () => {
    const next = deferred();
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockImplementation((_id, query) =>
        query.page === 1
          ? Promise.resolve(page(entries(1, 10), { totalItems: 14 }))
          : next.promise,
      );
    await render();
    expect(texts()).toContain("Mostrando 10 de 14 eventos");

    const more = button("Mostrar mais 4");
    await act(async () => {
      more.props.onPress();
      more.props.onPress();
    });
    expect(list.mock.calls.filter(([, query]) => query.page === 2)).toHaveLength(1);

    // Um item novo deslocou a página: o 10 volta repetido.
    await act(async () => next.resolve(page(entries(10, 14), { number: 2, totalItems: 14 })));
    const shown = texts();
    expect(shown.filter((text) => text === "Pessoa 10 editou o contato")).toHaveLength(1);
    expect(shown).toContain("Pessoa 14 editou o contato");
    expect(shown).toContain("Mostrando 14 de 14 eventos");
    expect(button("Mostrar mais 1")).toBeUndefined();
  });

  it("a falha mantém os itens e oferece nova tentativa", async () => {
    let fails = true;
    jest.spyOn(historyService, "listPropertyHistory").mockImplementation(async (_id, query) => {
      if (query.page === 1) return page(entries(1, 10), { totalItems: 14 });
      if (fails) throw failure(500, "INTERNAL_SERVER_ERROR");
      return page(entries(11, 14), { number: 2, totalItems: 14 });
    });
    await render();
    await press(button("Mostrar mais 4"));

    expect(texts()).toContain("Não foi possível carregar mais itens.");
    expect(texts()).toContain("Pessoa 1 editou o contato");

    fails = false;
    await pressText("Tentar novamente");
    expect(texts()).not.toContain("Não foi possível carregar mais itens.");
    expect(texts()).toContain("Pessoa 14 editou o contato");
  });
});

describe("estados (FR-010)", () => {
  it("carregando", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockReturnValue(new Promise(() => {}));
    await render();

    expect(texts()).toContain("Carregando o histórico…");
  });

  it("vazio, sem filtro", async () => {
    jest.spyOn(historyService, "listPropertyHistory").mockResolvedValue(page([]));
    await render();

    expect(texts()).toContain("Nenhuma alteração registrada");
    expect(texts()).toContain(
      "As alterações desta propriedade aparecem aqui assim que forem feitas.",
    );
  });

  it.each([
    [500, "INTERNAL_SERVER_ERROR", "Não foi possível carregar o histórico"],
    [503, "SERVICE_UNAVAILABLE", "Histórico indisponível agora"],
    [0, "REQUEST_TIMEOUT", "Histórico indisponível agora"],
    [0, "NETWORK_ERROR", "Sem conexão"],
  ])("falha %s %s: cada uma com o seu texto e nova tentativa", async (status, code, title) => {
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockRejectedValueOnce(failure(status, code))
      .mockResolvedValue(page([entry(1)]));
    await render();
    expect(texts()).toContain(title);

    await press(button("Tentar novamente"));
    expect(list).toHaveBeenCalledTimes(2);
    expect(texts()).toContain("Pessoa 1 editou o contato");
  });

  it("recusa do servidor leva ao mesmo estado de sem permissão", async () => {
    jest
      .spyOn(historyService, "listPropertyHistory")
      .mockRejectedValue(failure(403, "FORBIDDEN"));
    await render();

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(texts()).not.toContain("Todo o período");
  });

  it("registro que não existe tem a volta à lista", async () => {
    jest
      .spyOn(historyService, "listJobTitleHistory")
      .mockRejectedValue(failure(404, "JOB_TITLE_NOT_FOUND"));
    await render(JobTitleHistory, { id: "job-title-1", name: "Gerente" });

    expect(texts()).toContain("Cargo não encontrado");
    await press(button("Voltar à lista"));
    expect(router.replace).toHaveBeenCalledWith("/job-titles");
  });

  it("falha ao ler as permissões é erro com nova tentativa, e não falta de acesso", async () => {
    const list = jest
      .spyOn(historyService, "listPropertyHistory")
      .mockResolvedValue(page([entry(1)]));
    permissionsService.getUserGrants.mockRejectedValueOnce(new Error("indisponível"));
    await render();

    expect(texts()).toContain("Não foi possível carregar o histórico");
    expect(list).not.toHaveBeenCalled();

    await press(button("Tentar novamente"));
    expect(texts()).toContain("Pessoa 1 editou o contato");
  });
});
