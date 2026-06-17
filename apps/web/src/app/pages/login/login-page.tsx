import type { ChangeEvent, FormEvent } from "react";
import { useEffect, useState } from "react";
import loginDesktopBackground from "../../../assets/login/LOGIN - DESKTOP.svg";
import loginMobileBackground from "../../../assets/login/LOGIN - MOBILE.svg";
import helpButtonIcon from "../../../assets/icons/BOTÃO PRECISA DE AJUDA.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import rocketPurple from "../../../assets/foguete-roxo.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import starErrorIcon from "../../../assets/icons/star/star-error.svg";
import starWarningIcon from "../../../assets/icons/star/star-warning.svg";
import { login } from "../../services/auth/login";
import { saveAuthSession } from "../../services/auth/session";
import {
  type LoginAlertState,
  mapLoginErrorToAlert,
} from "./map-login-error";
import "./login-page.css";

function EyeIcon() {
  return (
    <svg
      aria-hidden="true"
      fill="none"
      height="18"
      viewBox="0 0 24 24"
      width="18"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M2 12C3.9 8.6 7.4 6.5 12 6.5C16.6 6.5 20.1 8.6 22 12C20.1 15.4 16.6 17.5 12 17.5C7.4 17.5 3.9 15.4 2 12Z"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <circle cx="12" cy="12" r="3.2" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  );
}

function EyeSlashIcon() {
  return (
    <svg
      aria-hidden="true"
      fill="none"
      height="18"
      viewBox="0 0 24 24"
      width="18"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        d="M3 3L21 21"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <path
        d="M10.6 6.7C11.05 6.57 11.52 6.5 12 6.5C16.6 6.5 20.1 8.6 22 12C21.16 13.51 20.05 14.75 18.68 15.68"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <path
        d="M14.12 14.12C13.58 14.66 12.82 15 12 15C10.34 15 9 13.66 9 12C9 11.18 9.34 10.42 9.88 9.88"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <path
        d="M6.1 6.11C4.41 7.15 3.03 8.42 2 12C3.9 15.4 7.4 17.5 12 17.5C13.78 17.5 15.4 17.19 16.84 16.62"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
    </svg>
  );
}

export function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isPasswordVisible, setIsPasswordVisible] = useState(false);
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

  const handlePasswordVisibilityMouseDown = (
    event: React.MouseEvent<HTMLButtonElement>,
  ) => {
    event.preventDefault();
  };

  const togglePasswordVisibility = () => {
    setIsPasswordVisible((currentValue) => !currentValue);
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

      saveAuthSession(response.data);
      window.location.href = "/dashboard";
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
        <picture className="login-page__visual-background">
          <source media="(max-width: 1200px)" srcSet={loginMobileBackground} />
          <img alt="" src={loginDesktopBackground} />
        </picture>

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
                  rightAction={
                    <button
                      aria-label={
                        isPasswordVisible ? "Ocultar senha" : "Mostrar senha"
                      }
                      className="input-field__action"
                      disabled={isSubmitting}
                      onClick={togglePasswordVisibility}
                      onMouseDown={handlePasswordVisibilityMouseDown}
                      type="button"
                    >
                      {isPasswordVisible ? <EyeIcon /> : <EyeSlashIcon />}
                    </button>
                  }
                  state={inputErrorState}
                  type={isPasswordVisible ? "text" : "password"}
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
            <span className="login-page__support-text">Precisa de ajuda?</span>
            <img
              alt=""
              aria-hidden="true"
              className="login-page__support-icon"
              src={helpButtonIcon}
            />
          </a>
        </div>
      </section>
    </main>
  );
}
