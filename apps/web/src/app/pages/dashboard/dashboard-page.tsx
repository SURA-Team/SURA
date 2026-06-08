import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import "./dashboard-page.css";

export function DashboardPage() {
  return (
    <main aria-labelledby="dashboard-intro-title" className="forgot-password-page">
      <picture aria-hidden="true" className="forgot-password-page__background">
        <source media="(max-width: 640px)" srcSet={forgotPasswordMobileBackground} />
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
        <div className="forgot-password-page__copy">
          <h1 id="dashboard-intro-title">
            Bem-vindo ao SURA.
          </h1>
          <p>
            Sua identidade foi verificada com sucesso. O sistema está pronto
            para o próximo passo.
          </p>
        </div>
      </section>

      <section
        aria-labelledby="dashboard-card-title"
        className="forgot-password-page__form-area"
      >
        <div className="dashboard-card">
          <header className="dashboard-card__header">
            <h2 id="dashboard-card-title">Você está logado.</h2>
            <p>
              Esta área está em desenvolvimento e será entregue no próximo
              módulo.
            </p>
          </header>
        </div>
      </section>
    </main>
  );
}
