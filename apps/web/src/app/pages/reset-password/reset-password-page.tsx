import type { ChangeEvent, FormEvent } from "react";
import { useState } from "react";
import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import backButtonIcon from "../../../assets/icons/BOTÃO VOLTAR.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import { resetPassword } from "../../services/auth/reset-password";
import "./reset-password-page.css";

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

function validatePassword(password: string) {
  return {
    hasMinLength: password.length >= 8,
    hasUppercase: /[A-Z]/.test(password),
    hasNumber: /[0-9]/.test(password),
  };
}

type ResetPasswordPageProps = {
  navigate?: (path: string) => void;
};

export function ResetPasswordPage({
  navigate = (path) => {
    window.location.href = path;
  },
}: ResetPasswordPageProps = {}) {
  const [token] = useState(
    () => new URLSearchParams(window.location.search).get("token") ?? "",
  );
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [confirmTouched, setConfirmTouched] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const rules = validatePassword(newPassword);
  const allRulesMet = rules.hasMinLength && rules.hasUppercase && rules.hasNumber;
  const passwordsMatch = newPassword === confirmPassword;
  const canSubmit =
    !!token && allRulesMet && passwordsMatch && confirmPassword.length > 0;
  const confirmError =
    confirmTouched && confirmPassword.length > 0 && !passwordsMatch;

  const handleNewPasswordChange = (event: ChangeEvent<HTMLInputElement>) => {
    setErrorMessage(null);
    setNewPassword(event.target.value);
  };

  const handleConfirmPasswordChange = (event: ChangeEvent<HTMLInputElement>) => {
    setConfirmTouched(true);
    setConfirmPassword(event.target.value);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!canSubmit || isSubmitting) {
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);

    try {
      await resetPassword({ ResetToken: token, NewPassword: newPassword });
      navigate("/");
    } catch {
      setErrorMessage(
        "Não foi possível redefinir a senha. O link pode ter expirado ou já ter sido utilizado.",
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const renderIntroCopy = () => (
    <div className="forgot-password-page__copy">
      <h1 id="reset-password-intro-title">
        Crie uma senha segura para sua conta.
      </h1>
      <p>
        Escolha uma nova senha forte para proteger o acesso ao sistema SURA com
        segurança.
      </p>
    </div>
  );

  const renderInvalidLink = () => (
    <div className="reset-password-form">
      <header className="reset-password-form__header">
        <h2 id="reset-password-form-title">Link inválido ou expirado</h2>
        <p>
          Este link de redefinição é inválido ou já expirou. Solicite um novo
          link na página de recuperação de senha.
        </p>
      </header>
      <div className="reset-password-form__actions">
        <Button
          label="Voltar ao login"
          onClick={() => navigate("/")}
          size="medium"
          type="button"
          variant="primary"
        />
      </div>
    </div>
  );

  const renderForm = () => (
    <form className="reset-password-form" onSubmit={handleSubmit}>
      <header className="reset-password-form__header">
        <h2 id="reset-password-form-title">
          <span className="reset-password-form__title-desktop">
            Criar nova senha
          </span>
          <span className="reset-password-form__title-mobile">
            Criar senha
          </span>
        </h2>
        <p className="reset-password-form__description-desktop">
          Escolha uma senha segura para o seu acesso ao SURA.
        </p>
        <p className="reset-password-form__description-mobile">
          Escolha uma senha segura.
        </p>
      </header>

      <div
        aria-label="Requisitos de senha"
        className="reset-password-form__rules"
      >
        <p className="reset-password-form__rules-title">
          A nova senha deve conter
        </p>
        <ul aria-live="polite" className="reset-password-form__rules-list">
          <li
            className={`reset-password-form__rule${
              rules.hasMinLength ? " reset-password-form__rule--met" : ""
            }`}
          >
            <span aria-hidden="true" className="reset-password-form__rule-dot" />
            No mínimo 8 caracteres
          </li>
          <li
            className={`reset-password-form__rule${
              rules.hasUppercase ? " reset-password-form__rule--met" : ""
            }`}
          >
            <span aria-hidden="true" className="reset-password-form__rule-dot" />
            Pelo menos 1 letra maiúscula
          </li>
          <li
            className={`reset-password-form__rule${
              rules.hasNumber ? " reset-password-form__rule--met" : ""
            }`}
          >
            <span aria-hidden="true" className="reset-password-form__rule-dot" />
            Pelo menos 1 número
          </li>
        </ul>
      </div>

      <Input
        autoComplete="new-password"
        disabled={isSubmitting}
        id="reset-password-new"
        label="Nova senha"
        name="newPassword"
        onChange={handleNewPasswordChange}
        placeholder="Digite sua nova senha"
        rightAction={
          <button
            aria-label={showNewPassword ? "Ocultar senha" : "Mostrar senha"}
            className="input-field__action"
            disabled={isSubmitting}
            onClick={() => setShowNewPassword((v) => !v)}
            onMouseDown={(e) => e.preventDefault()}
            type="button"
          >
            {showNewPassword ? <EyeIcon /> : <EyeSlashIcon />}
          </button>
        }
        size="medium"
        type={showNewPassword ? "text" : "password"}
        value={newPassword}
      />

      <div className="reset-password-form__confirm-wrapper">
        <Input
          autoComplete="new-password"
          disabled={isSubmitting}
          id="reset-password-confirm"
          label="Confirmar nova senha"
          name="confirmPassword"
          onChange={handleConfirmPasswordChange}
          placeholder="Confirme sua nova senha"
          rightAction={
            <button
              aria-label={showConfirmPassword ? "Ocultar senha" : "Mostrar senha"}
              className="input-field__action"
              disabled={isSubmitting}
              onClick={() => setShowConfirmPassword((v) => !v)}
              onMouseDown={(e) => e.preventDefault()}
              type="button"
            >
              {showConfirmPassword ? <EyeIcon /> : <EyeSlashIcon />}
            </button>
          }
          size="medium"
          state={confirmError ? "error" : undefined}
          type={showConfirmPassword ? "text" : "password"}
          value={confirmPassword}
        />
        {confirmError ? (
          <p aria-live="polite" className="reset-password-form__confirm-error">
            As senhas não coincidem.
          </p>
        ) : null}
      </div>

      {errorMessage ? (
        <p
          className="reset-password-form__feedback reset-password-form__feedback--error"
          role="alert"
        >
          {errorMessage}
        </p>
      ) : null}

      <div className="reset-password-form__actions">
        <Button
          disabled={!canSubmit || isSubmitting}
          label={isSubmitting ? "Salvando..." : "Salvar nova senha"}
          loading={isSubmitting}
          size="medium"
          type="submit"
          variant="primary"
        />
      </div>
    </form>
  );

  return (
    <main
      aria-labelledby="reset-password-intro-title"
      className="forgot-password-page forgot-password-page--new-password"
    >
      <picture aria-hidden="true" className="forgot-password-page__background">
        <source
          media="(max-width: 640px)"
          srcSet={forgotPasswordMobileBackground}
        />
        <img alt="" src={forgotPasswordDesktopBackground} />
      </picture>

      <section className="forgot-password-page__intro">
        <div aria-hidden="true" className="forgot-password-page__brand">
          <img
            alt=""
            aria-hidden="true"
            className="forgot-password-page__brand-mark"
            src={rocketWhite}
          />
        </div>
        {renderIntroCopy()}
      </section>

      <section
        aria-labelledby="reset-password-form-title"
        className="forgot-password-page__form-area"
      >
        <button
          aria-label="Voltar para o login"
          className="forgot-password-page__mobile-back"
          onClick={() => navigate("/")}
          type="button"
        >
          <img alt="" aria-hidden="true" src={backButtonIcon} />
        </button>

        {token ? renderForm() : renderInvalidLink()}
      </section>
    </main>
  );
}
