import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { LoginPage } from "./login-page";
import { LoginRequestError } from "../../services/auth/login";
import { login } from "../../services/auth/login";
import { clearAuthSession, getAuthSession } from "../../services/auth/session";

vi.mock("../../services/auth/login", async () => {
  const actual = await vi.importActual<typeof import("../../services/auth/login")>(
    "../../services/auth/login",
  );

  return {
    ...actual,
    login: vi.fn(),
  };
});

const mockedLogin = vi.mocked(login);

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

describe("LoginPage", () => {
  beforeEach(() => {
    mockedLogin.mockReset();
  });

  afterEach(() => {
    vi.useRealTimers();
    clearAuthSession();
  });

  it("renders the initial login screen", () => {
    const { container } = render(<LoginPage />);

    expect(
      screen.getByRole("heading", { name: "Acesso ao sistema" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("E-mail")).toBeInTheDocument();
    expect(screen.getByLabelText("Senha")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Acessar o sistema" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Esqueci minha senha" }),
    ).toHaveAttribute("href", "/esqueci-minha-senha");
    expect(container.querySelector(".login-page__visual")).toBeInTheDocument();
    expect(
      container.querySelector(".login-page__visual-background img"),
    ).toBeInTheDocument();
  });

  it("allows filling email and password fields", async () => {
    const user = userEvent.setup();

    render(<LoginPage />);

    const emailInput = screen.getByLabelText("E-mail");
    const passwordInput = screen.getByLabelText("Senha");

    await user.type(emailInput, "usuario@teste.com");
    await user.type(passwordInput, "senhaTeste123");

    expect(emailInput).toHaveValue("usuario@teste.com");
    expect(passwordInput).toHaveValue("senhaTeste123");
  });

  it("toggles password visibility without losing the typed value", async () => {
    const user = userEvent.setup();

    render(<LoginPage />);

    const passwordInput = screen.getByLabelText("Senha");
    const toggleButton = screen.getByRole("button", { name: "Mostrar senha" });

    expect(passwordInput).toHaveAttribute("type", "password");

    await user.type(passwordInput, "senhaTeste123");
    await user.click(toggleButton);

    expect(passwordInput).toHaveAttribute("type", "text");
    expect(passwordInput).toHaveValue("senhaTeste123");
    expect(
      screen.getByRole("button", { name: "Ocultar senha" }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Ocultar senha" }));

    expect(passwordInput).toHaveAttribute("type", "password");
    expect(passwordInput).toHaveValue("senhaTeste123");
  });

  it("submits login with the current credentials", async () => {
    const user = userEvent.setup();

    mockedLogin.mockResolvedValue({
      success: true,
      data: {
        AccessToken: "token",
        RefreshToken: "refresh",
        TokenType: "Bearer",
        ExpiresIn: 900,
        RefreshExpiresIn: 86400,
        SessionExpiresAt: "2026-06-04T12:00:00Z",
        SessionExpiresIn: 3600,
        ActivityPromptAfter: 2700,
        RequiresActivityConfirmation: false,
        User: {
          Id: "user-1",
          Email: "usuario@teste.com",
        },
      },
    });

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");
    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    await waitFor(() => {
      expect(mockedLogin).toHaveBeenCalledWith({
        Email: "usuario@teste.com",
        Password: "senhaTeste123",
      });
    });

    expect(getAuthSession()).toMatchObject({
      accessToken: "token",
      refreshToken: "refresh",
      tokenType: "Bearer",
    });
  });

  it("keeps the submit button disabled and prevents repeated submits while loading", async () => {
    const user = userEvent.setup();
    const deferred = createDeferredPromise<Awaited<ReturnType<typeof login>>>();

    mockedLogin.mockReturnValue(deferred.promise);

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");

    const submitButton = screen.getByRole("button", {
      name: "Acessar o sistema",
    });

    await user.click(submitButton);

    expect(
      screen.getByRole("button", { name: "Acessar o sistema" }),
    ).toBeDisabled();
    expect(screen.getByText("Acessando...")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    expect(mockedLogin).toHaveBeenCalledTimes(1);

    deferred.resolve({
      success: true,
      data: {
        AccessToken: "token",
        RefreshToken: "refresh",
        TokenType: "Bearer",
        ExpiresIn: 900,
        RefreshExpiresIn: 86400,
        SessionExpiresAt: "2026-06-04T12:00:00Z",
        SessionExpiresIn: 3600,
        ActivityPromptAfter: 2700,
        RequiresActivityConfirmation: false,
      },
    });

    await waitFor(() => {
      expect(
        screen.getByRole("button", { name: "Acessar o sistema" }),
      ).not.toBeDisabled();
    });
  });

  it("shows a danger alert and error state for invalid credentials", async () => {
    const user = userEvent.setup();

    mockedLogin.mockRejectedValue(
      new LoginRequestError(
        "Nao foi possivel autenticar com as credenciais informadas.",
        401,
        "AUTH_LOGIN_FAILED",
      ),
    );

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");
    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    const alert = await screen.findByRole("alert");
    const emailInput = screen.getByLabelText("E-mail");
    const passwordInput = screen.getByLabelText("Senha");

    expect(alert).toHaveTextContent("Usuario ou senha invalidos.");
    expect(alert).toHaveClass("login-alert--danger");
    expect(emailInput).toHaveClass("input--state-error");
    expect(passwordInput).toHaveClass("input--state-error");
  });

  it("shows a warning alert and warning state for inactive users", async () => {
    const user = userEvent.setup();

    mockedLogin.mockRejectedValue(
      new LoginRequestError(
        "Inactive user",
        403,
        "AUTH_INACTIVE_USER",
      ),
    );

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");
    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    const alert = await screen.findByRole("alert");
    const emailInput = screen.getByLabelText("E-mail");
    const passwordInput = screen.getByLabelText("Senha");

    expect(alert).toHaveTextContent(
      "Este usuario nao possui acesso ativo ao sistema. Verificar o status do cadastro com o suporte.",
    );
    expect(alert).toHaveClass("login-alert--warning");
    expect(emailInput).toHaveClass("input--state-warning");
    expect(passwordInput).toHaveClass("input--state-warning");
  });

  it("shows a friendly fallback message for unexpected errors", async () => {
    const user = userEvent.setup();

    mockedLogin.mockRejectedValue(new Error("socket hang up"));

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");
    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    const alert = await screen.findByRole("alert");

    expect(alert).toHaveTextContent(
      "Nao foi possivel realizar o login. Tente novamente em instantes.",
    );
    expect(alert).not.toHaveTextContent("socket hang up");
  });

  it("clears the alert and input error state when the user changes a field after an error", async () => {
    const user = userEvent.setup();

    mockedLogin.mockRejectedValue(
      new LoginRequestError(
        "Nao foi possivel autenticar com as credenciais informadas.",
        401,
        "AUTH_LOGIN_FAILED",
      ),
    );

    render(<LoginPage />);

    await user.type(screen.getByLabelText("E-mail"), "usuario@teste.com");
    await user.type(screen.getByLabelText("Senha"), "senhaTeste123");
    await user.click(screen.getByRole("button", { name: "Acessar o sistema" }));

    await screen.findByRole("alert");

    const emailInput = screen.getByLabelText("E-mail");
    expect(emailInput).toHaveClass("input--state-error");

    await user.type(emailInput, "a");

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(emailInput).not.toHaveClass("input--state-error");
    expect(screen.getByLabelText("Senha")).not.toHaveClass("input--state-error");
  });

  it(
    "dismisses only the alert after 3 seconds while keeping the input visual state",
    async () => {
      const user = userEvent.setup();

      mockedLogin.mockRejectedValue(
        new LoginRequestError(
          "Nao foi possivel autenticar com as credenciais informadas.",
          401,
          "AUTH_LOGIN_FAILED",
        ),
      );

      render(<LoginPage />);

      const emailInput = screen.getByLabelText("E-mail");
      const passwordInput = screen.getByLabelText("Senha");

      await user.type(emailInput, "usuario@teste.com");
      await user.type(passwordInput, "senhaTeste123");
      await user.click(
        screen.getByRole("button", { name: "Acessar o sistema" }),
      );

      expect(await screen.findByRole("alert")).toBeInTheDocument();
      expect(emailInput).toHaveClass("input--state-error");
      expect(passwordInput).toHaveClass("input--state-error");

      await new Promise((resolve) => {
        window.setTimeout(resolve, 3200);
      });

      await waitFor(() => {
        expect(screen.queryByRole("alert")).not.toBeInTheDocument();
      });

      expect(emailInput).toHaveClass("input--state-error");
      expect(passwordInput).toHaveClass("input--state-error");
    },
    10000,
  );
});
