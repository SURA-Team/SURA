import "./App.css";
import { ForgotPasswordPage } from "./app/pages/forgot-password/forgot-password-page";
import { LoginPage } from "./app/pages/login/login-page";

function App() {
  const pathname = window.location.pathname.replace(/\/$/, "") || "/";

  if (pathname === "/esqueci-minha-senha") {
    return <ForgotPasswordPage />;
  }

  return <LoginPage />;
}

export default App;
