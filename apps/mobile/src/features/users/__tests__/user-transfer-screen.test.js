// Transferência de usuário sobre o mock de cliente (TASK-USER-018), pelos frames
// USR 19.08 a 19.19 da SPEC-019 (FR-017): visibilidade no detalhe, transferência
// para outro setor, troca de cargo com perfis sugeridos e recusas do contrato.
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
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const SelectField = require("@/components/ui/SelectField").default;
const { ApiRequestError } = require("@/services/http/errors");
const jobTitleRoles = require("@/services/job-title-roles/job-title-roles-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const {
  canTransferUser,
  describeTransferWarnings,
  getTransferOutcome,
  isSameDestination,
  toTransferInput,
  TRANSFER_OUTCOME,
} = require("../user-transfer");
const UserDetailsScreen = require("../../../app/users/[id]/index").default;
const TransferUserScreen = require("../../../app/users/[id]/transfer").default;
const NewPrimaryManagersField = require("../components/NewPrimaryManagersField").default;
const PropertyManagersList = require("@/features/properties/components/PropertyManagersList").default;

// Ana Prado: Sede (property-1), Financeiro, Gerente Financeiro. É a única
// responsável pela Sede Curitiba (SPEC-013, P1): só sai dela sem trocar de
// propriedade.
const USER_ID = "user-31";
// Marina Souza: o mesmo vínculo, sem ser responsável por propriedade.
const NOT_MANAGER_ID = "user-1";

let renderer;

async function render(Screen, { roles = ["admin"], params = { id: USER_ID } } = {}) {
  mockSession.user = { id: `account-${roles.join("-")}`, roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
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

async function press(label) {
  await act(async () => {
    await findButton(label).props.onPress();
  });
}

function modal(title) {
  return renderer.root.find((node) => node.props.title === title && "visible" in node.props);
}

// USR 19.12: "Transferir <nome>?", com "Sim, transferir" e "Revisar".
function confirmModal() {
  return renderer.root.find(
    (node) =>
      typeof node.props.title === "string" &&
      /^Transferir .+\?$/.test(node.props.title) &&
      node.props.primaryAction?.label === "Sim, transferir",
  );
}

async function confirmTransfer() {
  await press("Transferir");
  await act(async () => {
    await confirmModal().props.primaryAction.onPress();
  });
}

// USR 19.15: a conclusão em tela cheia, com "Voltar ao usuário".
function isDone() {
  return hasButton("Voltar ao usuário");
}

async function choose(label, value) {
  const field = renderer.root.find(
    (node) => node.type === SelectField && node.props.label === label,
  );
  await act(async () => {
    field.props.onChange(value);
  });
}

function roleOption(name) {
  return renderer.root.find(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      node.props.accessibilityLabel === name &&
      typeof node.props.onPress === "function",
  );
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetUsersMock();
  resetPropertiesMock();
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
});

describe("ponto de entrada", () => {
  it("mostra \"Transferir usuário\" a quem tem `users.users.transfer` e `users.roles.read`", async () => {
    await render(UserDetailsScreen, { roles: ["hr"] });
    expect(hasButton("Transferir usuário")).toBe(true);

    await press("Transferir usuário");
    expect(router.push).toHaveBeenCalledWith(`/users/${USER_ID}/transfer`);
  });

  it("não mostra a ação sem a permissão de transferir", async () => {
    await render(UserDetailsScreen, { roles: ["manager"] });

    expect(texts()).toContain("Ana Prado");
    expect(hasButton("Transferir usuário")).toBe(false);
  });

  it("depende das duas permissões, da situação e do vínculo oficial", () => {
    const active = { status: "active", officialLink: { property: { id: "property-1" } } };
    const access = { canTransfer: true, canReadRoles: true, isAdmin: false };

    expect(canTransferUser(active, access)).toBe(true);
    expect(canTransferUser(active, { ...access, canReadRoles: false })).toBe(false);
    expect(canTransferUser({ ...active, status: "invited" }, access)).toBe(false);
    expect(canTransferUser({ ...active, status: "inactive" }, access)).toBe(false);
    expect(canTransferUser({ status: "active" }, access)).toBe(false);
    expect(canTransferUser({ status: "active" }, { ...access, isAdmin: true })).toBe(true);
  });
});

describe("transferência", () => {
  it("começa com o destino vazio e o vínculo de hoje no cartão, com \"Transferir\" desabilitado", async () => {
    await render(TransferUserScreen);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Ana Prado",
        "Hoje: Gerente Financeiro · Financeiro · Sede Curitiba",
        "Onde vai trabalhar",
        "A transferência vale na hora. Ninguém no destino precisa aprovar.",
      ]),
    );
    const fields = renderer.root.findAllByType(SelectField);
    expect(fields.map((field) => field.props.placeholder)).toEqual([
      "Selecione a propriedade",
      "Selecione o setor",
      "Selecione o cargo",
    ]);
    expect(fields[0].props.value).toBe("");
    expect(findButton("Transferir").props.disabled).toBe(true);
  });

  it("transfere para outra propriedade sem trocar o cargo e sem enviar `roles`", async () => {
    const spy = jest.spyOn(usersService, "transferUser");
    await render(TransferUserScreen, { params: { id: NOT_MANAGER_ID } });

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    expect(texts()).not.toContain("Perfis do novo cargo");

    expect(findButton("Transferir").props.disabled).toBe(false);
    await confirmTransfer();

    expect(spy).toHaveBeenCalledWith(
      NOT_MANAGER_ID,
      { propertyId: "property-2", sectorId: "sector-financeiro", jobTitleId: "job-title-gerente-financeiro" },
      expect.anything(),
    );
    expect(isDone()).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "A mudança já vale. Onde trabalhava antes fica no histórico.",
        "Setor",
        "Financeiro",
        "Cargo",
        "Gerente Financeiro",
      ]),
    );

    await press("Voltar ao usuário");
    expect(router.replace).toHaveBeenCalledWith(`/users/${NOT_MANAGER_ID}`);

    const user = await usersService.getUser(NOT_MANAGER_ID, { roles: ["admin"] });
    expect(user.officialLink.property.id).toBe("property-2");
  });

  it("na troca de cargo, sugere os perfis do cargo de destino e envia a lista ajustada", async () => {
    const rolesSpy = jest.spyOn(jobTitleRoles, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-atendente",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
    const transferSpy = jest.spyOn(usersService, "transferUser");
    await render(TransferUserScreen);

    await choose("Propriedade", "property-1");
    await choose("Setor", "sector-atendimento");
    await choose("Cargo", "job-title-atendente");

    expect(rolesSpy).toHaveBeenCalledWith("job-title-atendente", expect.anything());
    expect(texts()).toContain("Perfis do novo cargo");
    expect(roleOption("Recepção").props.accessibilityState.checked).toBe(true);
    expect(texts()).not.toContain("Administrador");

    await act(async () => {
      roleOption("Colaborador").props.onPress();
    });
    await confirmTransfer();

    expect(transferSpy.mock.calls[0][1]).toEqual({
      propertyId: "property-1",
      sectorId: "sector-atendimento",
      jobTitleId: "job-title-atendente",
      roles: ["recepcao", "colaborador"],
    });
    expect(isDone()).toBe(true);
  });

  it("desmarcar todos os perfis bloqueia \"Transferir\" com \"Marque ao menos um perfil.\"", async () => {
    jest.spyOn(jobTitleRoles, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-atendente",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
    await render(TransferUserScreen);

    await choose("Propriedade", "property-1");
    await choose("Setor", "sector-atendimento");
    await choose("Cargo", "job-title-atendente");
    await act(async () => {
      roleOption("Recepção").props.onPress();
    });

    expect(texts()).toContain("Marque ao menos um perfil.");
    expect(findButton("Transferir").props.disabled).toBe(true);
  });

  it("cargo sem perfis sugeridos pede ao menos um perfil", async () => {
    jest
      .spyOn(jobTitleRoles, "getJobTitleRoles")
      .mockResolvedValue({ jobTitleId: "job-title-atendente", roles: [] });
    await render(TransferUserScreen);

    await choose("Propriedade", "property-1");
    await choose("Setor", "sector-atendimento");
    await choose("Cargo", "job-title-atendente");

    expect(texts()).toContain("Este cargo não tem perfis sugeridos. Marque ao menos um perfil.");
    expect(findButton("Transferir").props.disabled).toBe(true);
  });
});

describe("recusas", () => {
  it("`FORBIDDEN` mostra o pop-up de sem permissão e mantém o formulário", async () => {
    jest.spyOn(usersService, "transferUser").mockRejectedValue(
      new ApiRequestError("Sem permissão.", { status: 403, code: "FORBIDDEN" }),
    );
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(modal("Sem permissão para esta ação").props.visible).toBe(true);
    expect(modal("Sem permissão para esta ação").props.description).toBe(
      "Você não tem permissão para transferir usuários. Fale com o administrador do SURA.",
    );
    expect(texts()).toContain("Onde vai trabalhar");
  });

  it("quem chega à tela sem a permissão vê o pop-up de sem permissão e volta ao detalhe", async () => {
    await render(TransferUserScreen, { roles: ["manager"] });

    expect(modal("Sem permissão para esta ação").props.visible).toBe(true);

    await act(async () => {
      modal("Sem permissão para esta ação").props.onRequestClose();
    });
    expect(router.replace).toHaveBeenCalledWith(`/users/${USER_ID}`);
  });

  it("`SERVICE_UNAVAILABLE` mostra o alerta do USR 19.16 e mantém o que foi preenchido", async () => {
    jest.spyOn(usersService, "transferUser").mockRejectedValue(
      new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível transferir",
        "A transferência não foi feita. O que você preencheu continua aqui.",
      ]),
    );
    expect(isDone()).toBe(false);
    expect(texts()).not.toContain("Sem internet. A transferência não foi enviada.");
    const property = renderer.root.find(
      (node) => node.type === SelectField && node.props.label === "Propriedade",
    );
    expect(property.props.value).toBe("property-2");
    expect(hasButton("Tentar novamente")).toBe(true);
  });

  it("sem internet no envio, mostra o alerta do USR 19.19 e desabilita \"Transferir\"", async () => {
    jest
      .spyOn(usersService, "transferUser")
      .mockRejectedValue(new ApiRequestError("Sem conexão.", { status: 0 }));
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Sem internet. A transferência não foi enviada. O que você preencheu continua aqui.",
      ]),
    );
    expect(findButton("Transferir").props.disabled).toBe(true);
    expect(hasButton("Tentar novamente")).toBe(true);
  });

  it("traduz os erros do contrato sem cair em falha de conexão", () => {
    const user = { name: "Ana Prado" };
    const outcome = (code, details) => getTransferOutcome({ code, status: 409, details }, user);

    expect(outcome("VALIDATION_ERROR", { field: "sectorId" })).toEqual({
      type: TRANSFER_OUTCOME.FIELD,
      field: "sectorId",
      message: "Esta opção não está mais disponível. Escolha outra.",
    });
    expect(outcome("VALIDATION_ERROR", { field: "roles" }).type).toBe(TRANSFER_OUTCOME.ROLES);
    expect(outcome("USER_WITHOUT_ROLES")).toEqual({
      type: TRANSFER_OUTCOME.ROLES,
      message: "Marque ao menos um perfil.",
    });
    expect(outcome("USER_ALREADY_INACTIVE").dialog.title).toBe("Este usuário está inativo");
    expect(outcome("USER_ALREADY_INACTIVE").dialog.description).toBe(
      "Ana Prado não tem vínculo para transferir.",
    );
    expect(outcome("SERVICE_UNAVAILABLE").type).toBe(TRANSFER_OUTCOME.SEND_FAILED);
    expect(outcome("TRANSFER_SAME_DESTINATION").dialog.action).toBe("details");
    expect(outcome("USER_NOT_FOUND").dialog).toEqual(
      expect.objectContaining({ action: "list", actionLabel: "Voltar para usuários" }),
    );
    expect(outcome("VALIDATION_ERROR", { field: "nickname" }).type).toBe(TRANSFER_OUTCOME.DIALOG);
    expect(outcome("VALIDATION_ERROR").type).toBe(TRANSFER_OUTCOME.DIALOG);
  });

  it("só a falta de resposta é falha de conexão", () => {
    expect(getTransferOutcome({ status: 0 }, {}).type).toBe(TRANSFER_OUTCOME.CONNECTION);
    expect(getTransferOutcome({ status: 502 }, {}).type).toBe(TRANSFER_OUTCOME.SEND_FAILED);
  });

  it("monta o corpo: `roles` só na troca de cargo e sem o `admin`", () => {
    const user = {
      officialLink: {
        property: { id: "p1" },
        sector: { id: "s1" },
        jobTitle: { id: "j1" },
      },
    };

    expect(toTransferInput(user, { propertyId: "p2", sectorId: "s1", jobTitleId: "j1" }, ["x"])).toEqual(
      { propertyId: "p2", sectorId: "s1", jobTitleId: "j1" },
    );
    expect(
      toTransferInput(user, { propertyId: "p2", sectorId: "s1", jobTitleId: "j2" }, ["x", "admin"]),
    ).toEqual({ propertyId: "p2", sectorId: "s1", jobTitleId: "j2", roles: ["x"] });
    expect(isSameDestination(user, { propertyId: "p1", sectorId: "s1", jobTitleId: "j2" })).toBe(true);
    // `primaryManagers` só no reenvio depois do 409 do principal (research D12).
    expect(
      toTransferInput(user, { propertyId: "p2", sectorId: "s1", jobTitleId: "j1" }, [], [
        { propertyId: "p1", userId: "u2" },
      ]),
    ).toEqual({
      propertyId: "p2",
      sectorId: "s1",
      jobTitleId: "j1",
      primaryManagers: [{ propertyId: "p1", userId: "u2" }],
    });
  });
});

// SPEC-013, história 5 (T051 e T078): o bloqueio pelo último responsável (PROP
// 13.28), a escolha do novo principal na confirmação depois do primeiro envio
// (PROP 13.27; research D12) e o aviso de limite (PROP 13.29).
describe("responsáveis da propriedade na transferência (SPEC-013)", () => {
  async function userIdOf(name) {
    const { items } = await usersService.listUsers({ search: name, pageSize: 50 }, { roles: ["admin"] });
    return items.find((user) => user.name === name).id;
  }

  function visibleOutcome() {
    return renderer.root.findAll(
      (node) =>
        "visible" in node.props &&
        node.props.visible === true &&
        node.props.title !== "Transferir colaborador?",
    )[0];
  }

  it("a única responsável pela origem não vai para outra propriedade (cenário 5.3)", async () => {
    await render(TransferUserScreen);
    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(visibleOutcome().props.title).toBe("Não é possível transferir");
    expect(visibleOutcome().props.description).toBe(
      "Ana Prado é a última pessoa responsável ativa pela propriedade Sede Curitiba. Defina outro responsável antes de transferir.",
    );
    expect(isDone()).toBe(false);
    expect(texts()).toContain("Onde vai trabalhar");
    const user = await usersService.getUser(USER_ID, { roles: ["admin"] });
    expect(user.officialLink.property.id).toBe("property-1");
  });

  // A escolha do novo principal usa a lista de responsáveis (PROP 13.24 e 13.27):
  // o escolhido com o selo "Principal" e os demais com "Tornar principal".
  function primaryFlags() {
    return renderer.root
      .findAllByType(NewPrimaryManagersField)
      .flatMap((field) => field.findAllByType(PropertyManagersList))
      .flatMap((list) => list.props.managers.map((manager) => manager.primary));
  }

  async function choosePrimary(name) {
    const action = renderer.root.find(
      (node) =>
        node.props.accessibilityLabel === `Tornar ${name} principal` &&
        typeof node.props.onPress === "function",
    );
    await act(async () => {
      action.props.onPress();
    });
  }

  async function transferCarlaToBeloHorizonte() {
    const id = await userIdOf("Carla Meneses");
    await render(TransferUserScreen, { params: { id } });
    await choose("Propriedade", "property-21");
    await choose("Setor", "sector-governanca");
    await choose("Cargo", "job-title-governanta");
    await confirmTransfer();
    return id;
  }

  it("a principal com outros responsáveis vê de novo a confirmação, com quem fica, e nada muda (cenário 5.6; PROP 13.27)", async () => {
    const id = await transferCarlaToBeloHorizonte();

    const otherDialogs = renderer.root.findAll(
      (node) =>
        "visible" in node.props &&
        node.props.visible === true &&
        typeof node.props.title === "string" &&
        node.props.title !== "Transferir Carla Meneses?",
    );
    expect(otherDialogs).toHaveLength(0);
    const dialog = modal("Transferir Carla Meneses?");
    expect(dialog.props.visible).toBe(true);
    expect(dialog.props.description).toBe(
      "Carla Meneses passa para a propriedade Rede Andrade Belo Horizonte e deixa de responder pela propriedade Rede Andrade Belém, onde é responsável principal. Escolha o novo principal entre os responsáveis que ficam.",
    );
    expect(dialog.props.primaryAction.label).toBe("Sim, transferir");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Responsáveis que ficam",
        "1 responsável",
        "Eduarda Nogueira",
        "Coordenador de Operações · Rede Andrade Santos",
        "Tornar principal",
        "Escolha o novo principal da propriedade Rede Andrade Belém para transferir Carla Meneses.",
      ]),
    );
    expect(texts()).not.toContain("Novo principal da propriedade Rede Andrade Belém");
    expect(primaryFlags()).toEqual([false]);
    const user = await usersService.getUser(id, { roles: ["admin"] });
    expect(user.officialLink.property.id).toBe("property-5");
  });

  it("sem escolher o novo principal, a confirmação fica aberta e nada é enviado", async () => {
    await transferCarlaToBeloHorizonte();
    const spy = jest.spyOn(usersService, "transferUser");

    await act(async () => {
      await modal("Transferir Carla Meneses?").props.primaryAction.onPress();
    });

    expect(spy).not.toHaveBeenCalled();
    expect(modal("Transferir Carla Meneses?").props.visible).toBe(true);
  });

  it("escolhido o novo principal, o reenvio leva `primaryManagers` e conclui (cenário 5.5)", async () => {
    const id = await transferCarlaToBeloHorizonte();
    const spy = jest.spyOn(usersService, "transferUser");

    await choosePrimary("Eduarda Nogueira");
    expect(primaryFlags()).toEqual([true]);
    await act(async () => {
      await modal("Transferir Carla Meneses?").props.primaryAction.onPress();
    });

    expect(spy.mock.calls[0][1].primaryManagers).toEqual([
      { propertyId: "property-5", userId: "manager-eduarda-nogueira" },
    ]);
    // Belo Horizonte já tem 5 responsáveis: a conclusão traz o aviso do PROP 13.29.
    expect(isDone()).toBe(true);
    expect(texts()).toContain("Atenção");
    const user = await usersService.getUser(id, { roles: ["admin"] });
    expect(user.officialLink.property.id).toBe("property-21");
  });

  it("trocar a propriedade de destino recomeça a escolha", async () => {
    await transferCarlaToBeloHorizonte();
    await act(async () => {
      await modal("Transferir Carla Meneses?").props.secondaryAction?.onPress?.();
    });

    await choose("Propriedade", "property-2");

    expect(renderer.root.findAllByType(NewPrimaryManagersField)).toHaveLength(0);
  });

  it("o destino com 5 responsáveis não impede a transferência, e a conclusão avisa (cenário 5.7)", async () => {
    const id = await userIdOf("Eduarda Nogueira");
    await render(TransferUserScreen, { params: { id } });
    await choose("Propriedade", "property-21");
    await choose("Setor", "sector-recepcao");
    await choose("Cargo", "job-title-supervisor-de-recepcao");
    await confirmTransfer();

    // PROP 13.29: a conclusão em tela cheia (USR 19.15) traz o aviso acima do
    // resumo.
    expect(isDone()).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Atenção",
        "Eduarda Nogueira passou para a propriedade Rede Andrade Belo Horizonte, mas não virou responsável por ela: a propriedade Rede Andrade Belo Horizonte já tem 5 responsáveis.",
      ]),
    );
  });

  it("traduz os dois 409 e não os trata como falha de conexão", () => {
    const user = {
      name: "Ana Prado",
      officialLink: { property: { id: "property-1", name: "Sede Curitiba" } },
    };

    expect(
      getTransferOutcome(
        { status: 409, code: "USER_IS_LAST_PROPERTY_MANAGER", details: { propertyIds: ["property-1"] } },
        user,
      ).dialog,
    ).toEqual(
      expect.objectContaining({
        title: "Não é possível transferir",
        action: "stay",
        description:
          "Ana Prado é a última pessoa responsável ativa pela propriedade Sede Curitiba. Defina outro responsável antes de transferir.",
      }),
    );
    // Com os responsáveis que ficam, a escolha do novo principal (research D12).
    expect(
      getTransferOutcome(
        {
          status: 409,
          code: "USER_IS_PRIMARY_PROPERTY_MANAGER",
          details: {
            properties: [
              { propertyId: "property-1", propertyName: "Sede Curitiba", remainingManagers: [{ id: "u2" }] },
            ],
          },
        },
        user,
      ),
    ).toEqual({
      type: TRANSFER_OUTCOME.PRIMARY_CHOICE,
      blocks: [{ propertyId: "property-1", propertyName: "Sede Curitiba", remainingManagers: [{ id: "u2" }] }],
    });
    // Sem eles, só a mensagem.
    expect(
      getTransferOutcome(
        {
          status: 409,
          code: "USER_IS_PRIMARY_PROPERTY_MANAGER",
          details: { properties: [{ propertyId: "property-1", propertyName: "Sede Curitiba" }] },
        },
        user,
      ).dialog.description,
    ).toBe(
      "Ana Prado é a pessoa responsável principal pela propriedade Sede Curitiba, que tem outros responsáveis. Defina o novo responsável principal da propriedade antes de transferir.",
    );
    // `details.properties` dá o nome no bloqueio do último (research D11).
    expect(
      getTransferOutcome(
        {
          status: 409,
          code: "USER_IS_LAST_PROPERTY_MANAGER",
          details: { propertyIds: ["p9"], properties: [{ propertyId: "p9", propertyName: "Hotel Batel" }] },
        },
        user,
      ).dialog.description,
    ).toBe(
      "Ana Prado é a última pessoa responsável ativa pela propriedade Hotel Batel. Defina outro responsável antes de transferir.",
    );
    expect(
      getTransferOutcome(
        { status: 400, code: "VALIDATION_ERROR", details: { field: "primaryManagers" } },
        user,
      ).type,
    ).toBe(TRANSFER_OUTCOME.PRIMARY_RESET);
  });

  it("descreve o aviso de limite e ignora os códigos que não conhece", () => {
    expect(
      describeTransferWarnings(
        [
          { code: "PROPERTY_MANAGERS_LIMIT_REACHED", propertyId: "p5", propertyName: "Hotel Cheio" },
          { code: "OUTRO_AVISO", propertyId: "p6" },
        ],
        { name: "Bia" },
      ),
    ).toBe(
      "Bia passou para a propriedade Hotel Cheio, mas não virou responsável por ela: a propriedade Hotel Cheio já tem 5 responsáveis.",
    );
    expect(describeTransferWarnings([], { name: "Bia" })).toBe("");
    expect(describeTransferWarnings(undefined, { name: "Bia" })).toBe("");
  });
});
