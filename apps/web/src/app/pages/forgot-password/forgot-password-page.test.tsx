import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { forgotPassword } from "../../services/auth/forgot-password";
import { ForgotPasswordPage } from "./forgot-password-page";

vi.mock("../../services/auth/forgot-password", () => ({
  forgotPassword: vi.fn(),
}));

const mockedForgotPassword = vi.mocked(forgotPassword);

const successResponse = {
  success: true,
  data: {
    Message:
      "Se o e-mail estiver cadastrado, enviaremos instrucoes para redefinir a senha.",
  },
} as const;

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

async function submitForgotPassword(email = "usuario@teste.com") {
  const user = userEvent.setup();

  await user.type(screen.getByRole("textbox"), email);
  await user.click(
    screen.getByRole("button", { name: "Enviar link de redefinicao" }),
  );

  return user;
}

describe("ForgotPasswordPage", () => {
  beforeEach(() => {
    mockedForgotPassword.mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
    window.history.pushState({}, "", "/");
  });

  it("renders the initial password recovery screen", () => {
    const { container } = render(<ForgotPasswordPage />);

    expect(
      screen.getByRole("heading", {
        name: "Sua conta esta a um passo de voltar.",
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
    expect(screen.getByLabelText("E-mail")).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toHaveAttribute(
      "placeholder",
      expect.stringContaining("Digite seu e-mail"),
    );
    expect(
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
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
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
    );

    expect(mockedForgotPassword).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Informe seu e-mail para receber o link de redefinicao.",
    );
    expect(screen.getByRole("textbox")).toHaveClass("input--state-error");
  });

  it("submits the typed email and shows the confirmation screen after success", async () => {
    mockedForgotPassword.mockResolvedValue(successResponse);

    render(<ForgotPasswordPage />);

    await submitForgotPassword();

    await waitFor(() => {
      expect(mockedForgotPassword).toHaveBeenCalledWith({
        Email: "usuario@teste.com",
      });
    });

    expect(
      await screen.findByRole("heading", { name: /Enviamos seu link/i }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Proximos passos")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Reenviar link" }),
    ).toHaveTextContent("Reenviar link (30s)");
    expect(
      screen.getByRole("button", { name: "Reenviar link" }),
    ).toBeDisabled();
  });

  it("keeps the submit button disabled and prevents repeated submits while loading", async () => {
    const user = userEvent.setup();
    const deferred = createDeferredPromise<Awaited<ReturnType<typeof forgotPassword>>>();

    mockedForgotPassword.mockReturnValue(deferred.promise);

    render(<ForgotPasswordPage />);

    await user.type(screen.getByRole("textbox"), "usuario@teste.com");

    const submitButton = screen.getByRole("button", {
      name: "Enviar link de redefinicao",
    });

    await user.click(submitButton);

    expect(
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
    ).toBeDisabled();
    expect(screen.getByText("Enviando...")).toBeInTheDocument();

    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
    );

    expect(mockedForgotPassword).toHaveBeenCalledTimes(1);

    deferred.resolve(successResponse);

    expect(
      await screen.findByRole("heading", { name: /Enviamos seu link/i }),
    ).toBeInTheDocument();
  });

  it("shows a friendly error when the request fails", async () => {
    const user = userEvent.setup();

    mockedForgotPassword.mockRejectedValue(new Error("network error"));

    render(<ForgotPasswordPage />);

    await user.type(screen.getByRole("textbox"), "usuario@teste.com");
    await user.click(
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
    );

    const alert = await screen.findByRole("alert");

    expect(alert).toHaveTextContent(
      "Nao foi possivel enviar o link de redefinicao. Tente novamente em instantes.",
    );
    expect(alert).not.toHaveTextContent("network error");
    expect(screen.getByRole("textbox")).toHaveClass("input--state-error");
  });

  it("reenables resend after 30 seconds and resends using the stored email", async () => {
    vi.useFakeTimers();

    mockedForgotPassword.mockResolvedValue(successResponse);

    render(<ForgotPasswordPage resendCooldownSeconds={1} />);

    fireEvent.change(screen.getByRole("textbox"), {
      target: { value: "usuario@teste.com" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Enviar link de redefinicao" }),
    );

    await act(async () => {
      await Promise.resolve();
    });

    expect(
      screen.getByRole("heading", { name: /Enviamos seu link/i }),
    ).toBeInTheDocument();

    const resendButton = screen.getByRole("button", { name: "Reenviar link" });

    expect(resendButton).toBeDisabled();
    expect(resendButton).toHaveTextContent("Reenviar link (1s)");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1000);
    });

    expect(resendButton).not.toBeDisabled();

    fireEvent.click(resendButton);

    await act(async () => {
      await Promise.resolve();
    });

    expect(mockedForgotPassword).toHaveBeenCalledTimes(2);
    expect(mockedForgotPassword).toHaveBeenLastCalledWith({
      Email: "usuario@teste.com",
    });
    expect(resendButton).toHaveTextContent("Reenviar link (1s)");
    expect(resendButton).toBeDisabled();
  });

  it("keeps the confirmation action order as resend first and back second", async () => {
    mockedForgotPassword.mockResolvedValue(successResponse);

    render(<ForgotPasswordPage />);

    await submitForgotPassword();

    await screen.findByRole("heading", { name: /Enviamos seu link/i });

    const buttons = screen.getAllByRole("button");
    const actionLabels = buttons
      .map((button) => button.textContent)
      .filter((label) => label?.includes("link") || label?.includes("login"));

    expect(actionLabels).toEqual(["Reenviar link (30s)", "Voltar ao login"]);
  });

  it("renders the back to login action on the confirmation screen", async () => {
    mockedForgotPassword.mockResolvedValue(successResponse);
    window.history.pushState({}, "", "/esqueci-minha-senha");

    render(<ForgotPasswordPage />);

    await submitForgotPassword();
    await screen.findByRole("heading", { name: /Enviamos seu link/i });

    expect(
      screen.getByRole("button", { name: "Voltar ao login" }),
    ).toBeInTheDocument();
  });
});
