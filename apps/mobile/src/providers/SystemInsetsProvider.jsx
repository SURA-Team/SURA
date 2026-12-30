import { useContext, useState } from "react";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";

// A barra de navegação do Android tem 48 pontos, e a área de baixo do iPhone, 34. Passou disto,
// a margem inclui o teclado.
const LARGEST_SYSTEM_BAR = 100;

/**
 * As margens da área segura, sem o teclado, para as telas e folhas dentro dele (AJUSTE-039).
 *
 * A versão 5.11 da `react-native-safe-area-context`, que já vem no Expo Go, soma o teclado à
 * margem de baixo no Android, e o que a reserva sobe duas vezes: a tela, por ela, e o campo ou a
 * folha, pelo teclado. Aqui, a margem de baixo fica no último valor que cabe numa barra do
 * sistema. Pode sair quando a correção da biblioteca chegar ao Expo Go:
 * https://github.com/appandflow/react-native-safe-area-context/pull/823
 */
export default function SystemInsetsProvider({ children }) {
  const insets = useContext(SafeAreaInsetsContext);
  const includesKeyboard = insets?.bottom > LARGEST_SYSTEM_BAR;
  const [bottom, setBottom] = useState(0);

  if (insets && !includesKeyboard && insets.bottom !== bottom) setBottom(insets.bottom);

  return (
    <SafeAreaInsetsContext.Provider value={includesKeyboard ? { ...insets, bottom } : insets}>
      {children}
    </SafeAreaInsetsContext.Provider>
  );
}
