// A URL de leitura da foto vale 15 minutos e não é guardada além disso
// (ADR-015, TASK-ORG-006): as imagens de `photoUrl` não usam o cache do
// `expo-image`.
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const PropertyDetails = require("@/features/properties/components/PropertyDetails").default;
const PhotoField = require("@/components/ui/PhotoField").default;
const { PHOTO_FIELD_MODES } = require("@/components/ui/PhotoField");
const {
  PROPERTY_PHOTO_CACHE_POLICY,
} = require("@/features/properties/property-images");

const PHOTO_URL = "https://arquivos.sura.test/foto.jpg?X-Amz-Expires=900";

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer;
}

function imagesOf(renderer) {
  return renderer.root.findAll((node) => node.type === "ExpoImage");
}

describe("cache da foto da propriedade", () => {
  it("não guarda a imagem nem a URL", () => {
    expect(PROPERTY_PHOTO_CACHE_POLICY).toBe("none");
  });

  it("o detalhe mostra a `photoUrl` sem cache", () => {
    const renderer = render(
      React.createElement(PropertyDetails, {
        property: {
          id: "property-1",
          name: "Sede Curitiba",
          type: "headquarters",
          status: "active",
          document: "46905193000120",
          photoFileId: "file-1",
          photoUrl: PHOTO_URL,
          sectors: [],
          history: [],
        },
      }),
    );
    const [image] = imagesOf(renderer);

    expect(image.props.source).toEqual({ uri: PHOTO_URL });
    expect(image.props.cachePolicy).toBe("none");
  });

  it("a edição repassa a política ao campo da foto", () => {
    const renderer = render(
      React.createElement(PhotoField, {
        mode: PHOTO_FIELD_MODES.EDIT,
        onPick: () => {},
        photo: {
          source: { uri: PHOTO_URL },
          cachePolicy: PROPERTY_PHOTO_CACHE_POLICY,
          isCurrent: true,
        },
      }),
    );
    const [image] = imagesOf(renderer);

    expect(image.props.cachePolicy).toBe("none");
  });
});
