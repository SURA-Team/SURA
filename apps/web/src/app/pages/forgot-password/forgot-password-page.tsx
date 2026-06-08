import type { ChangeEvent, FormEvent } from "react";
import { useEffect, useState } from "react";
import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import backButtonIcon from "../../../assets/icons/BOTÃO VOLTAR.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import { forgotPassword } from "../../services/auth/forgot-password";
import "./forgot-password-page.css";

const RESEND_COOLDOWN_SECONDS = 30;

type ForgotPasswordFeedback = {
  message: string;
  variant: "error" | "success";
};

type ConfirmationFeedback = {
  message: string;
  variant: "error" | "success";
};

function CheckIcon({ className }: { className: string }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 72 72"
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="36" cy="36" r="32" stroke="currentColor" strokeWidth="5" />
      <path
        d="M22 37.5L32 47.5L51 27"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="5"
      />
    </svg>
  );
}

type ForgotPasswordPageProps = {
  resendCooldownSeconds?: number;
};

export function ForgotPasswordPage({
  resendCooldownSeconds = RESEND_COOLDOWN_SECONDS,
}: ForgotPasswordPageProps = {}) {
  const [contact, setContact] = useState("");
  const [submittedEmail, setSubmittedEmail] = useState("");
  const [isConfirmationVisible, setIsConfirmationVisible] = useState(false);
  const [feedback, setFeedback] = useState<ForgotPasswordFeedback | null>(null);
  const [confirmationFeedback, setConfirmationFeedback] =
    useState<ConfirmationFeedback | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [resendCountdown, setResendCountdown] = useState(0);

  useEffect(() => {
    if (!isConfirmationVisible || !submittedEmail || resendCountdown <= 0) {
      return;
    }

    const timeoutId = window.setTimeout(() => {
      setResendCountdown((currentValue) => Math.max(currentValue - 1, 0));
    }, 1000);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [isConfirmationVisible, resendCountdown, submittedEmail]);

  const handleContactChange = (event: ChangeEvent<HTMLInputElement>) => {
    setFeedback(null);
    setContact(event.target.value);
  };

  const handleBackToLogin = () => {
    window.location.href = "/";
  };

  const startConfirmation = (email: string) => {
    setSubmittedEmail(email);
    setIsConfirmationVisible(true);
    setConfirmationFeedback(null);
    setResendCountdown(resendCooldownSeconds);
  };

  const requestPasswordReset = async (email: string) => {
    await forgotPassword({
      Email: email,
    });
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const email = contact.trim();

    if (!email) {
      setFeedback({
        message: "Informe seu e-mail para receber o link de redefinição.",
        variant: "error",
      });
      return;
    }

    setFeedback(null);
    setIsSubmitting(true);

    try {
      await requestPasswordReset(email);
      startConfirmation(email);
    } catch {
      setFeedback({
        message:
          "Não foi possível enviar o link de redefinição. Tente novamente em instantes.",
        variant: "error",
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleResend = async () => {
    if (!submittedEmail) {
      setIsConfirmationVisible(false);
      return;
    }

    setConfirmationFeedback(null);
    setIsResending(true);

    try {
      await requestPasswordReset(submittedEmail);
      setConfirmationFeedback({
        message: "Reenviamos as instruções para o e-mail informado.",
        variant: "success",
      });
      setResendCountdown(resendCooldownSeconds);
    } catch {
      setConfirmationFeedback({
        message:
          "Não foi possível reenviar o link. Tente novamente em instantes.",
        variant: "error",
      });
    } finally {
      setIsResending(false);
    }
  };

  const resendButtonLabel =
    resendCountdown > 0
      ? `Reenviar link (${resendCountdown}s)`
      : isResending
        ? "Reenviando..."
        : "Reenviar link";

  const renderIntroCopy = () => (
    <div className="forgot-password-page__copy">
      <h1 id="forgot-password-intro-title">
        Sua conta está a um passo de voltar.
      </h1>
      {isConfirmationVisible ? (
        <p>
          O sistema enviou as instruções de recuperação pelo canal disponível.
          Agora basta abrir a mensagem e concluir a redefinição com segurança.
        </p>
      ) : (
        <p>
          informe seu e-mail cadastrado ou número de telefone para receber o
          link de redefinição e concluir o acesso com segurança.
        </p>
      )}
    </div>
  );

  const renderRequestForm = () => (
    <form className="forgot-password-form" onSubmit={handleSubmit}>
      <header className="forgot-password-form__header">
        <h2 id="forgot-password-form-title">
          <span className="forgot-password-form__title-desktop">
            Redefinir sua senha
          </span>
          <span className="forgot-password-form__title-mobile">
            Redefinir Senha
          </span>
        </h2>
        <p className="forgot-password-form__description-desktop">
          Informe seu e-mail cadastrado ou número de telefone.
          <br />
          Um link para redefinição de senha será enviado.
        </p>
        <p className="forgot-password-form__description-mobile">
          Informe o e-mail cadastrado.
          <br />
          Um link para redefinição de senha será enviado.
        </p>
      </header>

      <Input
        autoComplete="email"
        disabled={isSubmitting}
        id="forgot-password-contact"
        label="E-mail ou número de telefone"
        name="contact"
        onChange={handleContactChange}
        placeholder="Digite seu e-mail ou número de telefone"
        size="medium"
        state={feedback?.variant === "error" ? "error" : undefined}
        type="text"
        value={contact}
      />

      {feedback ? (
        <p
          className={`forgot-password-form__feedback forgot-password-form__feedback--${feedback.variant}`}
          role={feedback.variant === "error" ? "alert" : "status"}
        >
          {feedback.message}
        </p>
      ) : null}

      <div className="forgot-password-form__actions">
        <Button
          aria-label="Enviar link de redefinição"
          disabled={isSubmitting}
          label={isSubmitting ? "Enviando..." : "Enviar link de redefinição"}
          size="medium"
          type="submit"
          variant="primary"
        />
        <Button
          aria-label="Voltar ao login"
          label="Voltar ao login"
          onClick={handleBackToLogin}
          size="medium"
          type="button"
          variant="secondary"
        />
      </div>
    </form>
  );

  const renderConfirmation = () => (
    <section
      className="forgot-password-confirmation"
      aria-labelledby="forgot-password-confirmation-title"
    >
      <div className="forgot-password-confirmation__main">
        <h2 id="forgot-password-confirmation-title">
          <span className="forgot-password-confirmation__title-desktop">
            Enviamos seu link ou SMS
          </span>
          <span className="forgot-password-confirmation__title-mobile">
            Link enviado
          </span>
        </h2>

        <CheckIcon className="forgot-password-confirmation__check" />

        <div className="forgot-password-confirmation__copy">
          <p className="forgot-password-confirmation__copy-desktop">
            As instruções para redefinir sua senha já foram encaminhadas pelo
            canal disponível para a conta informada.
          </p>
          <p className="forgot-password-confirmation__copy-mobile">
            Um link para redefinição de senha foi enviado para o e-mail
            informado. Verifique sua caixa de entrada.
          </p>
          <p>
            Não recebeu o e-mail?
            <br />
            Verifique a caixa de spam ou solicite o reenvio abaixo.
          </p>
        </div>

        {confirmationFeedback ? (
          <p
            className={`forgot-password-form__feedback forgot-password-form__feedback--${confirmationFeedback.variant}`}
            role={confirmationFeedback.variant === "error" ? "alert" : "status"}
          >
            {confirmationFeedback.message}
          </p>
        ) : null}

        <div className="forgot-password-confirmation__actions">
          <Button
            aria-label="Reenviar link"
            disabled={isResending || resendCountdown > 0}
            label={resendButtonLabel}
            onClick={handleResend}
            size="medium"
            type="button"
            variant="primary"
          />
          <Button
            aria-label="Voltar ao login"
            label="Voltar ao login"
            onClick={handleBackToLogin}
            size="medium"
            type="button"
            variant="secondary"
          />
        </div>
      </div>

      <aside
        className="forgot-password-confirmation__steps"
        aria-label="Próximos passos"
      >
        <h3>Proximos passos</h3>
        <p>Use este painel para orientar o usuario ate a conclusao.</p>

        <article className="forgot-password-confirmation__step-card">
          <span>1</span>
          <h4>Verifique sua caixa</h4>
          <p>Procure no e-mail principal, spam ou no aplicativo de mensagens.</p>
        </article>

        <article className="forgot-password-confirmation__step-card">
          <span>2</span>
          <h4>Abra o link seguro</h4>
          <p>Siga as instrucoes recebidas para criar uma nova senha.</p>
        </article>
      </aside>
    </section>
  );

  return (
    <main
      className={`forgot-password-page ${
        isConfirmationVisible ? "forgot-password-page--confirmation" : ""
      }`}
      aria-labelledby="forgot-password-intro-title"
    >
      <picture className="forgot-password-page__background" aria-hidden="true">
        <source
          media="(max-width: 640px)"
          srcSet={forgotPasswordMobileBackground}
        />
        <img alt="" src={forgotPasswordDesktopBackground} />
      </picture>

      <section className="forgot-password-page__intro">
        <div className="forgot-password-page__brand" aria-hidden="true">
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
        className="forgot-password-page__form-area"
        aria-labelledby={
          isConfirmationVisible
            ? "forgot-password-confirmation-title"
            : "forgot-password-form-title"
        }
      >
        <button
          aria-label="Voltar para o login"
          className="forgot-password-page__mobile-back"
          onClick={handleBackToLogin}
          type="button"
        >
          <img alt="" aria-hidden="true" src={backButtonIcon} />
        </button>

        {isConfirmationVisible ? renderConfirmation() : renderRequestForm()}
      </section>
    </main>
  );
}
