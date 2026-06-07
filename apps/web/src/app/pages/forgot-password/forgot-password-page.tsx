import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import "./forgot-password-page.css";

export function ForgotPasswordPage() {
  return (
    <main
      className="forgot-password-page"
      aria-labelledby="forgot-password-title"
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
          <h1 id="forgot-password-title">
            Sua conta está a um passo de voltar.
          </h1>
          <p>
            informe seu e-mail cadastrado ou numero de telefone para receber o
            link de redefinição e concluir o acesso com segurança.
          </p>
        </div>

      </section>
    </main>
  );
}
