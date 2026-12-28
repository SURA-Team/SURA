// SPEC-011, história 4 (CARG 11.02 e 11.04): "indisponível" nunca como zero,
// **Tentar novamente** nos vinculados e número omitido sem aviso.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { formatLinkedCount } = require("../job-title-counts");
const JobTitleLinkedUsers = require("../components/JobTitleLinkedUsers").default;
const JobTitleNumbers = require("../components/JobTitleNumbers").default;

function render(Component, props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(Component, props));
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("números de cargos sem o Serviço de Usuários", () => {
  it("a caixa mostra \"—\", e as que não dependem dele continuam (cenários 4.1 e 4.4)", () => {
    const renderer = render(JobTitleNumbers, {
      numbers: [
        { label: "Cargos ativos", value: 3 },
        { label: "Colaboradores", value: null },
      ],
    });

    expect(texts(renderer)).toEqual(["3", "Cargos ativos", "—", "Colaboradores"]);
    expect(
      renderer.root.findAll((node) => node.props.accessibilityLabel === "Colaboradores: indisponível")
        .length,
    ).toBeGreaterThan(0);
  });

  it("a linha do cargo diz \"indisponível\", e não zero (CARG 11.02)", () => {
    expect(formatLinkedCount(null)).toBe("Vinculados: indisponível");
  });

  it("os vinculados avisam e oferecem \"Tentar novamente\" (CARG 11.04)", () => {
    const onRetry = jest.fn();
    const renderer = render(JobTitleLinkedUsers, { linkedUsers: null, onRetry });

    expect(texts(renderer)).toEqual(
      expect.arrayContaining([
        "Colaboradores vinculados",
        "Não foi possível carregar os colaboradores agora.",
        "Tentar novamente",
      ]),
    );

    const retry = renderer.root.find(
      (node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function" &&
        typeof node.type !== "string",
    );
    act(() => retry.props.onPress());

    expect(onRetry).toHaveBeenCalled();
  });

  it("fora do alcance, o número e a seção só não aparecem, sem aviso (cenário 4.5)", () => {
    const numbers = render(JobTitleNumbers, {
      numbers: [{ label: "Colaboradores", value: undefined }],
    });
    const linked = render(JobTitleLinkedUsers, { linkedUsers: undefined });

    expect(texts(numbers)).toEqual([]);
    expect(linked.toJSON()).toBeNull();
    expect(formatLinkedCount(undefined)).toBeNull();
  });
});
