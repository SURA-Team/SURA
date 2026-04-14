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

  describe("sizes", () => {
    // Testa se o input renderiza corretamente no tamanho `large`
    it("renders correctly with size large", () => {
      render(<Input size="large" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });

    // Testa se o input renderiza corretamente no tamanho `medium`
    it("renders correctly with size medium", () => {
      render(<Input size="medium" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });

    // Testa se o tamanho `large` aplica a altura esperada do Design System
    it("applies correct height for size large", () => {
      render(<Input size="large" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveStyle("height: 48px");
    });

    // Testa se o tamanho `medium` aplica a altura esperada do Design System
    it("applies correct height for size medium", () => {
      render(<Input size="medium" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveStyle("height: 32px");
    });
  });

  describe("variants", () => {
    // Testa se o input renderiza corretamente na variante `default`
    it("renders correctly with default variant", () => {
      render(<Input variant="default" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });
    // Testa se o input renderiza corretamente na variante `filled`
    it("renders correctly with filled variant", () => {
      render(<Input variant="filled" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });
    // Testa se o input renderiza corretamente na variante `success`
    it("renders correctly with success variant", () => {
      render(<Input variant="success" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });
    // Testa se o input renderiza corretamente na variante `info`
    it("renders correctly with info variant", () => {
      render(<Input variant="info" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });
    // Testa se o input renderiza corretamente na variante `warning`
    it("renders correctly with warning variant", () => {
      render(<Input variant="warning" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });
    // Testa se o input renderiza corretamente na variante `error`
    it("renders correctly with error variant", () => {
      render(<Input variant="error" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
    });

    // Testa se cada variante aplica apenas o estilo correspondente sem conflito com outras variantes
    it("applies correct styles for each variant without conflicts", () => {
      const variants = [
        "default",
        "filled",
        "success",
        "info",
        "warning",
        "error",
      ] as const;
      variants.forEach((variant) => {
        render(<Input variant={variant} />);
        const inputElement = screen.getByRole("textbox");
        expect(inputElement).toHaveClass(`input--${variant}`);
        // Verifica que não possui classes de outras variantes
        variants
          .filter((v) => v !== variant)
          .forEach((otherVariant) => {
            expect(inputElement).not.toHaveClass(`input--${otherVariant}`);
          });
      });
    });
  });

  describe("states", () => {
    // Testa se o input renderiza corretamente no estado `disabled`
    it("renders correctly when disabled", () => {
      render(<Input disabled />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toBeInTheDocument();
      expect(inputElement).toBeDisabled();
    });

    // Testa se o input renderiza corretamente no estado `focused`
    it("renders correctly when focused", async () => {
      const user = userEvent.setup();
      render(<Input />);
      const inputElement = screen.getByRole("textbox");
      await user.click(inputElement);
      expect(inputElement).toHaveFocus();
    });

    // Testa se o input renderiza corretamente no estado `hovered`
    it("renders correctly when hovered", async () => {
      const user = userEvent.setup();
      render(<Input />);
      const inputElement = screen.getByRole("textbox");
      await user.hover(inputElement);
      expect(inputElement).toHaveClass("input--hover");
    });

    // Testa se o estado 'disabled' bloqueia a digitação no input
    it("prevents typing when disabled", async () => {
      const user = userEvent.setup();
      render(<Input disabled />);
      const inputElement = screen.getByRole("textbox");
      await user.type(inputElement, "test");
      expect(inputElement).toHaveValue("");
    });

    //Testa se o estado 'disabled' bloqueia o onChange do input
    it("prevents onChange when disabled", async () => {
      const user = userEvent.setup();
      const handleChange = vi.fn();
      render(<Input disabled onChange={handleChange} />);
      const inputElement = screen.getByRole("textbox");
      await user.type(inputElement, "test");
      expect(handleChange).not.toHaveBeenCalled();
    });

    // Testa se o estado 'disabled' aplica o estilo esperado do Design System
    it("applies correct styles when disabled", () => {
      render(<Input disabled />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveClass("input--disabled");
    });

    // Testa a prioridade do 'disabled' sobre outras variantes visuais
    it("prioritizes disabled state over other variants", () => {
      render(<Input disabled variant="error" />);
      const inputElement = screen.getByRole("textbox");
      expect(inputElement).toHaveClass("input--disabled");
      expect(inputElement).not.toHaveClass("input--error");
    });
  });
  
});
