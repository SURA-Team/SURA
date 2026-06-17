import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import App from "./App";
import { clearAuthSession } from "./app/services/auth/session";

describe("App", () => {
  afterEach(() => {
    clearAuthSession();
    window.history.pushState({}, "", "/");
  });

  it("renders the login page at the root route", () => {
    window.history.pushState({}, "", "/");

    render(<App />);

    expect(
      screen.getByRole("heading", { name: "Acesso ao sistema" }),
    ).toBeInTheDocument();
  });

  it("renders the forgot password page at its route", () => {
    window.history.pushState({}, "", "/esqueci-minha-senha");

    render(<App />);

    expect(
      screen.getByRole("heading", {
        name: "Sua conta esta a um passo de voltar.",
      }),
    ).toBeInTheDocument();
  });

  it("renders the login page when the user opens dashboard without authentication", () => {
    window.history.pushState({}, "", "/dashboard");

    render(<App />);

    expect(
      screen.getByRole("heading", { name: "Acesso ao sistema" }),
    ).toBeInTheDocument();
  });
});
