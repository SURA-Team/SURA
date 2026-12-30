// SPEC-011, história 2 (SET 11.01): "Gestão por unidade" do detalhe do setor,
// sobre o mock de cliente, com busca, filtros e "Mostrar mais". Sem frame,
// vazio e sem resultados seguem a lista de propriedades (DEC-067 q3).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return { useFocusEffect: (effect) => useEffect(effect, [effect]) };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { resetSectors } = require("@/services/mocks/sectors-store");
const { listSectorPropertyManagement } = require("@/services/sectors/sectors-service");
const FilterPanel = require("@/components/ui/FilterPanel").default;
const ChipGroup = require("@/components/ui/ChipGroup").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const SectorUnitsCard = require("../components/SectorUnitsCard").default;
const { colors } = require("@/theme");

const ADMIN = { roles: ["admin"] };
const ROLES = ADMIN.roles;

let renderer;

async function render(sectorId = "sector-recepcao", sectorName = "Recepção") {
  await act(async () => {
    renderer = create(React.createElement(SectorUnitsCard, { roles: ROLES, sectorId, sectorName }));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

/** Nomes dos hotéis à vista, na ordem. */
function unitNames() {
  return renderer.root
    .findAll(
      (node) =>
        typeof node.type === "string" &&
        typeof node.props.accessibilityLabel === "string" &&
        /, (Ativa|Inativa)/.test(node.props.accessibilityLabel),
    )
    .map((node) => node.props.accessibilityLabel.split(", ")[0]);
}

async function search(term) {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onChangeText(term);
  });
  await act(async () => {});
}

async function applyFilters({ status, region }) {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onFilterPress();
  });
  await act(async () => {
    if (status) renderer.root.findByType(ChipGroup).props.onChange(status);
    if (region) renderer.root.findByType(FilterPanel).props.onChange("region", region);
  });
  await act(async () => {
    renderer.root.findByType(FilterPanel).props.onApply();
  });
  await act(async () => {});
}

async function allUnits(sectorId = "sector-recepcao") {
  const { items } = await listSectorPropertyManagement(sectorId, { pageSize: 500 }, ADMIN);
  return items;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetSectors();
});

describe("Gestão por unidade", () => {
  it("cada hotel mostra o responsável principal e a equipe (cenários 2.2 e 2.3)", async () => {
    await render();
    const unit = (await allUnits()).slice(0, 10).find((item) => item.primaryManager);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Gestão por unidade",
        "Cada hotel tem responsáveis próprios pela Recepção.",
        unit.property.name,
        "Responsável principal",
        unit.primaryManager.name,
        "Equipe",
        unit.teamCount === 1 ? "1 pessoa" : `${unit.teamCount} pessoas`,
      ]),
    );
  });

  it("o exemplo da busca é cinza, e os rótulos, num cinza mais escuro (SET 06.01 e 11.01; AJUSTE-034)", async () => {
    await render();

    const input = renderer.root.find(
      (node) => node.type === "TextInput" && node.props.placeholder === "Buscar propriedade",
    );
    expect(input.props.placeholderTextColor).toBe(colors.palette.grey[500]);

    ["Responsável principal", "Equipe"].forEach((label) => {
      const [text] = renderer.root.findAll(
        (node) => node.type === "Text" && node.props.children === label,
      );
      expect(StyleSheet.flatten(text.props.style).color).toBe(colors.palette.grey[600]);
    });
  });

  it("sem filtro, lista também as inativas, de 10 em 10 (cenários 2.5 e 2.6)", async () => {
    await render();
    const units = await allUnits();

    expect(units.length).toBeGreaterThan(10);
    expect(unitNames()).toEqual(units.slice(0, 10).map((item) => item.property.name));
    expect(texts()).toContain(`Mostrando 10 de ${units.length} hotéis`);

    const label = `Mostrar mais ${Math.min(10, units.length - 10)}`;
    const more = renderer.root.find(
      (node) =>
        node.props.label === label &&
        typeof node.props.onPress === "function" &&
        typeof node.type !== "string",
    );
    await act(async () => {
      more.props.onPress();
    });
    await act(async () => {});

    expect(unitNames()).toEqual(units.slice(0, 20).map((item) => item.property.name));
  });

  it("a busca vale para o nome da propriedade e o do responsável principal (cenário 2.4)", async () => {
    await render();
    const units = await allUnits();
    const target = units.find((item) => item.primaryManager);

    await search(target.property.name);
    expect(unitNames()).toContain(target.property.name);

    await search(target.primaryManager.name);
    expect(unitNames()).toContain(target.property.name);
    expect(unitNames().length).toBeLessThan(units.length);
  });

  it("aplica os filtros de situação e de região (cenário 2.5)", async () => {
    await render();
    const inactive = (await allUnits()).filter((item) => item.property.status === "inactive");

    expect(inactive.length).toBeGreaterThan(0);
    await applyFilters({ status: "inactive" });
    expect(unitNames()).toEqual(inactive.slice(0, 10).map((item) => item.property.name));

    const { region } = inactive[0].property;
    await applyFilters({ region });
    expect(unitNames()).toEqual(
      inactive
        .filter((item) => item.property.region === region)
        .slice(0, 10)
        .map((item) => item.property.name),
    );
  });

  it("sem resultados, mostra os textos da lista de propriedades e \"Limpar busca\"", async () => {
    await render();

    await search("inexistente");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhuma propriedade encontrada",
        "Não encontramos propriedades para “inexistente”. Revise a busca ou limpe os filtros.",
      ]),
    );

    const clear = renderer.root.find(
      (node) =>
        node.props.label === "Limpar busca" &&
        typeof node.props.onPress === "function" &&
        typeof node.type !== "string",
    );
    await act(async () => {
      clear.props.onPress();
    });
    await act(async () => {});

    expect(unitNames().length).toBeGreaterThan(0);
  });

  it("setor sem propriedades mostra o estado vazio da lista", async () => {
    await render("sector-qualidade", "Qualidade");

    expect(texts()).toContain("Nenhuma propriedade cadastrada ainda");
    expect(unitNames()).toEqual([]);
  });
});
