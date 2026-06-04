import type { ChangeEvent, FormEvent } from "react";
import { useState } from "react";
import rocketWhite from "../../../assets/foguete-branco.svg";
import rocketPurple from "../../../assets/foguete-roxo.svg";
import loginPlanet from "../../../assets/login/planeta.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import { login, LoginRequestError } from "../../services/auth/login";
import "./login-page.css";

export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleEmailChange = (event: ChangeEvent<HTMLInputElement>) => {
    setEmail(event.target.value);
  };

  const handlePasswordChange = (event: ChangeEvent<HTMLInputElement>) => {
    setPassword(event.target.value);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      const response = await login({
        Email: email,
        Password: password,
      });

      void response;
      // TODO: Persistir sessao/token e redirecionar apos definicao do fluxo autenticado.
    } catch (error) {
      if (error instanceof LoginRequestError) {
        setErrorMessage("E-mail ou senha invalidos.");
      } else {
        setErrorMessage("Nao foi possivel realizar o login. Tente novamente.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="login-page">
      <section className="login-page__visual" aria-hidden="true">
        <div className="login-page__visual-inner">
          <div className="login-page__welcome-row">
            <img
              alt=""
              aria-hidden="true"
              className="login-page__rocket"
              src={rocketWhite}
            />

            <div className="login-page__welcome">
              <strong className="login-page__welcome-title">BEM-VINDO!</strong>
            </div>
          </div>

          <img
            alt=""
            aria-hidden="true"
            className="login-page__rocket-mobile"
            src={rocketPurple}
          />

          <img
            alt=""
            aria-hidden="true"
            className="login-page__planet"
            src={loginPlanet}
          />
        </div>
      </section>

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
                  disabled={isSubmitting}
                  id="email"
                  label="E-mail"
                  name="email"
                  onChange={handleEmailChange}
                  placeholder="Digite seu e-mail"
                  type="email"
                  value={email}
                />

                <Input
                  autoComplete="current-password"
                  disabled={isSubmitting}
                  id="password"
                  label="Senha"
                  name="password"
                  onChange={handlePasswordChange}
                  placeholder="Digite sua senha"
                  type="password"
                  value={password}
                />
              </div>

              <div className="login-form__actions">
                {errorMessage ? (
                  <p className="login-form__error" role="alert">
                    {errorMessage}
                  </p>
                ) : null}
                <Button
                  aria-label="Acessar o sistema"
                  disabled={isSubmitting}
                  label={isSubmitting ? "Acessando..." : "Acessar"}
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
