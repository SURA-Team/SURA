import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { resetPassword } from "../../services/auth/reset-password";
import { ResetPasswordPage } from "./reset-password-page";

vi.mock("../../services/auth/reset-password", () => ({
  resetPassword: vi.fn(),
}));

const mockedResetPassword = vi.mocked(resetPassword);

const successResponse = {
  success: true,
  data: {
    Message: "Senha redefinida com sucesso.",
  },
} as const;

function createDeferredPromise<T>() {
  let resolve!: (value: T | PromiseLike<T>) => void;
  let reject!: (reason?: unknown) => void;

  const promise = new Promise<T>((promiseResolve, promiseReject) => {
    resolve = promiseResolve;
    reject = promiseReject;
  });

  return { promise, resolve, reject };
}

async function fillAndSubmit(
  newPassword: string,
  confirmPassword: string,
) {
  const user = userEvent.setup();

  await user.type(screen.getByLabelText("Nova senha"), newPassword);
  await user.type(screen.getByLabelText("Confirmar nova senha"), confirmPassword);
  await user.click(screen.getByRole("button", { name: "Salvar nova senha" }));

  return user;
}

describe("ResetPasswordPage", () => {
  let navigateMock: ReturnType<typeof vi.fn<(path: string) => void>>;

  beforeEach(() => {
    navigateMock = vi.fn<(path: string) => void>();
    mockedResetPassword.mockReset();
    window.history.pushState({}, "", "/reset-password?token=test-token-abc");
  });

  afterEach(() => {
    window.history.pushState({}, "", "/");
  });

  it("renders the reset password form with heading, fields, rules and submit button", () => {
    const { container } = render(<ResetPasswordPage navigate={navigateMock} />);

    expect(screen.getByText("Criar nova senha")).toBeInTheDocument();
    expect(screen.getByText("Criar senha")).toBeInTheDocument();
    expect(screen.getByLabelText("Nova senha")).toBeInTheDocument();
    expect(screen.getByLabelText("Confirmar nova senha")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Salvar nova senha" }),
    ).toBeInTheDocument();
    expect(screen.getByText("No mínimo 8 caracteres")).toBeInTheDocument();
    expect(screen.getByText("Pelo menos 1 letra maiúscula")).toBeInTheDocument();
    expect(screen.getByText("Pelo menos 1 número")).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__background img"),
    ).toBeInTheDocument();
    expect(
      container.querySelector(".forgot-password-page__brand-mark"),
    ).toBeInTheDocument();
  });

  it("reads the token from the URL query string and includes it in the request", async () => {
    mockedResetPassword.mockResolvedValue(successResponse);

    render(<ResetPasswordPage navigate={navigateMock} />);

    await fillAndSubmit("ValidPass1", "ValidPass1");

    await waitFor(() => {
      expect(mockedResetPassword).toHaveBeenCalledWith({
        ResetToken: "test-token-abc",
        NewPassword: "ValidPass1",
      });
    });
  });

  it("shows an invalid link error when the token is absent from the URL", () => {
    window.history.pushState({}, "", "/reset-password");

    render(<ResetPasswordPage navigate={navigateMock} />);

    expect(screen.getByText("Link inválido ou expirado")).toBeInTheDocument();
    expect(screen.queryByLabelText("Nova senha")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Confirmar nova senha")).not.toBeInTheDocument();
  });

  it("keeps the submit button disabled when the password is shorter than 8 characters", async () => {
    const user = userEvent.setup();

    render(<ResetPasswordPage navigate={navigateMock} />);

    await user.type(screen.getByLabelText("Nova senha"), "Abc1");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "Abc1");

    expect(
      screen.getByRole("button", { name: "Salvar nova senha" }),
    ).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Salvar nova senha" }));
    expect(mockedResetPassword).not.toHaveBeenCalled();
  });

  it("keeps the submit button disabled when the password has no uppercase letter", async () => {
    const user = userEvent.setup();

    render(<ResetPasswordPage navigate={navigateMock} />);

    await user.type(screen.getByLabelText("Nova senha"), "abcdefgh1");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "abcdefgh1");

    expect(
      screen.getByRole("button", { name: "Salvar nova senha" }),
    ).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Salvar nova senha" }));
    expect(mockedResetPassword).not.toHaveBeenCalled();
  });

  it("keeps the submit button disabled when the password has no number", async () => {
    const user = userEvent.setup();

    render(<ResetPasswordPage navigate={navigateMock} />);

    await user.type(screen.getByLabelText("Nova senha"), "Abcdefgh");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "Abcdefgh");

    expect(
      screen.getByRole("button", { name: "Salvar nova senha" }),
    ).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Salvar nova senha" }));
    expect(mockedResetPassword).not.toHaveBeenCalled();
  });

  it("keeps the submit button disabled when the passwords do not match", async () => {
    const user = userEvent.setup();

    render(<ResetPasswordPage navigate={navigateMock} />);

    await user.type(screen.getByLabelText("Nova senha"), "ValidPass1");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "DifferentPass1");

    expect(
      screen.getByRole("button", { name: "Salvar nova senha" }),
    ).toBeDisabled();
    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(mockedResetPassword).not.toHaveBeenCalled();
  });

  it("submits the correct payload with ResetToken and NewPassword", async () => {
    mockedResetPassword.mockResolvedValue(successResponse);

    render(<ResetPasswordPage navigate={navigateMock} />);

    await fillAndSubmit("SecurePass1", "SecurePass1");

    await waitFor(() => {
      expect(mockedResetPassword).toHaveBeenCalledTimes(1);
      expect(mockedResetPassword).toHaveBeenCalledWith({
        ResetToken: "test-token-abc",
        NewPassword: "SecurePass1",
      });
    });
  });

  it("keeps the submit button disabled and prevents repeated submits while loading", async () => {
    const user = userEvent.setup();
    const deferred =
      createDeferredPromise<Awaited<ReturnType<typeof resetPassword>>>();

    mockedResetPassword.mockReturnValue(deferred.promise);

    render(<ResetPasswordPage navigate={navigateMock} />);

    await user.type(screen.getByLabelText("Nova senha"), "ValidPass1");
    await user.type(screen.getByLabelText("Confirmar nova senha"), "ValidPass1");
    await user.click(screen.getByRole("button", { name: "Salvar nova senha" }));

    // While submitting the label changes to "Salvando..." and the button is disabled
    expect(screen.getByText("Salvando...")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Salvando..." })).toBeDisabled();

    // Clicking the disabled button again must not trigger a second call
    await user.click(screen.getByRole("button", { name: "Salvando..." }));
    expect(mockedResetPassword).toHaveBeenCalledTimes(1);

    deferred.resolve(successResponse);

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith("/");
    });
  });

  it("redirects to login after a successful reset", async () => {
    mockedResetPassword.mockResolvedValue(successResponse);

    render(<ResetPasswordPage navigate={navigateMock} />);

    await fillAndSubmit("ValidPass1", "ValidPass1");

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith("/");
    });
  });

  it("shows an error message when the API call fails without exposing internal details", async () => {
    mockedResetPassword.mockRejectedValue(new Error("token expired"));

    render(<ResetPasswordPage navigate={navigateMock} />);

    await fillAndSubmit("ValidPass1", "ValidPass1");

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Não foi possível redefinir a senha.");
    expect(alert).not.toHaveTextContent("token expired");
    expect(navigateMock).not.toHaveBeenCalled();
  });
});
