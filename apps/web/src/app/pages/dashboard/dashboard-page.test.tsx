import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getCurrentUser } from "../../services/auth/current-user";
import {
  clearAuthSession,
  getAuthSession,
  saveAuthSession,
} from "../../services/auth/session";
import { DashboardPage } from "./dashboard-page";

vi.mock("../../services/auth/current-user", () => ({
  getCurrentUser: vi.fn(),
}));

const mockedGetCurrentUser = vi.mocked(getCurrentUser);

describe("DashboardPage", () => {
  beforeEach(() => {
    mockedGetCurrentUser.mockReset();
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
  });

  it("validates the stored session before showing the authenticated state", async () => {
    const navigate = vi.fn();

    saveAuthSession({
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
    });

    mockedGetCurrentUser.mockResolvedValue({
      success: true,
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
    });

    render(<DashboardPage navigate={navigate} />);

    expect(
      screen.getByRole("heading", { name: "Validando acesso..." }),
    ).toBeInTheDocument();

    expect(
      await screen.findByRole("heading", { name: "Voce esta logado." }),
    ).toBeInTheDocument();
    expect(mockedGetCurrentUser).toHaveBeenCalledWith("token", "Bearer");
    expect(navigate).not.toHaveBeenCalled();
  });

  it("clears the stored session and redirects to login when validation fails", async () => {
    const navigate = vi.fn();

    saveAuthSession({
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
    });

    mockedGetCurrentUser.mockRejectedValue(new Error("unauthorized"));

    render(<DashboardPage navigate={navigate} />);

    await waitFor(() => {
      expect(navigate).toHaveBeenCalledWith("/");
    });
    expect(getAuthSession()).toBeNull();
  });
});
