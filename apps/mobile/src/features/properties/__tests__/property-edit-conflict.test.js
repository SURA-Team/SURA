// Conflito na edição da propriedade (SPEC-012, T063; história 4, cenários 4.1,
// 4.2 e 4.3; HIST 12.22 a 12.25), sobre o mock de cliente: outra pessoa salva
// pelo mesmo serviço, e o envio cai no 412.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: {} };
const mockBackHandlers = [];

jest.mock("expo-router", () => ({
  router: {
    push: jest.fn(),
    replace: jest.fn(),
    back: jest.fn(),
    dismissTo: jest.fn(),
    canGoBack: () => true,
  },
  useFocusEffect: () => {},
  useLocalSearchParams: () => mockSession.params,
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
// O voltar do Android: vale o último registrado, como no `BackHandler`.
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  require("react").useEffect(() => {
    mockBackHandlers.push(handler);
    return () => {
      mockBackHandlers.splice(mockBackHandlers.indexOf(handler), 1);
    };
  }, [handler]);
});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const { default: Button, BUTTON_STYLES } = require("@/components/ui/Button");
const PageHeading = require("@/components/ui/PageHeading").default;
const SelectField = require("@/components/ui/SelectField").default;
const TextField = require("@/components/ui/TextField").default;
const { ApiRequestError } = require("@/services/http/errors");
const historyService = require("@/services/history/history-service");
const permissionsService = require("@/services/permissions/permissions-service");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const propertiesService = require("@/services/properties/properties-service");
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;
const {
  REVISION_MARKS,
  buildRevision,
  getRevisionMarks,
  toPropertyFormValues,
} = require("../property-form-model");

const CURRENT_HINT = "Valor atual, alterado por outra pessoa.";
const KEPT_HINT = "Sua alteração foi mantida.";
const LOAD_FAILURE = "Não foi possível carregar a versão atual";
const actual = {
  getProperty: propertiesService.getProperty,
  updateProperty: propertiesService.updateProperty,
};
const property = MOCK_PROPERTIES.find((item) => item.status === "active");

let renderer;
let updateProperty;

async function render() {
  mockSession.params = { id: property.id };
  await act(async () => {
    renderer = create(React.createElement(EditPropertyScreen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => node.type === "Text" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function field(label) {
  return renderer.root.find((node) => node.type === TextField && node.props.label === label).props;
}

async function type(label, value) {
  await act(async () => {
    field(label).onChangeText(value);
  });
}

/** O campo "O que editar", ausente durante a revisão do conflito. */
function sectionSelects() {
  return renderer.root
    .findAllByType(SelectField)
    .filter((select) => select.props.label === "O que editar");
}

async function openSection(key) {
  await act(async () => {
    sectionSelects()[0].props.onChange(key);
  });
}

async function press(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

function dialog() {
  return renderer.root.findAllByType(AppModal).find((modal) => modal.props.visible)?.props;
}

/** Toca no botão do pop-up: o `AppModal` espera a ação e fecha. */
async function pressDialog(action) {
  const modal = renderer.root.findAllByType(AppModal).find((node) => node.props.visible);
  const button = modal.find(
    (node) => node.type === Button && node.props.label === modal.props[action].label,
  );
  await act(async () => {
    await button.props.onPress();
  });
}

/** Outra pessoa salva a propriedade, com a versão vigente. */
async function saveAsAnotherPerson(changes) {
  const { property: current, etag } = await actual.getProperty(property.id);
  await actual.updateProperty(
    property.id,
    {
      name: current.name,
      document: current.document,
      zipCode: current.zipCode,
      stateCode: current.stateCode,
      city: current.city,
      addressLine: current.addressLine,
      managers: current.managers.map(({ id, primary }) => ({ id, primary })),
      phone: current.phone,
      email: current.email,
      notes: current.notes,
      photoFileId: current.photoFileId,
      photoDescription: current.photoDescription,
      ...changes,
    },
    { etag, roles: ["admin"] },
  );
}

/** Abre Contato, digita as Observações e cai no conflito com o telefone mudado. */
async function runIntoConflict() {
  await render();
  await openSection("contact");
  await saveAsAnotherPerson({ phone: "4133330200" });
  await type("Observações", "Reformada em 2026.");
  await press("Salvar alterações");
}

beforeEach(() => {
  updateProperty = jest.spyOn(propertiesService, "updateProperty");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  mockBackHandlers.length = 0;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetPropertiesMock();
});

describe("\"Ver alterações\" (cenários 4.1 e 4.2; HIST 12.22)", () => {
  it("compara a versão aberta com a atual, campo por campo", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");

    expect(dialog()).toBeUndefined();
    const shown = texts();
    expect(shown).toEqual(
      expect.arrayContaining([
        "Ver alterações",
        "Campos que outra pessoa mudou depois que você abriu a edição.",
        "Telefone de contato",
        "Quando você abriu",
        "(41) 99999-0001",
        "Versão atual",
        "(41) 3333-0200",
        "Escolha como continuar. Suas mudanças ainda não foram salvas.",
      ]),
    );
    // Só o que a outra pessoa mudou, e não o que foi digitado aqui.
    expect(shown.filter((text) => text === "Versão atual")).toHaveLength(1);
    expect(shown).not.toContain("Reformada em 2026.");
  });

  it("depois de várias edições, mostra a diferença até a versão atual", async () => {
    await render();
    await saveAsAnotherPerson({ phone: "4133330100" });
    await saveAsAnotherPerson({ phone: "4133330200", email: "curitiba@redeandrade.com.br" });
    await saveAsAnotherPerson({ phone: "4133330300" });
    await type("Nome da propriedade", "Nome meu");
    await press("Salvar alterações");
    await pressDialog("primaryAction");

    const shown = texts();
    expect(shown).toEqual(
      expect.arrayContaining([
        "(41) 99999-0001",
        "(41) 3333-0300",
        "ana.prado@redeandrade.com.br",
        "curitiba@redeandrade.com.br",
      ]),
    );
    expect(shown).not.toContain("(41) 3333-0100");
    expect(shown).not.toContain("(41) 3333-0200");
  });

  it("não mostra quem alterou nem quando, não exige a permissão de histórico e não o consulta", async () => {
    const { PERMISSIONS } = permissionsService;
    const permissions = [PERMISSIONS.PROPERTIES_READ, PERMISSIONS.PROPERTIES_UPDATE];
    jest.spyOn(permissionsService, "getUserPermissions").mockResolvedValue(permissions);
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue(permissions.map((code) => ({ code })));
    const listHistory = jest.spyOn(historyService, "listPropertyHistory");

    await runIntoConflict();
    await pressDialog("primaryAction");

    const shown = texts().join(" ");
    expect(shown).toContain("(41) 3333-0200");
    expect(shown).not.toMatch(/Hoje|Ontem|\d{2}\/\d{2}\/\d{4}|\d{2}:\d{2}|Helena Vasques/);
    expect(listHistory).not.toHaveBeenCalled();
  });

  it.each([
    ["\"Voltar\"", () => renderer.root.findByType(PageHeading).props.onBack()],
    ["o voltar do Android", () => mockBackHandlers[mockBackHandlers.length - 1]()],
  ])("%s retorna à edição com o que foi digitado", async (_name, goBack) => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await act(async () => {
      goBack();
    });

    expect(field("Observações").value).toBe("Reformada em 2026.");
    // A versão atual não entrou: salvar de novo mostra o conflito outra vez.
    expect(field("Telefone de contato").value).toBe("(41) 99999-0001");
    await press("Salvar alterações");
    expect(dialog().title).toBe("Outra pessoa salvou antes de você");
  });
});

describe("pop-up do conflito (PROP 05.39)", () => {
  it("fechar o pop-up mantém o que foi digitado e não reenvia", async () => {
    await runIntoConflict();
    await act(async () => {
      dialog().onRequestClose();
    });

    expect(field("Observações").value).toBe("Reformada em 2026.");
    expect(updateProperty).toHaveBeenCalledTimes(1);
  });

  it("\"Carregar a versão mais nova\" recomeça o formulário a partir dela", async () => {
    await runIntoConflict();
    await pressDialog("secondaryAction");

    expect(dialog()).toBeUndefined();
    expect(field("Telefone de contato").value).toBe("(41) 3333-0200");
    expect(field("Telefone de contato").hint).toBeUndefined();
    expect(field("Observações").value).toBe("");
  });
});

describe("erro ao carregar a versão atual (cenário 4.1; HIST 12.23)", () => {
  function failNextRead() {
    return jest
      .spyOn(propertiesService, "getProperty")
      .mockRejectedValueOnce(new ApiRequestError("Sem conexão", { status: 0, code: "NETWORK_ERROR" }));
  }

  it.each([["primaryAction"], ["secondaryAction"]])(
    "a falha em %s mostra o erro, e a nova tentativa abre a comparação",
    async (action) => {
      await runIntoConflict();
      failNextRead();
      await pressDialog(action);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Ver alterações",
          LOAD_FAILURE,
          "Confira sua internet e tente novamente.",
          "Tentar novamente",
          "Descartar minhas alterações",
        ]),
      );
      expect(texts()).not.toContain("Revisar com a versão mais nova");

      await press("Tentar novamente");

      expect(texts()).not.toContain(LOAD_FAILURE);
      expect(texts()).toContain("(41) 3333-0200");

      await press("Revisar com a versão mais nova");
      expect(field("Observações").value).toBe("Reformada em 2026.");
    },
  );

  it("a nova tentativa que falha mantém o erro, e voltar não perde o digitado", async () => {
    await runIntoConflict();
    failNextRead();
    await pressDialog("primaryAction");
    propertiesService.getProperty.mockRejectedValueOnce(
      new ApiRequestError("indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await press("Tentar novamente");

    expect(texts()).toContain(LOAD_FAILURE);

    await act(async () => {
      renderer.root.findByType(PageHeading).props.onBack();
    });
    expect(field("Observações").value).toBe("Reformada em 2026.");
  });

  it("voltar durante a nova tentativa fica na edição, com o digitado", async () => {
    await runIntoConflict();
    failNextRead();
    await pressDialog("primaryAction");

    let finish;
    propertiesService.getProperty.mockImplementationOnce(
      () => new Promise((resolve) => { finish = resolve; }),
    );
    await act(async () => {
      renderer.root
        .find((node) => node.type === Button && node.props.label === "Tentar novamente")
        .props.onPress();
    });
    expect(texts()).toContain("Carregando a propriedade…");
    expect(texts()).not.toContain(LOAD_FAILURE);

    await act(async () => {
      renderer.root.findByType(PageHeading).props.onBack();
    });
    const latest = await actual.getProperty(property.id);
    await act(async () => finish(latest));

    expect(texts()).not.toContain("Ver alterações");
    expect(field("Observações").value).toBe("Reformada em 2026.");
  });

  it("a propriedade que não existe mais mostra o estado de não encontrada", async () => {
    await runIntoConflict();
    jest
      .spyOn(propertiesService, "getProperty")
      .mockRejectedValueOnce(
        new ApiRequestError("Não encontrada", { status: 404, code: "PROPERTY_NOT_FOUND" }),
      );
    await pressDialog("primaryAction");

    expect(texts()).toContain("Propriedade não encontrada");
  });
});

describe("descartar (cenário 4.3; HIST 12.24)", () => {
  it("pede confirmação; \"Voltar\" mantém a comparação", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await press("Descartar minhas alterações");

    expect(dialog()).toEqual(
      expect.objectContaining({
        title: "Descartar suas alterações?",
        description:
          "A edição será fechada e você verá a versão atual da propriedade. O que você mudou será perdido.",
        variant: "frame",
      }),
    );
    expect(dialog().primaryAction).toEqual(
      expect.objectContaining({ label: "Sim, descartar", buttonStyle: BUTTON_STYLES.DANGER }),
    );
    expect(dialog().secondaryAction.label).toBe("Voltar");

    await pressDialog("secondaryAction");
    expect(router.back).not.toHaveBeenCalled();
    expect(texts()).toContain("(41) 3333-0200");
  });

  it("confirmar fecha a edição sem enviar nada", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await press("Descartar minhas alterações");
    await pressDialog("primaryAction");

    expect(router.back).toHaveBeenCalledTimes(1);
    expect(updateProperty).toHaveBeenCalledTimes(1);
    const { property: saved } = await actual.getProperty(property.id);
    expect(saved.phone).toBe("4133330200");
    expect(saved.notes).toBeFalsy();
  });
});

describe("revisar sobre a versão atual (cenário 4.3; HIST 12.25)", () => {
  it("destaca os campos, sem resumo, seletor nem rodapé, e envia com o `ETag` atual", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await press("Revisar com a versão mais nova");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Revise antes de salvar",
        "Carregamos a versão mais nova e mantivemos as suas outras mudanças. Revise e salve de novo.",
      ]),
    );
    expect(sectionSelects()).toHaveLength(0);
    expect(texts()).not.toContain("As mudanças ficam no histórico da propriedade.");
    expect(field("Telefone de contato")).toEqual(
      expect.objectContaining({ value: "(41) 3333-0200", hint: CURRENT_HINT }),
    );
    expect(field("Observações")).toEqual(
      expect.objectContaining({ value: "Reformada em 2026.", hint: KEPT_HINT, hintTone: "kept" }),
    );
    expect(field("E-mail").hint).toBeUndefined();

    const { etag: currentEtag } = await actual.getProperty(property.id);
    await press("Salvar alterações");

    const [, input, { etag }] = updateProperty.mock.calls[1];
    expect(etag).toBe(currentEtag);
    expect(input).toEqual(
      expect.objectContaining({ phone: "4133330200", notes: "Reformada em 2026." }),
    );
    // Salvo, a edição volta ao normal.
    expect(texts()).toContain("Alterações salvas. O histórico da propriedade foi atualizado.");
    expect(texts()).not.toContain("Revise antes de salvar");
    expect(sectionSelects()).toHaveLength(1);
    expect(field("Observações").hint).toBeUndefined();
  });

  it("o campo mexido durante a revisão perde o destaque", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await press("Revisar com a versão mais nova");
    await type("Telefone de contato", "41988887777");

    expect(field("Telefone de contato").hint).toBeUndefined();
    expect(field("Observações").hint).toBe(KEPT_HINT);
  });

  it("sem nada a salvar, a revisão acaba e o seletor de seção volta", async () => {
    await render();
    await openSection("contact");
    await saveAsAnotherPerson({ phone: "4133330200" });
    await type("Telefone de contato", "4133330200");
    await press("Salvar alterações");
    await pressDialog("primaryAction");
    await press("Revisar com a versão mais nova");

    expect(texts()).not.toContain("Revise antes de salvar");
    expect(sectionSelects()).toHaveLength(1);
    expect(field("Telefone de contato").value).toBe("(41) 3333-0200");
  });

  it("um segundo 412 na revisão não perde o que foi digitado e compara com a versão revisada", async () => {
    await runIntoConflict();
    await pressDialog("primaryAction");
    await press("Revisar com a versão mais nova");
    await type("Observações", "Reformada em 2026, com elevador.");
    await saveAsAnotherPerson({ email: "curitiba@redeandrade.com.br" });
    await press("Salvar alterações");

    expect(dialog().title).toBe("Outra pessoa salvou antes de você");
    expect(field("Observações").value).toBe("Reformada em 2026, com elevador.");

    await pressDialog("primaryAction");
    // O telefone já tinha sido revisto: só o e-mail mudou desde então.
    expect(texts()).toContain("curitiba@redeandrade.com.br");
    expect(texts()).not.toContain("(41) 3333-0200");

    await press("Revisar com a versão mais nova");
    expect(field("E-mail")).toEqual(
      expect.objectContaining({ value: "curitiba@redeandrade.com.br", hint: CURRENT_HINT }),
    );
    expect(field("Telefone de contato").value).toBe("(41) 3333-0200");
    expect(field("Observações")).toEqual(
      expect.objectContaining({ value: "Reformada em 2026, com elevador.", hint: KEPT_HINT }),
    );

    await press("Salvar alterações");
    const { property: saved } = await actual.getProperty(property.id);
    expect(saved).toEqual(
      expect.objectContaining({
        phone: "4133330200",
        email: "curitiba@redeandrade.com.br",
        notes: "Reformada em 2026, com elevador.",
      }),
    );
  });
});

describe("buildRevision", () => {
  const opened = toPropertyFormValues(property);

  it("o campo mudado pelas duas pessoas fica com o de quem edita, destacado (SPEC-005, D10)", () => {
    const revision = buildRevision(
      opened,
      { ...opened, name: "Nome da outra pessoa" },
      { ...opened, name: "Nome meu" },
    );

    expect(revision.values.name).toBe("Nome meu");
    expect(revision.marks).toEqual({ name: REVISION_MARKS.KEPT });
  });

  it("a mesma mudança nas duas pessoas aparece como valor atual", () => {
    const changed = { ...opened, name: "Nome igual" };

    expect(buildRevision(opened, changed, changed).marks).toEqual({ name: REVISION_MARKS.CURRENT });
  });

  it("a propriedade inativada enquanto isso fica sem os responsáveis do rascunho (RN-ORG-21)", () => {
    const managers = [{ id: "u1", name: "Ana", primary: true }];
    const revision = buildRevision(
      { ...opened, managers: [] },
      { ...opened, managers: [], status: "inactive" },
      { ...opened, managers, notes: "Minha observação" },
    );

    expect(revision.values).toMatchObject({ managers: [], notes: "Minha observação" });
    expect(revision.marks.managers).toBeUndefined();
    expect(revision.marks.notes).toBe(REVISION_MARKS.KEPT);
  });

  it("a URL nova da mesma foto não conta como mudança", () => {
    const photo = { fileId: "file-1", uri: "https://exemplo/1" };
    const revision = buildRevision(
      { ...opened, photo },
      { ...opened, photo: { ...photo, uri: "https://exemplo/2" } },
      { ...opened, photo },
    );

    expect(revision.marks).toEqual({});
  });

  it("os responsáveis são comparados por quem são e por quem é o principal", () => {
    const managers = [{ id: "u1", name: "Ana", primary: true }];
    const revision = buildRevision(
      { ...opened, managers },
      { ...opened, managers: [...managers, { id: "u2", name: "Bia", primary: false }] },
      { ...opened, managers },
    );

    expect(revision.marks).toEqual({ managers: REVISION_MARKS.CURRENT });
    expect(getRevisionMarks(revision, revision.values)).toEqual(revision.marks);
    expect(getRevisionMarks(null, opened)).toEqual({});
  });
});
