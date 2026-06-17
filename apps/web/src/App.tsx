import "./App.css";
import { DashboardPage } from "./app/pages/dashboard/dashboard-page";
import { ForgotPasswordPage } from "./app/pages/forgot-password/forgot-password-page";
import { LoginPage } from "./app/pages/login/login-page";
import { ResetPasswordPage } from "./app/pages/reset-password/reset-password-page";
import { hasAuthSession } from "./app/services/auth/session";

function App() {
  const pathname = window.location.pathname.replace(/\/$/, "") || "/";

  if (pathname === "/esqueci-minha-senha") {
    return <ForgotPasswordPage />;
  }

  if (pathname === "/reset-password") {
    return <ResetPasswordPage />;
  }

  if (pathname === "/dashboard") {
    if (!hasAuthSession()) {
      return <LoginPage />;
    }

    return <DashboardPage />;
  }

  return <LoginPage />;
}

export default App;
