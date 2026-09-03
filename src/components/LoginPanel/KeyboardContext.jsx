import { createContext, useContext } from "react";

const LoginPanelKeyboardContext = createContext(null);

export function LoginPanelKeyboardProvider({ children, onInputFocus }) {
  return (
    <LoginPanelKeyboardContext.Provider value={onInputFocus}>
      {children}
    </LoginPanelKeyboardContext.Provider>
  );
}

export function useLoginPanelKeyboard() {
  return useContext(LoginPanelKeyboardContext);
}
