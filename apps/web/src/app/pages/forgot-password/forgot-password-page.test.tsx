import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { forgotPassword } from "../../services/auth/forgot-password";
import { ForgotPasswordPage } from "./forgot-password-page";

vi.mock("../../services/auth/forgot-password", () => ({
  forgotPassword: vi.fn(),
}));

const mockedForgotPassword = vi.mocked(forgotPassword);

function createDeferredPromise<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  let reject!: (reason?: unknown) => void;

  const promise = new Promise<T>((promiseResolve, promiseReject) => {
    resolve = promiseResolve;
    reject = promiseReject;
  });

  return {
    promise,
    reject,
    resolve,
  };
}

describe("ForgotPasswordPage", () => {
  beforeEach(() => {
    mockedForgotPassword.mockReset();
  });

  it("renders the initial password recovery screen", () => {
    const { container } = render(<ForgotPasswordPage />);

    expect(
      screen.getByRole("heading", {
        name: "Sua conta está a um passo de voltar.",
      }),
    ).toBeInTheDocument();
    expect(screen.queryByText("SURA")).not.toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__copy p"),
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
      container.querySelector(".forgot-password-form__description-desktop"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-form__description-mobile"),
    ).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toHaveAttribute(
      "placeholder",
      expect.stringContaining("Digite seu e-mail"),
    );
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

    const contactInput = screen.getByRole("textbox");

    await user.type(contactInput, "usuario@teste.com");

    expect(contactInput).toHaveValue("usuario@teste.com");
  });

  it("does not submit when the email field is empty", async () => {
    const user = userEvent.setup();

    render(<ForgotPasswordPage />);

    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    );

    expect(mockedForgotPassword).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Informe seu e-mail para receber o link de redefinição.",
    );
    expect(screen.getByRole("textbox")).toHaveClass("input--state-error");
  });

  it("submits the typed email to the forgot password endpoint service", async () => {
    const user = userEvent.setup();

    mockedForgotPassword.mockResolvedValue({
      success: true,
      data: {
        Message:
          "Se o e-mail estiver cadastrado, enviaremos instrucoes para redefinir a senha.",
      },
    });

    render(<ForgotPasswordPage />);

    await user.type(screen.getByRole("textbox"), "usuario@teste.com");
    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    );

    await waitFor(() => {
      expect(mockedForgotPassword).toHaveBeenCalledWith({
        Email: "usuario@teste.com",
      });
    });
    expect(await screen.findByRole("status")).toHaveTextContent(
      "Se o e-mail estiver cadastrado, enviaremos instruções para redefinir a senha.",
    );
  });

  it("keeps the submit button disabled and prevents repeated submits while loading", async () => {
    const user = userEvent.setup();
    const deferred = createDeferredPromise<Awaited<ReturnType<typeof forgotPassword>>>();

    mockedForgotPassword.mockReturnValue(deferred.promise);

    render(<ForgotPasswordPage />);

    await user.type(screen.getByRole("textbox"), "usuario@teste.com");

    const submitButton = screen.getByRole("button", {
      name: "Enviar link de redefinição",
    });

    await user.click(submitButton);

    expect(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    ).toBeDisabled();
    expect(screen.getByText("Enviando...")).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    );

    expect(mockedForgotPassword).toHaveBeenCalledTimes(1);

    deferred.resolve({
      success: true,
      data: {
        Message:
          "Se o e-mail estiver cadastrado, enviaremos instrucoes para redefinir a senha.",
      },
    });

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Enviar link de redefinição" }),
      ).not.toBeDisabled();
    });
  });

  it("shows a friendly error when the request fails", async () => {
    const user = userEvent.setup();

    mockedForgotPassword.mockRejectedValue(new Error("network error"));

    render(<ForgotPasswordPage />);

    await user.type(screen.getByRole("textbox"), "usuario@teste.com");
    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinição" }),
    );

    const alert = await screen.findByRole("alert");

    expect(alert).toHaveTextContent(
      "Não foi possível enviar o link de redefinição. Tente novamente em instantes.",
    );
    expect(alert).not.toHaveTextContent("network error");
    expect(screen.getByRole("textbox")).toHaveClass("input--state-error");
  });
});
