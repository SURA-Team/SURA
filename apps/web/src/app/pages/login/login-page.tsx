import type { FormEvent } from "react";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import "./login-page.css";

export function LoginPage() {
  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    // TODO: Integrar com o fluxo real de autenticacao.
  };

  return (
    <main className="login-page">
      <section className="login-page__visual" aria-hidden="true" />

      <section className="login-page__content" aria-labelledby="login-title">
        <div className="login-page__content-inner">
          <article className="login-card">
            <form className="login-form" onSubmit={handleSubmit}>
              <header className="login-form__header">
                <h1 id="login-title">Acesso ao sistema</h1>
              </header>

              <div className="login-form__fields">
                <Input
                  autoComplete="email"
                  id="email"
                  label="E-mail"
                  name="email"
                  placeholder="Digite seu e-mail"
                  type="email"
                />

                <Input
                  autoComplete="current-password"
                  id="password"
                  label="Senha"
                  name="password"
                  placeholder="Digite sua senha"
                  type="password"
                />
              </div>

              <div className="login-form__actions">
                <Button
                  aria-label="Acessar o sistema"
                  label="Acessar"
                  size="large"
                  type="submit"
                  variant="primary"
                />
                <a className="login-form__link" href="/esqueci-minha-senha">
                  Esqueci minha senha
                </a>
              </div>
            </form>
          </article>

          <a className="login-page__support-link" href="/ajuda">
            Precisa de ajuda?
          </a>
        </div>
      </section>
    </main>
  );
}
