import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ForgotPasswordPage } from "./forgot-password-page";

describe("ForgotPasswordPage", () => {
  it("renders the initial password recovery screen", () => {
    const { container } = render(<ForgotPasswordPage />);

    expect(
      screen.getByRole("heading", {
        name: "Sua conta está a um passo de voltar.",
      }),
    ).toBeInTheDocument();
    expect(screen.queryByText("SURA")).not.toBeInTheDocument();
    expect(
      screen.getByText(
        /informe seu e-mail cadastrado/i,
      ),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__background img"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__background source"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__brand-mark"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__rocket"),
    ).not.toBeInTheDocument();
  });

  it("renders the recovery form controls", () => {
    const { container } = render(<ForgotPasswordPage />);

    expect(screen.getByText("Redefinir sua senha")).toBeInTheDocument();
    expect(screen.getByText("Redefinir Senha")).toBeInTheDocument();
    expect(
      screen.getByText(/Informe seu e-mail cadastrado /i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Informe o e-mail cadastrado/i),
    ).toBeInTheDocument();
    expect(
      screen.getByLabelText("E-mail"),
    ).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText("Digite seu e-mail"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Voltar ao login" }),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__mobile-back"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-form__controls"),
    ).not.toBeInTheDocument();
  });

  it("allows typing in the recovery contact field", async () => {
    const user = userEvent.setup();

    render(<ForgotPasswordPage />);

    const contactInput = screen.getByLabelText("E-mail");

    await user.type(contactInput, "usuario@teste.com");

    expect(contactInput).toHaveValue("usuario@teste.com");
  });
});
