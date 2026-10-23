// Transferência de usuário sobre o mock de cliente (TASK-USER-018 e seção 12
// da Especificação de UX/UI — Usuários): visibilidade no detalhe, transferência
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
const {
  canTransferUser,
  getTransferOutcome,
  isSameDestination,
  toTransferInput,
  TRANSFER_OUTCOME,
} = require("../user-transfer");
const UserDetailsScreen = require("../../../app/users/[id]/index").default;
const TransferUserScreen = require("../../../app/users/[id]/transfer").default;

// Ana Prado: Sede (property-1), Financeiro, Gerente Financeiro.
const USER_ID = "user-31";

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

function findButton(label) {
  return renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
}

function hasButton(label) {
  return (
    renderer.root.findAll(
      (node) => node.props.label === label && typeof node.props.onPress === "function",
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

async function confirmTransfer() {
  await press("Transferir");
  await act(async () => {
    await modal("Transferir colaborador?").props.primaryAction.onPress();
  });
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
  it("começa no vínculo atual, com \"Transferir\" desabilitado", async () => {
    await render(TransferUserScreen);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Escolha uma propriedade ou um setor diferente do atual.",
        "Propriedade: Sede Curitiba",
      ]),
    );
    expect(findButton("Transferir").props.disabled).toBe(true);
  });

  it("transfere para outra propriedade sem trocar o cargo e sem enviar `roles`", async () => {
    const spy = jest.spyOn(usersService, "transferUser");
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    expect(texts()).not.toContain("Perfis do novo cargo");

    await confirmTransfer();

    expect(spy).toHaveBeenCalledWith(
      USER_ID,
      { propertyId: "property-2", sectorId: "sector-financeiro", jobTitleId: "job-title-gerente-financeiro" },
      expect.anything(),
    );
    expect(modal("Colaborador transferido").props.visible).toBe(true);

    const user = await usersService.getUser(USER_ID, { roles: ["admin"] });
    expect(user.officialLink.property.id).toBe("property-2");
  });

  it("na troca de cargo, sugere os perfis do cargo de destino e envia a lista ajustada", async () => {
    const rolesSpy = jest.spyOn(jobTitleRoles, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-atendente",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
    const transferSpy = jest.spyOn(usersService, "transferUser");
    await render(TransferUserScreen);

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
    expect(modal("Colaborador transferido").props.visible).toBe(true);
  });

  it("desmarcar todos os perfis bloqueia \"Transferir\" com \"Marque ao menos um perfil.\"", async () => {
    jest.spyOn(jobTitleRoles, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-atendente",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
    await render(TransferUserScreen);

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
    expect(texts()).toContain("Seu perfil não permite esta transferência. Fale com o administrador do SURA.");
    expect(texts()).toContain("Novo vínculo");
  });

  it("quem chega à tela sem a permissão vê o pop-up de sem permissão e volta ao detalhe", async () => {
    await render(TransferUserScreen, { roles: ["manager"] });

    expect(modal("Sem permissão para esta ação").props.visible).toBe(true);

    await act(async () => {
      modal("Sem permissão para esta ação").props.onRequestClose();
    });
    expect(router.replace).toHaveBeenCalledWith(`/users/${USER_ID}`);
  });

  it("`SERVICE_UNAVAILABLE` não aparece como concluída nem como falha de conexão", async () => {
    jest.spyOn(usersService, "transferUser").mockRejectedValue(
      new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(modal("Transferência indisponível").props.visible).toBe(true);
    expect(modal("Colaborador transferido").props.visible).toBe(false);
    expect(texts()).not.toContain("Não foi possível transferir o colaborador");
  });

  it("falha de conexão mostra o alerta no topo do formulário", async () => {
    jest
      .spyOn(usersService, "transferUser")
      .mockRejectedValue(new ApiRequestError("Sem conexão.", { status: 0 }));
    await render(TransferUserScreen);

    await choose("Propriedade", "property-2");
    await choose("Setor", "sector-financeiro");
    await choose("Cargo", "job-title-gerente-financeiro");
    await confirmTransfer();

    expect(texts()).toContain("Não foi possível transferir o colaborador");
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
    expect(outcome("SERVICE_UNAVAILABLE").dialog.title).toBe("Transferência indisponível");
    expect(outcome("TRANSFER_SAME_DESTINATION").dialog.action).toBe("details");
    expect(outcome("USER_NOT_FOUND").dialog).toEqual(
      expect.objectContaining({ action: "list", actionLabel: "Voltar para usuários" }),
    );
    expect(outcome("VALIDATION_ERROR", { field: "nickname" }).type).toBe(TRANSFER_OUTCOME.DIALOG);
    expect(outcome("VALIDATION_ERROR").type).toBe(TRANSFER_OUTCOME.DIALOG);
  });

  it("só a falta de resposta é falha de conexão", () => {
    expect(getTransferOutcome({ status: 0 }, {}).type).toBe(TRANSFER_OUTCOME.CONNECTION);
    expect(getTransferOutcome({ status: 502 }, {}).dialog.title).toBe("Transferência indisponível");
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
  });
});
