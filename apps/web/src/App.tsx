import "./App.css";
import { ForgotPasswordPage } from "./app/pages/forgot-password/forgot-password-page";
import { LoginPage } from "./app/pages/login/login-page";
import { ResetPasswordPage } from "./app/pages/reset-password/reset-password-page";

function App() {
  const pathname = window.location.pathname.replace(/\/$/, "") || "/";

  if (pathname === "/esqueci-minha-senha") {
    return <ForgotPasswordPage />;
  }

  if (pathname === "/reset-password") {
    return <ResetPasswordPage />;
  }

  return <LoginPage />;
}

export default App;
