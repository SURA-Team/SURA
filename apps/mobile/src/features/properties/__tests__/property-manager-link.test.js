// "cargo · propriedade" abaixo do nome de cada responsável e candidato (SPEC-013,
// T085; research D10): na lista do detalhe (PROP 13.07), na lista da edição e do
// cadastro (PROP 13.03 e 13.11) e na folha de busca (PROP 13.02). Só com os
// campos que vieram, sem o separador quando falta um deles.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const PropertyManagersList = require("../components/PropertyManagersList").default;
const PropertyManagersSheet = require("../components/PropertyManagersSheet").default;
const { formatManagerLink } = require("../property-presentation");
const { addPropertyManager } = require("../property-form-model");
const { readPropertyManagers } = require("@/services/properties/property-managers");
const propertiesService = require("@/services/properties/properties-service");

const ANA = {
  id: "user-10",
  name: "Ana Prado",
  primary: true,
  jobTitleName: "Gerente de Hospedagem",
  linkPropertyName: "Hotel Batel",
};
const BRUNO = { id: "user-20", name: "Bruno Lima", primary: false, jobTitleName: "Recepcionista" };
const CAIO = { id: "user-30", name: "Caio Reis", primary: false };

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

function texts() {
  return renderer.root
    .findAll((node) => node.type === "Text" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("formatManagerLink", () => {
  it("junta cargo e propriedade com o separador", () => {
    expect(formatManagerLink(ANA)).toBe("Gerente de Hospedagem · Hotel Batel");
  });

  it("com um só dos campos, mostra só ele, sem o separador", () => {
    expect(formatManagerLink(BRUNO)).toBe("Recepcionista");
    expect(formatManagerLink({ linkPropertyName: "Hotel Batel" })).toBe("Hotel Batel");
  });

  it("sem os dois, não mostra a linha", () => {
    expect(formatManagerLink(CAIO)).toBeNull();
    expect(formatManagerLink(undefined)).toBeNull();
  });
});

describe("lista de responsáveis", () => {
  it("no detalhe, mostra a linha abaixo do nome de quem tem vínculo (PROP 13.07)", () => {
    act(() => {
      renderer = create(React.createElement(PropertyManagersList, { managers: [ANA, BRUNO, CAIO] }));
    });

    expect(texts()).toEqual(
      expect.arrayContaining(["Gerente de Hospedagem · Hotel Batel", "Recepcionista"]),
    );
    // Caio, sem vínculo e por último, fica só com o nome.
    expect(texts().slice(texts().indexOf("Caio Reis") + 1)).toEqual([]);
  });

  it("na edição, mostra a linha também, junto de \"Tornar principal\" (PROP 13.03 e 13.11)", () => {
    act(() => {
      renderer = create(
        React.createElement(PropertyManagersList, {
          managers: [ANA, BRUNO],
          onRemove: jest.fn(),
          onSetPrimary: jest.fn(),
        }),
      );
    });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Ana Prado",
        "Gerente de Hospedagem · Hotel Batel",
        "Bruno Lima",
        "Recepcionista",
        "Tornar principal",
      ]),
    );
  });
});

describe("folha \"Adicionar responsáveis\"", () => {
  it("mostra a linha abaixo do nome de cada candidato (PROP 13.02)", async () => {
    const candidates = [
      { id: "user-10", name: "Ana Prado", jobTitleName: "Gerente Geral", linkPropertyName: "Sede Curitiba" },
      { id: "user-30", name: "Caio Reis" },
    ];

    await act(async () => {
      renderer = create(
        React.createElement(PropertyManagersSheet, {
          excludedIds: [],
          initialItems: candidates,
          onClose: jest.fn(),
          onConfirm: jest.fn(),
          onSearch: jest.fn().mockResolvedValue(candidates),
          remaining: 5,
          visible: true,
        }),
      );
    });

    expect(texts()).toEqual(expect.arrayContaining(["Ana Prado", "Gerente Geral · Sede Curitiba", "Caio Reis"]));
    expect(texts().filter((text) => text.includes("·"))).toHaveLength(1);
  });
});

describe("dados", () => {
  it("a leitura da propriedade mantém cargo e propriedade de cada responsável", () => {
    expect(readPropertyManagers({ managers: [BRUNO, ANA] })).toEqual([ANA, BRUNO]);
  });

  it("acrescentar pela folha leva cargo e propriedade para a lista", () => {
    const { primary: _primary, ...person } = ANA;

    expect(addPropertyManager([], person)).toEqual([ANA]);
    expect(addPropertyManager([ANA], CAIO)[1]).toEqual({ id: "user-30", name: "Caio Reis", primary: false });
  });

  it("o mock da busca de candidatos traz cargo e propriedade, e alguém sem vínculo", async () => {
    const { items } = await propertiesService.listPropertyManagers({ limit: 20 });

    expect(items.some((item) => formatManagerLink(item) === null)).toBe(true);
    expect(items.some((item) => item.jobTitleName && item.linkPropertyName)).toBe(true);
  });
});
