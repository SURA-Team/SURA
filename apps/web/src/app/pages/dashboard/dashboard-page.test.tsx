import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  CurrentUserRequestError,
  getCurrentUser,
} from "../../services/auth/current-user";
import { refreshSession } from "../../services/auth/refresh-session";
import {
  clearAuthSession,
  getAuthSession,
  saveAuthSession,
} from "../../services/auth/session";
import { DashboardPage } from "./dashboard-page";

vi.mock("../../services/auth/current-user", () => ({
  CurrentUserRequestError: class extends Error {
    status: number;
    code?: string;
    details?: Record<string, unknown>;

    constructor(
      message: string,
      status: number,
      code?: string,
      details?: Record<string, unknown>,
    ) {
      super(message);
      this.name = "CurrentUserRequestError";
      this.status = status;
      this.code = code;
      this.details = details;
    }
  },
  getCurrentUser: vi.fn(),
}));

vi.mock("../../services/auth/refresh-session", () => ({
  refreshSession: vi.fn(),
}));

const mockedGetCurrentUser = vi.mocked(getCurrentUser);
const mockedRefreshSession = vi.mocked(refreshSession);

function createStoredSession(overrides?: Partial<Parameters<typeof saveAuthSession>[0]>) {
  return {
    AccessToken: "token",
    RefreshToken: "refresh",
    TokenType: "Bearer",
    ExpiresIn: 900,
    RefreshExpiresIn: 86400,
    SessionExpiresAt: "2026-06-17T15:00:00Z",
    SessionExpiresIn: 3600,
    ActivityPromptAfter: 2700,
    RequiresActivityConfirmation: false,
    User: {
      Id: "user-1",
      Email: "usuario@teste.com",
    },
    ...overrides,
  };
}

function createCurrentUserResponse() {
  return {
    success: true as const,
    data: {
      User: {
        Id: "user-1",
        Roles: ["admin"],
      },
      Session: {
        SessionId: "session-1",
        SessionExpiresAt: "2026-06-17T15:00:00Z",
        SessionExpiresIn: 3600,
        ActivityPromptAfter: 2700,
        RequiresActivityConfirmation: false,
      },
    },
  };
}

function createRefreshResponse() {
  return {
    success: true as const,
    data: {
      AccessToken: "novo-token",
      RefreshToken: "novo-refresh",
      TokenType: "Bearer",
      ExpiresIn: 900,
      RefreshExpiresIn: 86400,
      SessionExpiresAt: "2026-06-17T15:00:00Z",
      SessionExpiresIn: 3600,
      ActivityPromptAfter: 2700,
      RequiresActivityConfirmation: false,
    },
  };
}

describe("DashboardPage", () => {
  beforeEach(() => {
    mockedGetCurrentUser.mockReset();
    mockedRefreshSession.mockReset();
    clearAuthSession();
  });

  afterEach(() => {
    clearAuthSession();
  });

  it("redirects to login when there is no stored session", async () => {
    const navigate = vi.fn();

    render(<DashboardPage navigate={navigate} />);

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/");
    });
    expect(mockedGetCurrentUser).not.toHaveBeenCalled();
    expect(mockedRefreshSession).not.toHaveBeenCalled();
  });

  it("validates the stored session before showing the authenticated state", async () => {
    const navigate = vi.fn();

    saveAuthSession(createStoredSession());
    mockedGetCurrentUser.mockResolvedValue(createCurrentUserResponse());

    render(<DashboardPage navigate={navigate} />);

    expect(
      screen.getByRole("heading", { name: "Validando acesso..." }),
    ).toBeInTheDocument();

    expect(
      await screen.findByRole("heading", { name: "Voce esta logado." }),
    ).toBeInTheDocument();
    expect(mockedGetCurrentUser).toHaveBeenCalledWith("token", "Bearer");
    expect(mockedRefreshSession).not.toHaveBeenCalled();
    expect(navigate).not.toHaveBeenCalled();
  });

  it("uses refresh and retries validation when /auth/me returns 401", async () => {
    const navigate = vi.fn();

    saveAuthSession(createStoredSession());
    mockedGetCurrentUser
      .mockRejectedValueOnce(
        new CurrentUserRequestError("expired", 401, "AUTH_ACCESS_TOKEN_FAILED"),
      )
      .mockResolvedValueOnce(createCurrentUserResponse());
    mockedRefreshSession.mockResolvedValue(createRefreshResponse());

    render(<DashboardPage navigate={navigate} />);

    expect(
      await screen.findByRole("heading", { name: "Voce esta logado." }),
    ).toBeInTheDocument();
    expect(mockedRefreshSession).toHaveBeenCalledWith({
      RefreshToken: "refresh",
    });
    expect(mockedGetCurrentUser).toHaveBeenNthCalledWith(1, "token", "Bearer");
    expect(mockedGetCurrentUser).toHaveBeenNthCalledWith(2, "novo-token", "Bearer");
    expect(getAuthSession()).toMatchObject({
      accessToken: "novo-token",
      refreshToken: "novo-refresh",
    });
    expect(navigate).not.toHaveBeenCalled();
  });

  it("tries refresh when there is no access token but the session still has refresh token", async () => {
    const navigate = vi.fn();

    saveAuthSession(createStoredSession({ AccessToken: undefined }));
    mockedRefreshSession.mockResolvedValue(createRefreshResponse());
    mockedGetCurrentUser.mockResolvedValue(createCurrentUserResponse());

    render(<DashboardPage navigate={navigate} />);

    expect(
      await screen.findByRole("heading", { name: "Voce esta logado." }),
    ).toBeInTheDocument();
    expect(mockedRefreshSession).toHaveBeenCalledWith({
      RefreshToken: "refresh",
    });
    expect(mockedGetCurrentUser).toHaveBeenCalledWith("novo-token", "Bearer");
    expect(navigate).not.toHaveBeenCalled();
  });

  it("clears the stored session and redirects to login when refresh fails after 401", async () => {
    const navigate = vi.fn();

    saveAuthSession(createStoredSession());
    mockedGetCurrentUser.mockRejectedValue(
      new CurrentUserRequestError("expired", 401, "AUTH_ACCESS_TOKEN_FAILED"),
    );
    mockedRefreshSession.mockRejectedValue(new Error("refresh failed"));

    render(<DashboardPage navigate={navigate} />);

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/");
    });
    expect(getAuthSession()).toBeNull();
  });

  it("clears the stored session and redirects to login on non-401 validation failure", async () => {
    const navigate = vi.fn();

    saveAuthSession(createStoredSession());
    mockedGetCurrentUser.mockRejectedValue(
      new CurrentUserRequestError("forbidden", 403, "AUTH_ACCESS_FORBIDDEN"),
    );

    render(<DashboardPage navigate={navigate} />);

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/");
    });
    expect(mockedRefreshSession).not.toHaveBeenCalled();
    expect(getAuthSession()).toBeNull();
  });
});
