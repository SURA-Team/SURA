import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, it, expect, vi } from "vitest";
import Input from "./input";

describe("Input", () => {
  // Testa se o componente Input é renderizado corretamente
  it("renders correctly", () => {
    render(<Input />);
    const inputElement = screen.getByRole("textbox");
    expect(inputElement).toBeInTheDocument();
  });

  // Testa se o placeholder é exibido corretamente
  it("displays the correct placeholder", () => {
    const placeholder = "Enter text";
    render(<Input placeholder={placeholder} />);
    const inputElement = screen.getByPlaceholderText(placeholder);
    expect(inputElement).toBeInTheDocument();
  });

  // Testa se o valor do input é exibido corretamente
  it("displays the correct value", () => {
    const value = "Test value";
    render(<Input value={value} />);
    const inputElement = screen.getByDisplayValue(value);
    expect(inputElement).toBeInTheDocument();
  });

  // Testa se a função onChange é chamada quando o usuário digita no input
  it("calls onChange when user types", async () => {
    const user = userEvent.setup();
    const handleChange = vi.fn();
    render(<Input onChange={handleChange} />);
    const inputElement = screen.getByRole("textbox");
    await user.type(inputElement, "a");
    expect(handleChange).toHaveBeenCalled();
  });

  describe("size", () => {
    it.each([
      ["large", "--input-height-large", "3rem", "input--size-large"],
      ["medium", "--input-height-medium", "2.5rem", "input--size-medium"],
    ] as const)(
      "applies size %s using token %s with value %s",
      (size, expectedToken, expectedHeight, expectedClassName) => {
        render(<Input size={size} />);
        const inputElement = screen.getByRole("textbox");
        const rootStyles = getComputedStyle(document.documentElement);

        expect(inputElement).toHaveClass(expectedClassName);
        expect(getComputedStyle(inputElement).height).toBe(
          `var(${expectedToken})`,
        );
        expect(rootStyles.getPropertyValue(expectedToken).trim()).toBe(
          expectedHeight,
        );
      },
    );
  });

  describe("style", () => {
    it.each(["outline", "filled"] as const)("applies style %s", (style) => {
      render(<Input style={style} />);

      expect(screen.getByRole("textbox")).toHaveClass(`input--style-${style}`);
    });
  });

  describe("state", () => {
    it.each([
      "default",
      "filled",
      "hover",
      "focus",
      "disabled",
      "success",
      "info",
      "warning",
      "error",
    ] as const)("applies state %s", (state) => {
      render(<Input state={state} />);
      const inputElement = screen.getByRole("textbox");

      expect(inputElement).toHaveClass(`input--state-${state}`);
    });

    it("marks the field as disabled when state is disabled", () => {
      render(<Input state="disabled" />);

      const inputElement = screen.getByRole("textbox");

      expect(inputElement).toBeDisabled();
      expect(inputElement).toHaveClass("input--state-disabled");
    });

    it("marks the field as invalid when state is error", () => {
      render(<Input state="error" />);

      expect(screen.getByRole("textbox")).toHaveAttribute(
        "aria-invalid",
        "true",
      );
    });

    it("prevents typing when state is disabled", async () => {
      const user = userEvent.setup();

      render(<Input state="disabled" />);

      const inputElement = screen.getByRole("textbox");
      await user.type(inputElement, "blocked");

      expect(inputElement).toHaveValue("");
    });
  });

  describe("composition", () => {
    //renderiza o label associado ao input
    it("renders associated label", () => {
      const label = "Username";
      render(<Input label={label} />);
      const labelElement = screen.getByText(label);
      expect(labelElement).toBeInTheDocument();
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAccessibleName(label);
    });

    //renderiza helper text associado ao input
    it("renders associated helper text", () => {
      const helperText = "Enter your username";
      render(<Input helperText={helperText} />);
      const helperTextElement = screen.getByText(helperText);
      expect(helperTextElement).toBeInTheDocument();
    });

    //renderiza icone à direita quando informado
    it("renders right icon when provided", () => {
      const RightIcon = () => <span data-testid="right-icon">Icon</span>;
      render(<Input rightIcon={<RightIcon />} />);
      const rightIconElement = screen.getByTestId("right-icon");
      expect(rightIconElement).toBeInTheDocument();
    });

    //renderiza icone à esquerda quando informado
    it("renders left icon when provided", () => {
      const LeftIcon = () => <span data-testid="left-icon">Icon</span>;
      render(<Input leftIcon={<LeftIcon />} />);
      const leftIconElement = screen.getByTestId("left-icon");
      expect(leftIconElement).toBeInTheDocument();
    });

    //renderiza corretamente sem ícones
    it("renders correctly without icons", () => {
      render(<Input />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });

    //mantém laytout consistente com ou sem ícones
    it("maintains consistent layout with or without icons", () => {
      const { rerender } = render(<Input />);
      const inputElement = screen.getByRole("textbox");
      const initialHeight = inputElement.clientHeight;

      const RightIcon = () => <span data-testid="right-icon">Icon</span>;
      rerender(<Input rightIcon={<RightIcon />} />);
      expect(inputElement.clientHeight).toBe(initialHeight);

      const LeftIcon = () => <span data-testid="left-icon">Icon</span>;
      rerender(<Input leftIcon={<LeftIcon />} />);
      expect(inputElement.clientHeight).toBe(initialHeight);
    });

    //placeholder continua visível/correto em todas as variantes e estados
    it.each(["default", "filled", "success", "info", "warning", "error"])(
      "maintains visible and correct placeholder in variant %s",
      (variant) => {
        const placeholder = "Enter text";
        render(<Input variant={variant} placeholder={placeholder} />);
        const inputElement = screen.getByPlaceholderText(placeholder);
        expect(inputElement).toBeInTheDocument();
      },
    );
  });

  describe("accessibility", () => {
    // testa associação correta entre label e input para leitores de tela
    it("associates label with input for screen readers", () => {
      const label = "Email";
      render(<Input label={label} />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAccessibleName(label);
    });

    //testa helpertext ligado via aria-describedby para leitores de tela
    it("associates helper text with input via aria-describedby", () => {
      const helperText = "We'll never share your email.";
      render(<Input helperText={helperText} />);
      const helperTextElement = screen.getByText(helperText);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAttribute(
        "aria-describedby",
        helperTextElement.id,
      );
    });

    // testa o estado de erro exposto com aria-invalid para leitores de tela
    it("exposes error state with aria-invalid for screen readers", () => {
      render(<Input variant="error" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAttribute("aria-invalid", "true");
    });

    // testa o estado de carregamento exposto com aria-busy para leitores de tela
    it("exposes loading state with aria-busy for screen readers", () => {
      render(<Input loading />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAttribute("aria-busy", "true");
    });

    // testa o input acessível via teclado e foco visível para usuários de teclado
    it("is keyboard accessible with visible focus", async () => {
      const user = userEvent.setup();
      render(<Input />);
      const inputElement = screen.getByRole("textbox");
      await user.tab();
      expect(inputElement).toHaveFocus();
    });

    // testa se o ícone decorativo não entra indevidamente na ordem de leitura dos leitores de tela
    it("decorative icons do not interfere with screen reader reading order", () => {
      const LeftIcon = () => <span data-testid="left-icon">Icon</span>;
      const RightIcon = () => <span data-testid="right-icon">Icon</span>;
      render(<Input leftIcon={<LeftIcon />} rightIcon={<RightIcon />} />);
      const leftIconElement = screen.getByTestId("left-icon");
      const rightIconElement = screen.getByTestId("right-icon");
      expect(leftIconElement).toHaveAttribute("aria-hidden", "true");
      expect(rightIconElement).toHaveAttribute("aria-hidden", "true");
    });

    // testa se o nome acessível correto com label e com aria-label para leitores de tela
    it("has correct accessible name with label and aria-label for screen readers", () => {
      render(<Input label="Username" aria-label="User name input" />);
      const inputElement = screen.getByRole("textbox", {
        name: "User name input",
      });
      expect(inputElement).toBeInTheDocument();
    });
  });

  describe("controlled vs native", () => {
    // testa se o input funciona corretamente como componente controlado
    it("works correctly as a controlled component", async () => {
      const user = userEvent.setup();
      const handleChange = vi.fn();
      render(<Input value="Test" onChange={handleChange} />);
      const inputElement = screen.getByDisplayValue("Test");
      await user.type(inputElement, "ing");
      expect(handleChange).toHaveBeenCalledTimes(3);
    });

    // testa se o input funciona corretamente como componente nativo sem onChange
    it("works correctly as a native input without onChange", async () => {
      const user = userEvent.setup();
      render(<Input />);
      const inputElement = screen.getByRole("textbox");
      await user.type(inputElement, "Testing");
      expect(inputElement).toHaveValue("Testing");
    });

    //testa se o input repassa props nativas importantes (name, id, type, disabled, value, etc.)
    it("passes through important native props", () => {
      render(
        <Input
          name="email"
          id="email-input"
          type="email"
          disabled
          value="test@example.com"
        />,
      );
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAttribute("name", "email");
      expect(inputElement).toHaveAttribute("id", "email-input");
      expect(inputElement).toHaveAttribute("type", "email");
      expect(inputElement).toBeDisabled();
      expect(inputElement).toHaveValue("test@example.com");
    });

    // testa se o input aceita ref, permitindo acesso direto ao elemento DOM nativo
    it("accepts ref for direct access to native DOM element", () => {
      const ref = { current: null };
      render(<Input ref={ref} />);
      const inputElement = screen.getByRole("textbox");
      expect(ref.current).toBe(inputElement);
    });

    //testa se calbacks como onBlur e onFocus funcionam corretamente, permitindo controle total do comportamento do input
    it("handles onBlur and onFocus callbacks correctly", async () => {
      const user = userEvent.setup();
      const handleFocus = vi.fn();
      const handleBlur = vi.fn();
      render(<Input onFocus={handleFocus} onBlur={handleBlur} />);
      const inputElement = screen.getByRole("textbox");
      await user.click(inputElement);
      expect(handleFocus).toHaveBeenCalledTimes(1);
      await user.tab();
      expect(handleBlur).toHaveBeenCalledTimes(1);
    });
  });

  describe("responsiveness and layout", () => {
    // testa se o input mantem o layout integro em largura reduzida, como em dispositivos móveis
    it("maintains layout integrity at reduced widths", () => {
      render(<Input style={{ width: "100%" }} />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveStyle("width: 100%");
    });

    // testa se label e helper text se ajustam corretamente em telas pequenas, mantendo legibilidade e usabilidade
    it("adjusts label and helper text appropriately on small screens", () => {
      render(
        <Input
          label="This is a very long label that should wrap on small screens"
          helperText="This is some helper text that should also wrap and remain legible on small screens"
          style={{ width: "100%" }}
        />,
      );
      const labelElement = screen.getByText(/This is a very long label/i);
      const helperTextElement = screen.getByText(/This is some helper text/i);
      expect(labelElement).toBeInTheDocument();
      expect(helperTextElement).toBeInTheDocument();
    });

    // testa se o input ocupa a largura esperada em containers fluídos, como em um layout flexível ou grid
    it("occupies expected width in fluid containers", () => {
      render(
        <div style={{ display: "flex", width: "100%" }}>
          <Input style={{ flex: 1 }} />
        </div>,
      );
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveStyle("flex: 1");
    });
  });
});
