import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import { Button } from "./button";

// Percorre as folhas de estilo do documento para encontrar
// a regra CSS correspondente ao seletor informado.
function getCssRule(selector: string) {
  for (const styleSheet of Array.from(document.styleSheets)) {
    const rules = Array.from(styleSheet.cssRules ?? []);

    for (const rule of rules) {
      if (rule instanceof CSSStyleRule && rule.selectorText === selector) {
        return rule.style;
      }
    }
  }

  throw new Error(`CSS rule not found for selector: ${selector}`);
}

describe("Button", () => {
  it("renderiza o label informado", () => {
    render(<Button label="Salvar" />);

    expect(
      screen.getByRole("button", {
        name: "Salvar",
      }),
    ).toBeInTheDocument();
  });

  it("dispara onClick quando clicado", async () => {
    const user = userEvent.setup();
    const handleClick = vi.fn();

    render(<Button label="Enviar" onClick={handleClick} />);

    await user.click(screen.getByRole("button", { name: "Enviar" }));

    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it("respeita o estado disabled e impede clique", async () => {
    const user = userEvent.setup();
    const handleClick = vi.fn();

    render(<Button label="Excluir" disabled onClick={handleClick} />);

    const button = screen.getByRole("button", { name: "Excluir" });

    expect(button).toBeDisabled();

    await user.click(button);

    expect(handleClick).not.toHaveBeenCalled();
  });

  it("mantem o visual disabled padrao no botao primary", () => {
    const style = getCssRule(".button:disabled, .button.is-disabled");

    expect(style.background).toBe("var(--color-disabled-bg)");
    expect(style.color).toBe("var(--color-disabled-text)");
    expect(style.borderColor).toBe("var(--color-disabled-border)");
  });

  it("mantem apenas a borda da variante no disabled secondary", () => {
    const style = getCssRule(
      ".button--secondary:disabled, .button--secondary.is-disabled",
    );

    expect(style.background).toBe("transparent");
    expect(style.color).toBe("var(--color-disabled-text)");
    expect(style.borderColor).toBe("var(--color-disabled-border)");
  });

  it("mantem apenas o texto da variante no disabled ghost", () => {
    const style = getCssRule(
      ".button--ghost:disabled, .button--ghost.is-disabled",
    );

    expect(style.background).toBe("transparent");
    expect(style.color).toBe("var(--color-disabled-text)");
    expect(style.borderColor).toBe("transparent");
  });

  it('usa type="button" como padrao', () => {
    render(<Button label="Voltar" />);

    expect(screen.getByRole("button", { name: "Voltar" })).toHaveAttribute(
      "type",
      "button",
    );
  });

  it("permite sobrescrever o atributo type", () => {
    render(<Button label="Confirmar" type="submit" />);

    expect(screen.getByRole("button", { name: "Confirmar" })).toHaveAttribute(
      "type",
      "submit",
    );
  });

  it.each([
    ["primary", "button--primary"],
    ["secondary", "button--secondary"],
    ["ghost", "button--ghost"],
    ["success", "button--success"],
    ["danger", "button--danger"],
    ["warning", "button--warning"],
    ["info", "button--info"],
  ] as const)("aplica a variacao visual %s", (variant, expectedClassName) => {
    render(<Button label={`Acao ${variant}`} variant={variant} />);

    expect(screen.getByRole("button", { name: `Acao ${variant}` })).toHaveClass(
      expectedClassName,
    );
  });

  it.each([
    ["giant", "button--giant"],
    ["large", "button--large"],
    ["medium", "button--medium"],
    ["small", "button--small"],
    ["tiny", "button--tiny"],
  ] as const)("aplica a escala visual %s", (size, expectedClassName) => {
    render(<Button label={`Tamanho ${size}`} size={size} />);

    expect(screen.getByRole("button", { name: `Tamanho ${size}` })).toHaveClass(
      expectedClassName,
    );
  });

  it("expoe estado loading com desabilitacao e indicador acessivel", () => {
    render(<Button label="Salvar" loading />);

    const button = screen.getByRole("button", { name: "Salvar" });

    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
    expect(screen.getByText("Carregando...")).toBeInTheDocument();
  });

  it("prioriza aria-label quando informado para acessibilidade", () => {
    render(<Button label="+" aria-label="Adicionar item" />);

    expect(
      screen.getByRole("button", {
        name: "Adicionar item",
      }),
    ).toBeInTheDocument();
  });

  it("recebe foco por teclado", async () => {
    const user = userEvent.setup();

    render(<Button label="Acessar" />);

    await user.tab();

    expect(screen.getByRole("button", { name: "Acessar" })).toHaveFocus();
  });

  it("mantem uma classe de estado interativo para active", async () => {
    const user = userEvent.setup();

    render(<Button label="Pressionar" />);

    const button = screen.getByRole("button", { name: "Pressionar" });

    await user.pointer([
      {
        keys: "[MouseLeft>]",
        target: button,
      },
    ]);

    expect(button).toHaveClass("button--active");
  });
});
