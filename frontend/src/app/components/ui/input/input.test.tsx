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
    // testa se o label é associado corretamente ao input para leitores de tela
    it("renders the associated label", () => {
      render(<Input label="Username" />);

      const inputElement = screen.getByRole("textbox");

      expect(screen.getByText("Username")).toBeInTheDocument();
      expect(inputElement).toHaveAccessibleName("Username");
    });

    // testa se o helper text é associado corretamente ao input via aria-describedby para leitores de tela
    it("renders helper text linked through aria-describedby", () => {
      render(<Input helperText="Helper text" />);

      const helperTextElement = screen.getByText("Helper text");
      const inputElement = screen.getByRole("textbox");

      expect(helperTextElement).toBeInTheDocument();
      expect(inputElement).toHaveAttribute(
        "aria-describedby",
        helperTextElement.id,
      );
    });

    // testa se os ícones esquerdo e direito são renderizados como elementos decorativos, sem interferir na leitura dos leitores de tela
    it("renders left and right icons as decorative elements", () => {
      const LeftIcon = () => <span data-testid="left-icon">L</span>;
      const RightIcon = () => <span data-testid="right-icon">R</span>;

      render(<Input leftIcon={<LeftIcon />} rightIcon={<RightIcon />} />);

      expect(screen.getByTestId("left-icon")).toHaveAttribute(
        "aria-hidden",
        "true",
      );
      expect(screen.getByTestId("right-icon")).toHaveAttribute(
        "aria-hidden",
        "true",
      );
    });

    //  testa se o placeholder permanece visível e legível em todos os estados suportados, garantindo usabilidade consistente
    it("keeps the placeholder visible across all supported states", () => {
      const { rerender } = render(
        <Input placeholder="Enter text" state="default" />,
      );

      expect(screen.getByPlaceholderText("Enter text")).toBeInTheDocument();

      rerender(<Input placeholder="Enter text" state="success" />);
      expect(screen.getByPlaceholderText("Enter text")).toBeInTheDocument();

      rerender(<Input placeholder="Enter text" state="error" />);
      expect(screen.getByPlaceholderText("Enter text")).toBeInTheDocument();
    });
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
      render(<Input state="error" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveAttribute("aria-invalid", "true");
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

  describe("native behavior", () => {

    // testa se as propriedades nativas importantes são passadas corretamente para o elemento input, garantindo que atributos como id, name, placeholder, type e value sejam aplicados corretamente
    it("passes through important native props", () => {
      render(
        <Input
          id="email-input"
          name="email"
          placeholder="Email"
          type="email"
          value="test@example.com"
        />,
      );

      const inputElement = screen.getByRole("textbox");

      expect(inputElement).toHaveAttribute("id", "email-input");
      expect(inputElement).toHaveAttribute("name", "email");
      expect(inputElement).toHaveAttribute("type", "email");
      expect(inputElement).toHaveValue("test@example.com");
    });


    // testa se os callbacks de foco e blur são chamados corretamente, garantindo que os eventos de foco e blur sejam disparados e tratados conforme esperado
    it("supports focus and blur callbacks", async () => {
      const user = userEvent.setup();
      const handleFocus = vi.fn();
      const handleBlur = vi.fn();

      render(<Input onBlur={handleBlur} onFocus={handleFocus} />);

      const inputElement = screen.getByRole("textbox");

      await user.click(inputElement);
      expect(handleFocus).toHaveBeenCalledTimes(1);

      await user.tab();
      expect(handleBlur).toHaveBeenCalledTimes(1);
    });
  });
});
