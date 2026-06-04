import type { ChangeEvent, FormEvent } from "react";
import { useEffect, useState } from "react";
import rocketWhite from "../../../assets/foguete-branco.svg";
import rocketPurple from "../../../assets/foguete-roxo.svg";
import loginPlanet from "../../../assets/login/planeta.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import starErrorIcon from "../../../assets/icons/star/star-error.svg";
import starWarningIcon from "../../../assets/icons/star/star-warning.svg";
import { login } from "../../services/auth/login";
import {
  type LoginAlertState,
  mapLoginErrorToAlert,
} from "./map-login-error";
import "./login-page.css";

export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loginAlert, setLoginAlert] = useState<LoginAlertState | null>(null);
  const [inputErrorState, setInputErrorState] = useState<
    LoginAlertState["inputState"] | undefined
  >(undefined);
  const [isAlertExiting, setIsAlertExiting] = useState(false);

  const clearLoginAlert = () => {
    setIsAlertExiting(false);
    setLoginAlert(null);
  };

  const resetLoginFeedback = () => {
    clearLoginAlert();
    setInputErrorState(undefined);
  };

  useEffect(() => {
    if (!loginAlert) {
      return;
    }

    const exitTimeoutId = window.setTimeout(() => {
      setIsAlertExiting(true);
    }, 2400);

    const timeoutId = window.setTimeout(() => {
      clearLoginAlert();
    }, 3000);

    return () => {
      window.clearTimeout(exitTimeoutId);
      window.clearTimeout(timeoutId);
    };
  }, [loginAlert]);

  const handleEmailChange = (event: ChangeEvent<HTMLInputElement>) => {
    resetLoginFeedback();
    setEmail(event.target.value);
  };

  const handlePasswordChange = (event: ChangeEvent<HTMLInputElement>) => {
    resetLoginFeedback();
    setPassword(event.target.value);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    resetLoginFeedback();
    setIsSubmitting(true);

    try {
      const response = await login({
        Email: email,
        Password: password,
      });

      void response;
      // TODO: Persistir sessao/token e redirecionar apos definicao do fluxo autenticado.
    } catch (error) {
      const mappedAlert = mapLoginErrorToAlert(error);
      setIsAlertExiting(false);
      setLoginAlert(mappedAlert);
      setInputErrorState(mappedAlert.inputState);
    } finally {
      setIsSubmitting(false);
    }
  };

  const alertIcon =
    loginAlert?.variant === "warning" ? starWarningIcon : starErrorIcon;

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
          {loginAlert ? (
            <div
              aria-live="assertive"
              className={`login-alert login-alert--${loginAlert.variant} ${
                isAlertExiting ? "login-alert--exit" : "login-alert--enter"
              }`}
              role="alert"
            >
              <img
                alt=""
                aria-hidden="true"
                className="login-alert__icon"
                src={alertIcon}
              />
              <p className="login-alert__message">{loginAlert.message}</p>
            </div>
          ) : null}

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
                  state={inputErrorState}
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
                  state={inputErrorState}
                  type="password"
                  value={password}
                />
              </div>

              <div className="login-form__actions">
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
