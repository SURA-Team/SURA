// "Ver alterações" no conflito de edição do setor (SPEC-012, história 4; T064 e
// T067), sobre a comparação da SPEC-006 (D16): os campos que a outra pessoa mudou,
// com o valor de quando a edição abriu e o atual, inclusive depois de várias
// edições; o erro ao ler a versão atual, com nova tentativa (HIST 12.23); sem
// quem nem quando, sem exigir `structures.history.read` e sem consultar o
// histórico; o descarte com confirmação (HIST 12.24); e a revisão sobre a versão
// atual, com o destaque no campo que os dois mudaram e o envio com o `ETag` novo
// (HIST 12.25).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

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
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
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
const { resetSectors } = require("@/services/mocks/sectors-store");
const { resetSectorJobTitles } = require("@/services/mocks/sector-job-titles-store");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const { setMockUsersServiceAvailable } = require("@/services/mocks/fixtures/sectors-fixtures");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { router } = require("expo-router");
const sectorsService = require("@/services/sectors/sectors-service");
const historyService = require("@/services/history/history-service");
const permissionsService = require("@/services/permissions/permissions-service");
const AppModal = require("@/components/ui/AppModal").default;
const SectorDataFields = require("@/features/sectors/components/SectorDataFields").default;
const EditSectorScreen = require("../../../app/sectors/[id]/edit").default;

let renderer;

async function render(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

async function pressButton(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

// Botão do pop-up aberto, que pode repetir o rótulo de um botão da tela.
async function pressDialogButton(label) {
  const modal = renderer.root.findByType(AppModal);
  const button = modal.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

function dialogTitle() {
  const modal = renderer.root.findByType(AppModal);
  return modal.props.visible ? modal.props.title : null;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  resetSectors();
  resetSectorJobTitles();
  resetPropertyTypeSectors();
  resetUsersMock();
  setMockUsersServiceAvailable(true);
  router.push.mockClear();
});

const SECTOR_ID = "sector-manutencao";
const CONFLICT_FIELD_MESSAGE = "A outra pessoa também alterou este campo. Confira antes de salvar.";

function fields() {
  return renderer.root.findByType(SectorDataFields).props;
}

/** Outra pessoa salva o setor depois que a tela o carregou. */
async function saveAsAnotherPerson(changes) {
  const { sector, etag } = await sectorsService.getSector(SECTOR_ID);
  await sectorsService.updateSector(
    SECTOR_ID,
    { name: sector.name, type: sector.type, ...changes },
    { etag, roles: ["admin"] },
  );
}

function otherTypes(current) {
  return fields()
    .typeOptions.map((option) => option.value)
    .filter((value) => value !== current);
}

/** Abre a edição, a outra pessoa muda o tipo e quem edita tenta salvar o nome. */
async function conflict({ otherChanges, ownChanges = { name: "Manutenção predial" } } = {}) {
  await render(EditSectorScreen, { params: { id: SECTOR_ID } });
  const original = fields().values;
  const [firstType, secondType] = otherTypes(original.type);
  const changes = otherChanges ?? [{ type: firstType }];
  for (const change of changes) {
    await saveAsAnotherPerson(change);
  }
  for (const [field, value] of Object.entries(ownChanges)) {
    await act(async () => {
      fields().onChange(field, value);
    });
  }
  await pressButton("Salvar alterações");
  if (dialogTitle() === "Antes de confirmar") await pressDialogButton("Confirmar mesmo assim");
  return { original, firstType, secondType };
}

function openDialog() {
  return renderer.root.findByType(AppModal).props;
}

describe("\"Ver alterações\" no conflito de edição do setor (SPEC-012, história 4)", () => {
  it("mostra o campo que a outra pessoa mudou, com o valor de quando abriu e o atual (cenário 4.1; HIST 12.22)", async () => {
    await conflict();
    expect(dialogTitle()).toBe("Edição em conflito");

    await pressDialogButton("Ver alterações");

    expect(dialogTitle()).toBe("Ver alterações");
    expect(openDialog().description).toContain("Tipo:");
  });

  it("depois de várias edições, compara a versão aberta com a atual (cenário 4.2)", async () => {
    await render(EditSectorScreen, { params: { id: SECTOR_ID } });
    const original = fields().values;
    const options = fields().typeOptions;
    const label = (value) => options.find((option) => option.value === value).label;
    const [firstType, secondType] = otherTypes(original.type);
    await saveAsAnotherPerson({ type: firstType });
    await saveAsAnotherPerson({ type: secondType });
    await act(async () => {
      fields().onChange("name", "Manutenção predial");
    });
    await pressButton("Salvar alterações");
    if (dialogTitle() === "Antes de confirmar") await pressDialogButton("Confirmar mesmo assim");
    await pressDialogButton("Ver alterações");

    const { description } = openDialog();
    expect(description).toContain(`${label(original.type)} → ${label(secondType)}`);
    expect(description).not.toContain(label(firstType) + " →");
  });

  it("não mostra quem alterou nem quando, não exige a permissão do histórico e não o consulta (cenário 4.2)", async () => {
    jest
      .spyOn(permissionsService, "getUserPermissions")
      .mockResolvedValue([
        permissionsService.PERMISSIONS.SECTORS_READ,
        permissionsService.PERMISSIONS.SECTORS_UPDATE,
      ]);
    const history = jest.spyOn(historyService, "listSectorHistory");
    await conflict();
    await pressDialogButton("Ver alterações");

    const { title, description } = openDialog();
    expect(title).toBe("Ver alterações");
    expect(description).not.toMatch(/alterado por|\bpor\b|\d{2}\/\d{2}\/\d{4}/i);
    expect(history).not.toHaveBeenCalled();
  });

  it("sem conseguir ler a versão atual, mostra o erro do HIST 12.23, mantém o que foi digitado e tenta de novo (cenário 4.1)", async () => {
    await render(EditSectorScreen, { params: { id: SECTOR_ID } });
    const original = fields().values;
    const [otherType] = otherTypes(original.type);
    await saveAsAnotherPerson({ type: otherType });
    await act(async () => {
      fields().onChange("name", "Manutenção predial");
    });
    const read = jest
      .spyOn(sectorsService, "getSector")
      .mockRejectedValueOnce(Object.assign(new Error("sem rede"), { code: "NETWORK_ERROR" }))
      .mockRejectedValueOnce(Object.assign(new Error("sem rede"), { code: "NETWORK_ERROR" }));
    await pressButton("Salvar alterações");
    if (dialogTitle() === "Antes de confirmar") await pressDialogButton("Confirmar mesmo assim");

    expect(fields().values.name).toBe("Manutenção predial");
    await pressDialogButton("Ver alterações");
    expect(dialogTitle()).toBe("Não foi possível carregar a versão atual");
    expect(openDialog().description).toBe("Confira sua internet e tente novamente.");
    expect(fields().values.name).toBe("Manutenção predial");

    await pressDialogButton("Tentar novamente");

    expect(read).toHaveBeenCalledTimes(3);
    expect(dialogTitle()).toBe("Ver alterações");
    expect(openDialog().description).toContain("Tipo:");
  });

  it("\"Descartar minhas alterações\" pede confirmação; \"Voltar\" volta a \"Ver alterações\" (cenário 4.3; HIST 12.24)", async () => {
    await conflict();
    await pressDialogButton("Ver alterações");
    await pressDialogButton("Descartar minhas alterações");

    expect(dialogTitle()).toBe("Descartar suas alterações?");
    expect(openDialog().primaryAction.label).toBe("Sim, descartar");

    await pressDialogButton("Voltar");
    expect(dialogTitle()).toBe("Ver alterações");
  });

  it("confirmado o descarte, o formulário mostra a versão atual e o que foi digitado sai (cenário 4.3)", async () => {
    const { original, firstType } = await conflict();
    await pressDialogButton("Ver alterações");
    await pressDialogButton("Descartar minhas alterações");
    await pressDialogButton("Sim, descartar");

    expect(fields().values).toEqual(
      expect.objectContaining({ name: original.name, type: firstType }),
    );
    expect(fields().errors).toEqual({});
  });

  it("ao revisar, o campo que os dois mudaram fica com o valor de quem edita, com o aviso, e o envio usa o ETag atual (cenário 4.4; HIST 12.25)", async () => {
    await render(EditSectorScreen, { params: { id: SECTOR_ID } });
    const original = fields().values;
    const [otherType, mineType] = otherTypes(original.type);
    await saveAsAnotherPerson({ type: otherType });
    await act(async () => {
      fields().onChange("type", mineType);
    });
    const update = jest.spyOn(sectorsService, "updateSector");
    await pressButton("Salvar alterações");
    if (dialogTitle() === "Antes de confirmar") await pressDialogButton("Confirmar mesmo assim");
    await pressDialogButton("Ver alterações");
    await pressDialogButton("Revisar sobre a versão atual");

    expect(fields().values.type).toBe(mineType);
    expect(fields().errors).toEqual({ type: CONFLICT_FIELD_MESSAGE });

    const { etag: currentEtag } = await sectorsService.getSector(SECTOR_ID);
    await pressButton("Salvar alterações");
    if (dialogTitle() === "Antes de confirmar") await pressDialogButton("Confirmar mesmo assim");

    const last = update.mock.calls[update.mock.calls.length - 1];
    expect(last[1]).toEqual(expect.objectContaining({ type: mineType }));
    expect(last[2]).toEqual(expect.objectContaining({ etag: currentEtag }));
  });
});
