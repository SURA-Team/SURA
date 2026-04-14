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
});
