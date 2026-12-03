// Vários responsáveis da propriedade no aplicativo (SPEC-013, história 1; T020):
// a etapa Contato do cadastro acrescenta, retira e marca o principal; o detalhe
// mostra todos, com o principal primeiro e em destaque; o card da lista mostra o
// principal. As telas seguem o modelo de lista com principal do PROP 05.1 até a
// UX/UI entregar os frames (plan.md, Pendências).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const AutocompleteField = require("@/components/ui/AutocompleteField").default;
const Button = require("@/components/ui/Button").default;
const Chip = require("@/components/ui/Chip").default;
const PersonRow = require("@/components/ui/PersonRow").default;
const PropertyCard = require("../components/PropertyCard").default;
const PropertyContactStep = require("../components/PropertyContactStep").default;
const PropertyDetails = require("../components/PropertyDetails").default;
const { INITIAL_PROPERTY_FORM_VALUES } = require("../property-form-model");
const { MOCK_PROPERTY_MANAGERS } = require("@/services/mocks/fixtures/property-form-fixtures");

const [C1, C2, C3] = MOCK_PROPERTY_MANAGERS;

let renderer;
// Último estado do formulário, guardado depois de cada renderização.
const captured = { values: null };

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  captured.values = null;
});

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function rows() {
  return renderer.root.findAllByType(PersonRow).map((node) => node.props);
}

function row(name) {
  return rows().find((props) => props.name === name);
}

function isPrimaryRow(props) {
  return Boolean(props.badge) && props.badge.type === Chip && props.badge.props.label === "Principal";
}

function autocomplete() {
  return renderer.root.findByType(AutocompleteField);
}

function addButton() {
  return renderer.root.find(
    (node) => node.type === Button && node.props.label === "Adicionar responsável",
  );
}

/** Etapa Contato com o estado do formulário, como o `PropertyForm` faz. */
function ContactHarness({ initialValues, errors = {} }) {
  const [values, setValues] = React.useState(initialValues);

  React.useEffect(() => {
    captured.values = values;
  }, [values]);

  return React.createElement(PropertyContactStep, {
    errors,
    onChange: (fieldOrPatch, value) =>
      setValues((current) => ({
        ...current,
        ...(typeof fieldOrPatch === "string" ? { [fieldOrPatch]: value } : fieldOrPatch),
      })),
    values,
  });
}

async function renderContact(initialValues = INITIAL_PROPERTY_FORM_VALUES, errors) {
  await act(async () => {
    renderer = create(React.createElement(ContactHarness, { errors, initialValues }));
  });
}

async function choose(person) {
  await act(async () => {
    autocomplete().props.onSelect(person);
  });
}

async function press(action) {
  await act(async () => {
    action.onPress();
  });
}

describe("cadastro: etapa Contato com vários responsáveis", () => {
  it("sem ninguém escolhido, mostra o campo \"Responsável\" do PROP 02.3", async () => {
    await renderContact();

    expect(autocomplete().props.label).toBe("Responsável");
    expect(rows()).toHaveLength(0);
  });

  it("o primeiro escolhido é o principal e traz o contato dele (cenários 1.1 e 1.2)", async () => {
    await renderContact();
    await choose(C1);

    expect(rows().map((props) => props.name)).toEqual([C1.name]);
    expect(isPrimaryRow(row(C1.name))).toBe(true);
    expect(captured.values.managers).toEqual([{ id: C1.id, name: C1.name, primary: true }]);
    expect(captured.values.phone).toBe("(41) 99999-0001");
    expect(captured.values.email).toBe(C1.email);
  });

  it("\"Adicionar responsável\" acrescenta um adicional, sem trocar o principal (RN-ORG-36)", async () => {
    await renderContact();
    await choose(C1);
    await press(addButton().props);

    expect(autocomplete().props.label).toBe("Novo responsável");

    await choose(C2);

    expect(rows().map((props) => props.name)).toEqual([C1.name, C2.name]);
    expect(isPrimaryRow(row(C1.name))).toBe(true);
    expect(isPrimaryRow(row(C2.name))).toBe(false);
    expect(row(C2.name).secondaryAction.label).toBe("Tornar principal");
    expect(captured.values.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1.id, true],
      [C2.id, false],
    ]);
  });

  it("a busca não oferece quem já está na lista", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [{ id: C1.id, name: C1.name, primary: true }],
    });
    await press(addButton().props);

    let suggestions;
    await act(async () => {
      suggestions = await autocomplete().props.onSearch("");
    });

    expect(suggestions.map((item) => item.id)).not.toContain(C1.id);
    expect(suggestions.map((item) => item.id)).toContain(C2.id);
  });

  it("\"Tornar principal\" troca o principal e mantém o anterior como adicional (RN-ORG-37)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
      ],
    });
    await press(row(C2.name).secondaryAction);

    expect(isPrimaryRow(row(C2.name))).toBe(true);
    expect(isPrimaryRow(row(C1.name))).toBe(false);
    expect(captured.values.managers.map(({ id, primary }) => [id, primary])).toEqual([
      [C1.id, false],
      [C2.id, true],
    ]);
  });

  it("\"Remover\" retira o responsável; quem sobra sozinho é o principal (RN-ORG-35)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
      ],
    });
    await press(row(C1.name).action);

    expect(rows().map((props) => props.name)).toEqual([C2.name]);
    expect(isPrimaryRow(row(C2.name))).toBe(true);
  });

  it("retirar o principal com outros restantes não promove ninguém (RN-ORG-38)", async () => {
    await renderContact({
      ...INITIAL_PROPERTY_FORM_VALUES,
      managers: [
        { id: C1.id, name: C1.name, primary: true },
        { id: C2.id, name: C2.name, primary: false },
        { id: C3.id, name: C3.name, primary: false },
      ],
    });
    await press(row(C1.name).action);

    expect(rows().map((props) => props.name)).toEqual([C2.name, C3.name]);
    expect(rows().some(isPrimaryRow)).toBe(false);
    expect(captured.values.managers.some((manager) => manager.primary)).toBe(false);
  });

  it("mostra a recusa do servidor abaixo da lista", async () => {
    await renderContact(
      { ...INITIAL_PROPERTY_FORM_VALUES, managers: [{ id: C1.id, name: C1.name, primary: true }] },
      { managers: "Escolha de 1 a 5 responsáveis e marque o principal." },
    );

    expect(texts()).toContain("Escolha de 1 a 5 responsáveis e marque o principal.");
  });
});

describe("detalhe: todos os responsáveis, com o principal em destaque", () => {
  const PROPERTY = Object.freeze({
    id: "property-5",
    name: "Rede Andrade Belém",
    type: "hotel",
    status: "active",
    document: "31480622000198",
    city: "Belém",
    state: "Pará",
    addressLine: "Avenida Central, 188 — Centro",
    sectors: [],
    history: [],
    managers: [
      { id: "manager-eduarda-nogueira", name: "Eduarda Nogueira", primary: false },
      { id: "manager-carla-meneses", name: "Carla Meneses", primary: true },
    ],
  });

  function renderDetails(property) {
    act(() => {
      renderer = create(React.createElement(PropertyDetails, { property }));
    });
  }

  it("mostra todos, o principal primeiro e com o selo \"Principal\" (cenário 1.1, FR-005)", () => {
    renderDetails(PROPERTY);

    expect(texts()).toContain("Responsáveis");
    expect(rows().map((props) => props.name)).toEqual(["Carla Meneses", "Eduarda Nogueira"]);
    expect(rows().map(isPrimaryRow)).toEqual([true, false]);
  });

  it("com um único responsável, usa o rótulo no singular", () => {
    renderDetails({ ...PROPERTY, managers: [PROPERTY.managers[1]] });

    expect(texts()).toContain("Responsável");
    expect(rows().map((props) => props.name)).toEqual(["Carla Meneses"]);
  });

  it("o responsável sem nome não impede o detalhe (Serviço de Usuários fora do ar)", () => {
    renderDetails({
      ...PROPERTY,
      managers: [{ id: "manager-carla-meneses", primary: true }, PROPERTY.managers[0]],
    });

    expect(rows().map((props) => props.name)).toEqual([
      "Nome indisponível no momento.",
      "Eduarda Nogueira",
    ]);
    expect(texts()).toContain("Rede Andrade Belém");
  });

  it("a propriedade inativa, sem responsáveis, mostra \"Não informado\" (RN-ORG-40)", () => {
    const { managers: _managers, ...inactive } = PROPERTY;
    renderDetails({ ...inactive, status: "inactive" });

    expect(rows()).toHaveLength(0);
    expect(texts()).toEqual(expect.arrayContaining(["Responsável", "Não informado"]));
  });
});

describe("lista: o principal no card", () => {
  const PROPERTY = Object.freeze({
    id: "property-5",
    name: "Rede Andrade Belém",
    status: "active",
    document: "31480622000198",
    collaboratorsCount: 14,
    managers: [
      { id: "manager-carla-meneses", name: "Carla Meneses", primary: true },
      { id: "manager-eduarda-nogueira", name: "Eduarda Nogueira", primary: false },
    ],
  });

  function renderCard(property) {
    act(() => {
      renderer = create(React.createElement(PropertyCard, { property, onPress: jest.fn() }));
    });
  }

  it("mostra só o responsável principal (FR-005)", () => {
    renderCard(PROPERTY);

    expect(texts()).toContain("Responsável: Carla Meneses");
    expect(texts().join(" ")).not.toContain("Eduarda Nogueira");
  });

  it("sem responsáveis ou sem o nome do principal, omite a linha", () => {
    renderCard({ ...PROPERTY, managers: undefined });
    expect(texts().join(" ")).not.toContain("Responsável:");
    act(() => renderer.unmount());

    renderCard({ ...PROPERTY, managers: [{ id: "manager-carla-meneses", primary: true }] });
    expect(texts().join(" ")).not.toContain("Responsável:");
  });
});
