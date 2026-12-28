// Cartão do tipo de vínculo revisado (TASK-ORG-045; VINC 02 da página REVIEW
// TELAS) e o cartão das listas, que não muda.
const React = require("react");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
const LinkCard = require("@/features/links/components/LinkCard").default;

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(LinkCard, { title: "Setores", onPress: () => {}, ...props }));
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("LinkCard", () => {
  it("com ícone, mostra o ícone do tipo, o selo com ícone e a contagem", () => {
    const renderer = render({
      icon: "list",
      lines: ["Cargos de cada setor"],
      badges: [{ label: "Pode editar", icon: "pencil" }],
      meta: "24 setores",
    });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(expect.arrayContaining(["list", "pencil", "chevron-right"]));
    expect(renderer.root.findByType(StatusBadge).props.icon).toBe("pencil");
    // Rodapé: a contagem à esquerda e o selo à direita (VINC 02 e 03.1).
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "24 setores", "Pode editar"]);
    expect(renderer.root.findByProps({ accessibilityRole: "button" }).props.accessibilityLabel).toBe(
      "Setores, Cargos de cada setor, Pode editar, 24 setores",
    );
  });

  it("sem ícone, mantém o cartão das listas, sem quadrado de ícone", () => {
    const renderer = render({ lines: ["Cargos de cada setor"], badges: [{ label: "Ativo" }] });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(["chevron-right"]);
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "Ativo"]);
  });
});

// SPEC-008: "+ Adicionar" no fim da lista do bloco (D5) e "Limpar seleção"
// ao lado do contador (D4; DEC-033 q2).
describe("LinkChecklist", () => {
  const LinkChecklist = require("@/features/links/components/LinkChecklist").default;
  const { Text } = require("react-native");
  const choices = [
    { id: "a", name: "Copa" },
    { id: "b", name: "Recepção" },
  ];

  function renderChecklist(props) {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(LinkChecklist, {
          title: "Setores do tipo",
          choices,
          selectedIds: ["a"],
          onToggle: () => {},
          ...props,
        }),
      );
    });
    return renderer;
  }

  function clearButton(renderer) {
    return renderer.root.findAll(
      (node) =>
        typeof node.type !== "string" &&
        node.props.accessibilityRole === "button" &&
        node.findAllByProps({ children: "Limpar seleção" }).length > 0,
    )[0];
  }

  it("mostra o rodapé depois das caixas de seleção", () => {
    const renderer = renderChecklist({ footer: React.createElement(Text, null, "+ Adicionar setor") });
    const labels = texts(renderer);

    expect(labels.indexOf("+ Adicionar setor")).toBeGreaterThan(labels.indexOf("Recepção"));
  });

  it("mostra \"Limpar seleção\" ao lado do contador, desabilitado com 0 marcados", () => {
    const onClear = jest.fn();
    let renderer = renderChecklist({ onClear });

    expect(texts(renderer)).toContain("1 de 2 selecionado");
    expect(clearButton(renderer).props.disabled).toBe(false);
    act(() => clearButton(renderer).props.onPress());
    expect(onClear).toHaveBeenCalledTimes(1);

    renderer = renderChecklist({ onClear, selectedIds: [] });
    expect(clearButton(renderer).props.disabled).toBe(true);
  });

  it("mostra os selos das linhas mudadas e a linha secundária (FR-021; VINC 08.06 e 08.07)", () => {
    const renderer = renderChecklist({
      badges: { a: ["added", "created"], b: ["removed"] },
      choices: [{ id: "a", name: "Copa", description: "Hotéis e Sede" }, choices[1]],
    });

    expect(texts(renderer)).toEqual(
      expect.arrayContaining(["Hotéis e Sede", "Adicionado", "Novo", "Retirado"]),
    );
    const labels = renderer.root
      .findAllByProps({ accessibilityRole: "checkbox" })
      .map((node) => node.props.accessibilityLabel);
    expect(labels).toEqual(expect.arrayContaining(["Copa, Adicionado, Novo", "Recepção, Retirado"]));
  });

  it("não mostra \"Limpar seleção\" sem `onClear`", () => {
    expect(clearButton(renderChecklist({}))).toBeUndefined();
  });
});
