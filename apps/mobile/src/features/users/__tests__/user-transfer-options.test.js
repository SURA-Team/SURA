// Opções de destino da transferência (SPEC-019, história 4, T041): a tela lê
// `getUserTransferOptions` numa só chamada e segue os frames USR 19.08 a 19.19
// (FR-017, DEC-114). Os desfechos do envio estão em `user-transfer-screen.test.js`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "account-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const SelectField = require("@/components/ui/SelectField").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const LockedField = require("../components/LockedField").default;
const { UserUnavailableState } = require("../components/LoadStates");
const {
  describeCurrentLink,
  describeTransferConfirmation,
  describeTransferLock,
  getTransferOutcome,
  initialTransferValues,
  isDestinationComplete,
  TRANSFER_OUTCOME,
} = require("../user-transfer");
const TransferUserScreen = require("../../../app/users/[id]/transfer").default;

// Marina Souza: Sede Curitiba, Financeiro, Gerente Financeiro.
const USER_ID = "user-1";

const CURRENT = {
  property: { id: "property-1", name: "Sede Curitiba" },
  sector: { id: "sector-financeiro", name: "Financeiro" },
  jobTitle: { id: "job-title-gerente-financeiro", name: "Gerente Financeiro" },
};

// Escopo de propriedade (USR 19.11): só a propriedade de quem transfere, e só
// cargos abaixo do dele (ADR-030).
const PROPERTY_SCOPED = {
  scope: { propertyId: "property-1" },
  current: CURRENT,
  properties: [
    {
      id: "property-1",
      name: "Sede Curitiba",
      sectors: [
        {
          id: "sector-atendimento",
          name: "Atendimento",
          jobTitles: [{ id: "job-title-atendente", name: "Atendente" }],
        },
        { id: "sector-vazio", name: "Vazio", jobTitles: [] },
      ],
    },
  ],
};

let renderer;

async function render({ roles = ["admin"] } = {}) {
  mockSession.user = { id: `account-${roles.join("-")}`, roles };
  mockSession.params = { id: USER_ID };
  await act(async () => {
    renderer = create(React.createElement(TransferUserScreen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

// Um botão é um `Button` (prop `label`) ou um link de aviso (`Pressable` com o
// texto do rótulo), como o "Tentar novamente" do InlineAlert (USR 19.17).
function isButton(node, label) {
  if (typeof node.props.onPress !== "function") return false;
  if (node.props.label === label) return true;
  return (
    node.props.accessibilityRole === "button" &&
    node.findAll((child) => child.props.children === label).length > 0
  );
}

function findButton(label) {
  const [button] = renderer.root.findAll((node) => isButton(node, label));
  if (!button) throw new Error(`Botão "${label}" não encontrado.`);
  return button;
}

function hasButton(label) {
  return (
    renderer.root.findAll(
      (node) => isButton(node, label),
    ).length > 0
  );
}

function selectFields() {
  return renderer.root.findAllByType(SelectField).map((field) => field.props.label);
}

function lockedFields() {
  return renderer.root.findAllByType(LockedField).map(({ props }) => [props.label, props.value]);
}

async function choose(label, value) {
  const field = renderer.root.find(
    (node) => node.type === SelectField && node.props.label === label,
  );
  await act(async () => {
    field.props.onChange(value);
  });
}

function modal(title) {
  return renderer.root.find((node) => node.props.title === title && "visible" in node.props);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetUsersMock();
  jest.restoreAllMocks();
  router.replace.mockClear();
});

describe("leitura das opções", () => {
  it("faz uma só chamada, com o id do usuário", async () => {
    const spy = jest.spyOn(usersService, "getTransferOptions");
    await render();

    expect(spy).toHaveBeenCalledTimes(1);
    expect(spy).toHaveBeenCalledWith(USER_ID, expect.anything());
  });

  it("mostra o vínculo de hoje a partir de `current`", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expect(texts()).toContain("Hoje: Gerente Financeiro · Financeiro · Sede Curitiba");
  });
});

describe("estados ao abrir (USR 19.09, 19.17 e 19.18)", () => {
  it("enquanto carrega, mostra \"Carregando os destinos…\" com \"Transferir\" desabilitado e \"Cancelar\" ativo", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockReturnValue(new Promise(() => {}));
    await render();

    expect(texts()).toContain("Carregando os destinos…");
    expect(selectFields()).toEqual([]);
    expect(findButton("Transferir").props.disabled).toBe(true);
    expect(findButton("Cancelar").props.disabled).toBeFalsy();
  });

  it("sem as opções, bloqueia os campos como \"Indisponível\" e \"Tentar novamente\" recarrega", async () => {
    const spy = jest
      .spyOn(usersService, "getTransferOptions")
      .mockRejectedValueOnce(new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }));
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Opções indisponíveis",
        "Não foi possível carregar os destinos agora. Os campos ficam bloqueados até as opções voltarem.",
      ]),
    );
    expect(lockedFields()).toEqual([
      ["Propriedade", "Indisponível"],
      ["Setor", "Indisponível"],
      ["Cargo", "Indisponível"],
    ]);
    expect(findButton("Transferir").props.disabled).toBe(true);

    spy.mockResolvedValueOnce(PROPERTY_SCOPED);
    await act(async () => {
      await findButton("Tentar novamente").props.onPress();
    });

    expect(spy).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain("Opções indisponíveis");
    expect(selectFields()).toEqual(["Setor", "Cargo"]);
  });

  it("o 403 das opções mostra o pop-up de sem permissão, e \"Entendi\" volta ao detalhe (DEC-114 q9)", async () => {
    jest
      .spyOn(usersService, "getTransferOptions")
      .mockRejectedValue(new ApiRequestError("Sem permissão.", { status: 403, code: "FORBIDDEN" }));
    await render();

    const dialog = modal("Sem permissão para esta ação");
    expect(dialog.props.visible).toBe(true);
    expect(dialog.props.description).toBe(
      "Você não tem permissão para transferir usuários. Fale com o administrador do SURA.",
    );
    expect(texts()).not.toContain("Opções indisponíveis");

    await act(async () => {
      dialog.props.onRequestClose();
    });
    expect(router.replace).toHaveBeenCalledWith(`/users/${USER_ID}`);
  });
});

describe("usuário que não pode ser transferido, ao abrir", () => {
  it.each([
    ["USER_ALREADY_INACTIVE", "Este usuário está inativo", "Marina Souza não tem vínculo para transferir."],
    [
      "USER_INVALID_STATE",
      "Ação indisponível",
      "Esta ação não está disponível para a situação atual do usuário.",
    ],
  ])("o 409 %s das opções mostra o motivo, sem \"Tentar novamente\", e volta ao detalhe", async (code, title, description) => {
    jest
      .spyOn(usersService, "getTransferOptions")
      .mockRejectedValue(new ApiRequestError("Recusado.", { status: 409, code }));
    await render();

    const dialog = modal(title);
    expect(dialog.props.visible).toBe(true);
    expect(dialog.props.description).toBe(description);
    expect(texts()).not.toContain("Opções indisponíveis");
    expect(hasButton("Tentar novamente")).toBe(false);
    expect(findButton("Transferir").props.disabled).toBe(true);

    await act(async () => {
      dialog.props.onRequestClose();
    });
    expect(router.replace).toHaveBeenCalledWith(`/users/${USER_ID}`);
  });
});

describe("falha da leitura do usuário ou das permissões ao abrir (H4.6 e H4.11)", () => {
  const FORBIDDEN_TITLE = "Sem permissão para esta ação";
  const unavailable = () =>
    new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" });
  const offline = () => new ApiRequestError("Sem conexão.", { status: 0 });

  function expectUnavailable() {
    expect(texts()).toContain("Opções indisponíveis");
    expect(lockedFields()).toEqual([
      ["Propriedade", "Indisponível"],
      ["Setor", "Indisponível"],
      ["Cargo", "Indisponível"],
    ]);
    expect(findButton("Transferir").props.disabled).toBe(true);
    expect(
      renderer.root.findAll((node) => node.props.title === FORBIDDEN_TITLE && node.props.visible),
    ).toEqual([]);
  }

  async function retry() {
    await act(async () => {
      await findButton("Tentar novamente").props.onPress();
    });
  }

  it.each([
    ["503", unavailable],
    ["sem internet", offline],
  ])("usuário e opções com falha (%s): \"Opções indisponíveis\", e \"Tentar novamente\" lê os dois", async (_, makeError) => {
    const getUser = jest.spyOn(usersService, "getUser").mockRejectedValueOnce(makeError());
    const getOptions = jest
      .spyOn(usersService, "getTransferOptions")
      .mockRejectedValueOnce(makeError())
      .mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expectUnavailable();

    await retry();

    expect(getUser).toHaveBeenCalledTimes(2);
    expect(getOptions).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain("Opções indisponíveis");
    expect(texts()).toContain("Marina Souza");
    expect(selectFields()).toEqual(["Setor", "Cargo"]);
  });

  it("só a leitura do usuário com falha também bloqueia o destino", async () => {
    jest.spyOn(usersService, "getUser").mockRejectedValueOnce(unavailable());
    const getOptions = jest
      .spyOn(usersService, "getTransferOptions")
      .mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expectUnavailable();

    await retry();

    expect(getOptions).toHaveBeenCalledTimes(1);
    expect(selectFields()).toEqual(["Setor", "Cargo"]);
  });

  it.each([
    [403, "FORBIDDEN"],
    [404, "USER_NOT_FOUND"],
  ])("o %s da leitura do usuário continua \"não encontrado ou sem acesso\"", async (status, code) => {
    jest
      .spyOn(usersService, "getUser")
      .mockRejectedValue(new ApiRequestError("Recusado.", { status, code }));
    await render();

    expect(renderer.root.findAllByType(UserUnavailableState)).toHaveLength(1);
    expect(texts()).not.toContain("Opções indisponíveis");
    expect(hasButton("Transferir")).toBe(false);
  });

  it("sem internet, as permissões que não carregaram não viram \"Sem permissão\"", async () => {
    const getGrants = jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(offline());
    jest.spyOn(usersService, "getUser").mockRejectedValueOnce(offline());
    jest
      .spyOn(usersService, "getTransferOptions")
      .mockRejectedValueOnce(offline())
      .mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expectUnavailable();

    await retry();

    expect(getGrants).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain("Opções indisponíveis");
    expect(selectFields()).toEqual(["Setor", "Cargo"]);
  });

  it("só as permissões com falha também bloqueiam o destino, sem o pop-up", async () => {
    jest.spyOn(permissionsService, "getUserGrants").mockRejectedValueOnce(unavailable());
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expectUnavailable();
  });
});

describe("escopo e campos (USR 19.08 e 19.11)", () => {
  it("o escopo de propriedade trava a propriedade, com o aviso e a dica dos cargos", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Alguns campos não podem ser mudados",
        "Você só pode transferir dentro da sua propriedade.",
        "Definida pela sua permissão.",
        "Só aparecem cargos abaixo do seu.",
      ]),
    );
    expect(lockedFields()).toEqual([["Propriedade", "Sede Curitiba"]]);
    expect(selectFields()).toEqual(["Setor", "Cargo"]);
    // A dica é do cargo: fica a 6 dele, como no USR 19.10.
    const hint = renderer.root.find(
      (node) => node.type === Text && node.props.children === "Só aparecem cargos abaixo do seu.",
    );
    expect(hint.parent.findAllByType(SelectField).map((field) => field.props.label)).toEqual(["Cargo"]);
    expect(StyleSheet.flatten(hint.parent.props.style).gap).toBe(6);
  });

  it("\"Transferir\" só se habilita com propriedade, setor e cargo escolhidos (DEC-114 q6)", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    await render();

    expect(findButton("Transferir").props.disabled).toBe(true);
    await choose("Setor", "sector-atendimento");
    expect(findButton("Transferir").props.disabled).toBe(true);
    await choose("Cargo", "job-title-atendente");
    expect(findButton("Transferir").props.disabled).toBe(false);
  });

  it("o campo sem opção no alcance aparece desabilitado e deixa \"Transferir\" desabilitado (DEC-070 q2; DEC-114 q7)", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    await render();

    await choose("Setor", "sector-vazio");

    expect(lockedFields()).toContainEqual(["Cargo", "Nenhuma opção disponível"]);
    // USR 19.21.
    expect(texts()).toContain("Não há cargos abaixo do seu neste setor.");
    expect(findButton("Transferir").props.disabled).toBe(true);
  });

  it("o escopo `sector` trava a propriedade e o setor, e só o cargo é escolhido (USR 19.20, DEC-070 q2)", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue({
      ...PROPERTY_SCOPED,
      scope: { propertyId: "property-1", sectorId: "sector-atendimento" },
      properties: [{ ...PROPERTY_SCOPED.properties[0], sectors: [PROPERTY_SCOPED.properties[0].sectors[0]] }],
    });
    await render();

    expect(lockedFields()).toEqual([
      ["Propriedade", "Sede Curitiba"],
      ["Setor", "Atendimento"],
    ]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Alguns campos não podem ser mudados",
        "Você só pode transferir dentro do seu setor.",
        "Definida pela sua permissão.",
        "Definido pela sua permissão.",
      ]),
    );
    expect(texts()).not.toContain("Você só pode transferir dentro da sua propriedade.");
    expect(selectFields()).toEqual(["Cargo"]);
    await choose("Cargo", "job-title-atendente");
    expect(findButton("Transferir").props.disabled).toBe(false);
  });

  it("sem escopo, não há aviso de campos travados nem a dica dos cargos", async () => {
    await render();

    expect(texts()).not.toContain("Alguns campos não podem ser mudados");
    expect(texts()).not.toContain("Só aparecem cargos abaixo do seu.");
    expect(selectFields()).toEqual(["Propriedade", "Setor", "Cargo"]);
  });
});

describe("envio (USR 19.12 e 19.13)", () => {
  it("a confirmação diz o destino, e enquanto envia os botões ficam desabilitados com \"Transferindo…\"", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    jest.spyOn(usersService, "transferUser").mockReturnValue(new Promise(() => {}));
    jest
      .spyOn(require("@/services/job-title-roles/job-title-roles-service"), "getJobTitleRoles")
      .mockResolvedValue({ jobTitleId: "job-title-atendente", roles: [{ code: "recepcao", name: "Recepção" }] });
    await render();

    await choose("Setor", "sector-atendimento");
    await choose("Cargo", "job-title-atendente");
    await act(async () => {
      await findButton("Transferir").props.onPress();
    });

    const confirm = modal("Transferir Marina Souza?");
    expect(confirm.props.description).toBe(
      "Marina Souza passa a ser Atendente em Atendimento, na propriedade Sede Curitiba, agora. Onde trabalhava antes fica no histórico. Os perfis marcados substituem os perfis atuais.",
    );
    expect(confirm.props.secondaryAction.label).toBe("Revisar");

    await act(async () => {
      confirm.props.primaryAction.onPress();
    });

    expect(hasButton("Transferindo…")).toBe(true);
    expect(findButton("Transferindo…").props.disabled).toBe(true);
    expect(findButton("Cancelar").props.disabled).toBe(true);
  });

  it("o setor recusado no destino mostra o erro do USR 19.14 no campo", async () => {
    jest.spyOn(usersService, "getTransferOptions").mockResolvedValue(PROPERTY_SCOPED);
    jest
      .spyOn(usersService, "transferUser")
      .mockRejectedValue(
        new ApiRequestError("Inválido.", { status: 400, code: "VALIDATION_ERROR", details: { field: "sectorId" } }),
      );
    jest
      .spyOn(require("@/services/job-title-roles/job-title-roles-service"), "getJobTitleRoles")
      .mockResolvedValue({ jobTitleId: "job-title-atendente", roles: [{ code: "recepcao", name: "Recepção" }] });
    await render();

    await choose("Setor", "sector-atendimento");
    await choose("Cargo", "job-title-atendente");
    await act(async () => {
      await findButton("Transferir").props.onPress();
    });
    await act(async () => {
      await modal("Transferir Marina Souza?").props.primaryAction.onPress();
    });

    const sector = renderer.root.find(
      (node) => node.type === SelectField && node.props.label === "Setor",
    );
    expect(sector.props.error).toBe("Este setor não está ativo no Sede Curitiba.");
  });
});

describe("regras da tela", () => {
  it("o destino começa vazio, só com o que o escopo trava", () => {
    expect(initialTransferValues()).toEqual({ propertyId: "", sectorId: "", jobTitleId: "" });
    expect(initialTransferValues({ propertyId: "p1", sectorId: "s1" })).toEqual({
      propertyId: "p1",
      sectorId: "s1",
      jobTitleId: "",
    });
  });

  it("o destino só está completo com os três campos", () => {
    expect(isDestinationComplete({ propertyId: "p", sectorId: "s", jobTitleId: "" })).toBe(false);
    expect(isDestinationComplete({ propertyId: "p", sectorId: "s", jobTitleId: "j" })).toBe(true);
  });

  it("descreve o vínculo de hoje, o aviso do escopo e a confirmação", () => {
    expect(describeCurrentLink(CURRENT)).toBe("Hoje: Gerente Financeiro · Financeiro · Sede Curitiba");
    expect(describeCurrentLink(null)).toBe("");
    expect(describeTransferLock({})).toBe("");
    expect(describeTransferLock({ propertyId: "p1" })).toBe(
      "Você só pode transferir dentro da sua propriedade.",
    );
    expect(describeTransferLock({ propertyId: "p1", sectorId: "s1" })).toBe(
      "Você só pode transferir dentro do seu setor.",
    );
    expect(
      describeTransferConfirmation("Bia", { jobTitleName: "Copeira", sectorName: "Copa", propertyName: "Hotel X" }),
    ).toBe("Bia passa a ser Copeira em Copa, na propriedade Hotel X, agora. Onde trabalhava antes fica no histórico.");
  });

  it("a resposta sem transferência é o USR 19.16, e a falta de resposta, o USR 19.19", () => {
    expect(getTransferOutcome({ status: 503, code: "SERVICE_UNAVAILABLE" }, {}).type).toBe(
      TRANSFER_OUTCOME.SEND_FAILED,
    );
    expect(getTransferOutcome({ status: 0 }, {}).type).toBe(TRANSFER_OUTCOME.CONNECTION);
  });
});
