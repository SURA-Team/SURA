import { render, screen } from "@testing-library/react";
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
        "informe seu e-mail cadastrado ou numero de telefone para receber o link de redefinição e concluir o acesso com segurança.",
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
});
