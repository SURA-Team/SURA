import { useEffect, useState } from "react";
import forgotPasswordDesktopBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - DESKTOP.svg";
import forgotPasswordMobileBackground from "../../../assets/esqueci-minha-senha/ESQUECI MINHA SENHA - MOBILE.svg";
import rocketWhite from "../../../assets/foguete-branco.svg";
import { getCurrentUser } from "../../services/auth/current-user";
import { clearAuthSession, getAuthSession } from "../../services/auth/session";
import "./dashboard-page.css";

type DashboardPageProps = {
  navigate?: (path: string) => void;
};

export function DashboardPage({
  navigate = (path) => {
    window.location.href = path;
  },
}: DashboardPageProps = {}) {
  const [isValidatingSession, setIsValidatingSession] = useState(true);

  useEffect(() => {
    let isMounted = true;

    const validateAccess = async () => {
      const session = getAuthSession();

      if (!session) {
        navigate("/");
        return;
      }

      try {
        await getCurrentUser(session.accessToken, session.tokenType);

        if (isMounted) {
          setIsValidatingSession(false);
        }
      } catch {
        clearAuthSession();
        navigate("/");
      }
    };

    void validateAccess();

    return () => {
      isMounted = false;
    };
  }, [navigate]);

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
          <h1 id="dashboard-intro-title">Bem-vindo ao SURA.</h1>
          <p>
            Sua identidade foi verificada com sucesso. O sistema esta pronto
            para o proximo passo.
          </p>
        </div>
      </section>

      <section
        aria-labelledby="dashboard-card-title"
        className="forgot-password-page__form-area"
      >
        <div className="dashboard-card">
          <header className="dashboard-card__header">
            <h2 id="dashboard-card-title">
              {isValidatingSession ? "Validando acesso..." : "Voce esta logado."}
            </h2>
            <p>
              {isValidatingSession
                ? "Estamos verificando sua autenticacao antes de liberar o painel."
                : "Esta area esta em desenvolvimento e sera entregue no proximo modulo."}
            </p>
          </header>
        </div>
      </section>
    </main>
  );
}
