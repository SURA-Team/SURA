// Falha no envio da foto nova da propriedade (AJUSTE-036; PROP 05.45): a foto
// anterior continua, na edição e no cadastro, e só sai quando a pessoa pede.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
  useLocalSearchParams: () => mockSession.params,
}));
// Cada imagem que o `expo-image` teria de carregar: sem cache, montar de novo ou
// trocar a fonte baixa outra vez.
const mockLoadedImages = [];
// Cada peça nova na tela: vazia até a foto carregar.
let mockMountedImages = 0;
jest.mock("expo-image", () => ({
  Image: function MockImage({ source }) {
    const { useEffect } = require("react");
    const key = JSON.stringify(source);
    useEffect(() => {
      mockLoadedImages.push(key);
    }, [key]);
    useEffect(() => {
      mockMountedImages += 1;
    }, []);
    return null;
  },
}));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useReducedMotion", () => () => true);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/files/files-service", () => ({
  ...jest.requireActual("@/services/files/files-service"),
  uploadImage: jest.fn(),
}));
jest.mock("@/services/properties/properties-service", () => {
  const actual = jest.requireActual("@/services/properties/properties-service");
  return { ...actual, updateProperty: jest.fn(actual.updateProperty) };
});

const { Image } = require("expo-image");
const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const ImagePickerSheet = require("@/components/ui/ImagePickerSheet").default;
const InlineNotice = require("@/components/ui/InlineNotice").default;
const PhotoField = require("@/components/ui/PhotoField").default;
const SelectField = require("@/components/ui/SelectField").default;
const TextField = require("@/components/ui/TextField").default;
const { uploadImage } = require("@/services/files/files-service");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");
const { updateProperty } = require("@/services/properties/properties-service");
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;
const PropertyForm = require("../components/PropertyForm").default;
const PropertyPhotoStep = require("../components/PropertyPhotoStep").default;
const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");

const PROPERTY = MOCK_PROPERTIES.find((item) => item.status === "active" && item.photoFileId);
const ERROR_TITLE = "Não foi possível enviar a foto";
const ERROR_MESSAGE = "Não foi possível enviar a foto. Tente novamente.";
const SAVED_MESSAGE = "Alterações salvas. O histórico da propriedade foi atualizado.";

let renderer;
// Cada envio fica parado até o teste dizer se ele deu certo ou falhou.
let uploads;

beforeEach(() => {
  uploads = [];
  mockLoadedImages.length = 0;
  mockMountedImages = 0;
  uploadImage.mockImplementation(
    () => new Promise((resolve, reject) => uploads.push({ resolve, reject })),
  );
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
});

async function render(element) {
  await act(async () => {
    renderer = create(element);
  });
}

const asset = (name) => ({
  uri: `file:///${name}.jpg`,
  fileName: `${name}.jpg`,
  fileSize: 2048,
  mimeType: "image/jpeg",
});

const sheet = () => renderer.root.findByType(ImagePickerSheet).props;

async function pick(name, onPick = sheet().onPick) {
  await act(async () => {
    onPick(asset(name));
  });
}

async function succeed(index, fileId) {
  await act(async () => {
    uploads[index].resolve({ fileId });
  });
}

async function fail(index) {
  await act(async () => {
    uploads[index].reject(new Error("queda no meio do envio"));
  });
}

const photoField = () => renderer.root.findByType(PhotoField).props;
const notices = () =>
  renderer.root.findAllByType(InlineNotice).map(({ props }) => [props.title, props.message]);

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.find((node) => node.type === Button && node.props.label === label).props;
}

async function press(label) {
  await act(async () => {
    await button(label).onPress();
  });
}

function descriptionField() {
  return renderer.root.findAll(
    (node) => node.type === TextField && node.props.label === "Descrição da foto",
  )[0]?.props;
}

describe("edição: a foto nova não foi enviada (PROP 05.45)", () => {
  async function openSection(key) {
    await act(async () => {
      renderer.root
        .findAllByType(SelectField)
        .find((select) => select.props.label === "O que editar")
        .props.onChange(key);
    });
  }

  async function confirmModal() {
    await act(async () => {
      renderer.root
        .findAllByType(AppModal)
        .find((modal) => modal.props.visible)
        .props.primaryAction.onPress();
    });
  }

  beforeEach(async () => {
    mockSession.params = { id: PROPERTY.id };
    await render(React.createElement(EditPropertyScreen));
    await openSection("photo");
  });

  it("a foto anterior e a descrição continuam na tela, com o aviso do erro", async () => {
    const before = photoField().photo;

    await pick("nova");
    expect(photoField()).toMatchObject({ isUploading: true, photo: { name: "nova.jpg" } });
    await fail(0);

    expect(photoField()).toMatchObject({ isUploading: false, photo: before });
    expect(descriptionField().value).toBe(PROPERTY.photoDescription);
    expect(notices()).toEqual([[ERROR_TITLE, ERROR_MESSAGE]]);
    const shown = texts();
    const order = [ERROR_TITLE, "Foto atual", "Substituir foto", "Remover foto"].map((text) =>
      shown.indexOf(text),
    );
    expect(order).toEqual([...order].sort((a, b) => a - b));
    expect(order).not.toContain(-1);
    expect(shown).not.toContain("Escolher outra foto");
    // Nada mudou: não há o que salvar.
    expect(button("Salvar alterações").disabled).toBe(true);
  });

  it("sem internet, a foto atual volta sem ser baixada de novo", async () => {
    const [saved] = mockLoadedImages;

    await pick("nova");
    await fail(0);

    expect(mockLoadedImages).toEqual([saved, JSON.stringify({ uri: "file:///nova.jpg" })]);
    const images = renderer.root.findByType(PhotoField).findAllByType(Image);
    expect(images.map(({ props }) => JSON.stringify(props.source))).toEqual([saved]);
    expect(images[0].props).toMatchObject({
      accessible: true,
      accessibilityLabel: PROPERTY.photoDescription,
    });
  });

  // A foto gravada volta com uma URL nova a cada leitura, ou sem URL, se o Serviço de
  // Arquivos ainda está verificando o arquivo.
  it.each([
    ["com uma URL nova", "https://arquivos.sura.test/nova.jpg?assinatura=1"],
    ["sem URL, com o arquivo em verificação", undefined],
  ])("ao salvar, a foto enviada continua na tela: a resposta vem %s", async (_, photoUrl) => {
    const [saved] = mockLoadedImages;
    const loaded = [saved, JSON.stringify({ uri: "file:///nova.jpg" })];
    updateProperty.mockResolvedValueOnce({
      etag: '"2"',
      property: { ...PROPERTY, photoFileId: "file-nova", photoUrl },
    });

    await pick("nova");
    await succeed(0, "file-nova");
    await press("Salvar alterações");

    expect(photoField().photo).toMatchObject({
      isCurrent: true,
      source: { uri: "file:///nova.jpg" },
    });
    expect(texts()).toContain("Foto atual");
    // Nenhuma foto saiu da tela para carregar de novo, nem no fim do envio nem ao salvar.
    expect(mockLoadedImages).toEqual(loaded);

    // Nada ficou por salvar.
    expect(button("Salvar alterações").disabled).toBe(true);

    // A próxima troca parte dela, que volta se o envio falhar.
    await pick("outra");
    await fail(1);
    expect(mockLoadedImages).toEqual([...loaded, JSON.stringify({ uri: "file:///outra.jpg" })]);
    expect(photoField().photo.source).toEqual({ uri: "file:///nova.jpg" });
  });

  it("salvar só a descrição não carrega a foto de novo, mesmo com a URL nova", async () => {
    const before = photoField().photo.source;
    updateProperty.mockResolvedValueOnce({
      etag: '"2"',
      property: {
        ...PROPERTY,
        photoDescription: "Fachada vista da rua",
        photoUrl: "https://arquivos.sura.test/atual.jpg?assinatura=2",
      },
    });

    await act(async () => {
      descriptionField().onChangeText("Fachada vista da rua");
    });
    await press("Salvar alterações");

    expect(descriptionField().value).toBe("Fachada vista da rua");
    expect(photoField().photo.source).toEqual(before);
    expect(mockLoadedImages).toHaveLength(1);
  });

  it("a foto descartada por um conflito de versão sai da tela na hora", async () => {
    const [saved] = mockLoadedImages;
    updateProperty.mockRejectedValueOnce(
      new ApiRequestError("Conflito", { status: 412, code: "PRECONDITION_FAILED" }),
    );

    await pick("descartada");
    await succeed(0, "file-descartada");
    await press("Salvar alterações");
    // "Carregar a versão mais nova"
    await act(async () => {
      await renderer.root
        .findAllByType(AppModal)
        .find((modal) => modal.props.visible)
        .props.secondaryAction.onPress();
    });

    expect(texts()).toContain("Foto atual");
    const images = renderer.root.findByType(PhotoField).findAllByType(Image);
    expect(images.map(({ props }) => JSON.stringify(props.source))).toEqual([saved]);
    // Peça nova: na mesma, a descartada ficaria à vista até a gravada carregar.
    expect(mockMountedImages).toBe(3);
  });

  it("durante o envio, só a foto nova aparece e é lida", async () => {
    await pick("nova");

    const [previous, current] = renderer.root
      .findByType(PhotoField)
      .findAllByType(Image)
      .map(({ props }) => props);
    expect(StyleSheet.flatten(previous.style).opacity).toBe(0);
    expect(previous.accessible).toBe(false);
    expect(previous.accessibilityLabel).toBeUndefined();
    expect(StyleSheet.flatten(current.style).opacity).toBeUndefined();
    expect(current).toMatchObject({ accessible: true, source: { uri: "file:///nova.jpg" } });
  });

  it("a foto recusada antes do envio, por tamanho, também não tira a atual da tela", async () => {
    await act(async () => {
      sheet().onPick({ ...asset("grande"), fileSize: 11 * 1024 * 1024 });
    });

    expect(uploadImage).not.toHaveBeenCalled();
    expect(notices()).toEqual([
      [ERROR_TITLE, "O arquivo tem mais de 10 MB. Escolha outra foto."],
    ]);
    expect(texts()).toEqual(expect.arrayContaining(["Foto atual", "Substituir foto"]));
  });

  it("remover continua pedindo confirmação, e a foto removida não volta com a falha de outra", async () => {
    await pick("nova");
    await fail(0);
    await press("Remover foto");
    expect(photoField().photo).not.toBeNull();
    await confirmModal();

    expect(photoField()).toMatchObject({ photo: null, error: null });
    expect(descriptionField()).toBeUndefined();

    await pick("outra");
    await fail(1);

    expect(photoField()).toMatchObject({ photo: null, error: { title: ERROR_TITLE } });
    expect(texts()).toContain("Escolher outra foto");
  });

  it("quem descarta a seção durante o envio volta e encontra a foto gravada", async () => {
    const saved = photoField().photo;

    await pick("enviada");
    await succeed(0, "file-enviada");
    await pick("em-envio");
    await openSection("general");
    await confirmModal();
    await openSection("photo");
    expect(photoField().photo).toEqual(saved);

    await fail(1);

    expect(photoField()).toMatchObject({ photo: saved, isUploading: false });
  });

  // Os dois últimos gravam no mock, que não é reiniciado entre os testes.
  it("salvar depois da falha mantém a foto que a propriedade já tinha, e o aviso da falha sai", async () => {
    await pick("nova");
    await fail(0);
    await act(async () => {
      descriptionField().onChangeText("Fachada vista da rua");
    });
    await press("Salvar alterações");

    expect(updateProperty).toHaveBeenCalledTimes(1);
    expect(updateProperty.mock.calls[0][1]).toMatchObject({
      photoFileId: PROPERTY.photoFileId,
      photoDescription: "Fachada vista da rua",
    });
    expect(notices()).toEqual([[undefined, SAVED_MESSAGE]]);
    expect(texts()).toContain("Foto atual");
  });

  it("remover a foto, falhar com outra e salvar tira a foto da propriedade", async () => {
    await press("Remover foto");
    await confirmModal();
    await pick("outra");
    await fail(0);
    await press("Salvar alterações");

    expect(updateProperty).toHaveBeenCalledTimes(1);
    expect(updateProperty.mock.calls[0][1]).not.toHaveProperty("photoFileId");
    expect(notices()).toEqual([[undefined, SAVED_MESSAGE]]);
    expect(texts()).toContain("Nenhuma foto adicionada");
  });
});

it("a foto que estava em verificação aparece quando o endereço dela chega", async () => {
  const step = (uri) =>
    React.createElement(PropertyPhotoStep, {
      errors: {},
      isEditing: true,
      onChange: () => {},
      values: { photo: { fileId: "file-1", uri, isCurrent: true }, photoDescription: "" },
    });
  await render(step(null));
  expect(photoField().photo.source).toBeFalsy();

  await act(async () => {
    renderer.update(step("https://arquivos.sura.test/1.jpg"));
  });

  expect(photoField().photo.source).toEqual({ uri: "https://arquivos.sura.test/1.jpg" });
});

describe("cadastro: vale a última foto enviada com sucesso (PROP 05.52)", () => {
  it("com a primeira enviada e a segunda com falha, cadastra com a primeira", async () => {
    const onSubmit = jest.fn();
    await render(
      React.createElement(PropertyForm, {
        onCancel: () => {},
        onSubmit,
        options: {
          types: [{ value: "hotel", label: "Hotel" }],
          states: [{ value: "PR", label: "Paraná" }],
        },
        initialValues: {
          ...INITIAL_PROPERTY_FORM_VALUES,
          name: "Hotel Curitiba",
          type: "hotel",
          document: "10.039.558/0001-34",
          zipCode: "80420-100",
          stateCode: "PR",
          city: "Curitiba",
          street: "Avenida Central",
          managers: [{ id: "manager-ana-prado", name: "Ana Prado", primary: true }],
        },
      }),
    );
    for (const next of ["Continuar: Endereço", "Continuar: Contato", "Continuar: Revisão"]) {
      await press(next);
      // A troca de etapa segura o próximo toque até a animação acabar.
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 100));
      });
    }

    await pick("primeira");
    await succeed(0, "file-primeira");
    await act(async () => {
      descriptionField().onChangeText("Fachada");
    });
    await pick("segunda");
    await fail(1);

    expect(photoField()).toMatchObject({ isUploading: false, photo: { name: "primeira.jpg" } });
    expect(notices()).toEqual([[ERROR_TITLE, ERROR_MESSAGE]]);

    await press("Cadastrar propriedade");

    expect(onSubmit).toHaveBeenCalledTimes(1);
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      photo: { fileId: "file-primeira" },
      photoDescription: "Fachada",
    });
  });
});

describe("a foto que fica depois da falha", () => {
  let form;

  /** O formulário vive acima da peça, que sai da tela ao trocar de etapa. */
  function Form() {
    const [values, setValues] = React.useState({ photo: null, photoDescription: "" });
    const [isPhotoOpen, setIsPhotoOpen] = React.useState(true);
    // Só o teste lê o estado, depois de cada `act`.
    React.useEffect(() => {
      form = { values, setIsPhotoOpen };
    }, [values]);

    return isPhotoOpen
      ? React.createElement(PropertyPhotoStep, {
          errors: {},
          onChange: (fieldOrPatch, value) =>
            setValues((current) => ({
              ...current,
              ...(typeof fieldOrPatch === "string" ? { [fieldOrPatch]: value } : fieldOrPatch),
            })),
          values,
        })
      : null;
  }

  async function setPhotoOpen(isOpen) {
    await act(async () => {
      form.setIsPhotoOpen(isOpen);
    });
  }

  beforeEach(() => render(React.createElement(Form)));

  it("sem foto anterior, volta ao estado sem foto, com o aviso", async () => {
    await pick("a");
    await fail(0);

    expect(form.values.photo).toBeNull();
    expect(photoField().error).toEqual({ title: ERROR_TITLE, message: ERROR_MESSAGE });
    expect(texts()).toContain("Escolher outra foto");
  });

  it("com o envio anterior ainda em andamento, volta à última já enviada, ou a nenhuma", async () => {
    await pick("a");
    await pick("b");
    await fail(1);
    expect(form.values.photo).toBeNull();

    await pick("c");
    await succeed(2, "file-c");
    await pick("d");
    await pick("e");
    await fail(4);

    expect(form.values.photo).toMatchObject({ fileId: "file-c", name: "c.jpg" });
  });

  it("conta a foto que terminou de ser enviada enquanto a pessoa escolhia a outra", async () => {
    await pick("a");
    // A galeria abre com o envio de "a" em andamento e só devolve depois dele.
    const { onPick } = sheet();
    await succeed(0, "file-a");
    await pick("b", onPick);
    await fail(1);

    expect(form.values.photo).toMatchObject({ fileId: "file-a", name: "a.jpg" });
  });

  it("a falha que chega com a etapa fora da tela também devolve a foto", async () => {
    await pick("a");
    await succeed(0, "file-a");
    await pick("b");
    await setPhotoOpen(false);
    await fail(1);
    await setPhotoOpen(true);

    expect(form.values.photo).toMatchObject({ fileId: "file-a", name: "a.jpg" });
    expect(photoField().isUploading).toBe(false);
  });

  it("quem sai e volta durante o envio ainda recupera a foto se a próxima falhar", async () => {
    await pick("a");
    await succeed(0, "file-a");
    await pick("b");
    await setPhotoOpen(false);
    await setPhotoOpen(true);
    await pick("c");
    await fail(2);

    expect(form.values.photo).toMatchObject({ fileId: "file-a", name: "a.jpg" });
  });

  it("escolher de novo a mesma imagem mostra uma só", async () => {
    await pick("a");
    await succeed(0, "file-a");
    await pick("a");

    expect(photoField().isUploading).toBe(true);
    expect(renderer.root.findAllByType(Image).map(({ props }) => props.accessible)).toEqual([true]);
  });

  it("a foto enviada não carrega a anterior junto", async () => {
    await pick("a");
    await succeed(0, "file-a");
    await pick("b");
    await succeed(1, "file-b");

    expect(form.values.photo).toEqual({
      fileId: "file-b",
      uri: "file:///b.jpg",
      name: "b.jpg",
      sizeBytes: 2048,
    });
  });
});
