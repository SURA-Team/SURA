import type { ChangeEvent, FormEvent } from "react";
import { useState } from "react";
import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import backButtonIcon from "../../../assets/icons/BOTÃO VOLTAR.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import { Button } from "../../components/ui/button/button";
import Input from "../../components/ui/input/input";
import { forgotPassword } from "../../services/auth/forgot-password";
import "./forgot-password-page.css";

type ForgotPasswordFeedback = {
  message: string;
  variant: "error" | "success";
};

export function ForgotPasswordPage() {
  const [contact, setContact] = useState("");
  const [feedback, setFeedback] = useState<ForgotPasswordFeedback | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleContactChange = (event: ChangeEvent<HTMLInputElement>) => {
    setFeedback(null);
    setContact(event.target.value);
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
      await forgotPassword({
        Email: email,
      });

      setFeedback({
        message:
          "Se o e-mail estiver cadastrado, enviaremos instruções para redefinir a senha.",
        variant: "success",
      });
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

  const handleBackToLogin = () => {
    window.location.href = "/";
  };

  return (
    <main
      className="forgot-password-page"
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

        <div className="forgot-password-page__copy">
          <h1 id="forgot-password-intro-title">
            Sua conta está a um passo de voltar.
          </h1>
          <p>
            informe seu e-mail cadastrado ou número de telefone para receber o
            link de redefinição e concluir o acesso com segurança.
          </p>
        </div>
      </section>

      <section
        className="forgot-password-page__form-area"
        aria-labelledby="forgot-password-form-title"
      >
        <button
          aria-label="Voltar para o login"
          className="forgot-password-page__mobile-back"
          onClick={handleBackToLogin}
          type="button"
        >
          <img alt="" aria-hidden="true" src={backButtonIcon} />
        </button>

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
              label={
                isSubmitting
                  ? "Enviando..."
                  : "Enviar link de redefinição"
              }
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
      </section>
    </main>
  );
}
