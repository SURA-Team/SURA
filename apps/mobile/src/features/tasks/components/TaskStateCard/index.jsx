import { StyleSheet } from "react-native";
import StateCard from "@/components/ui/StateCard";

/**
 * Cartão dos estados sem lista, com as medidas dos TAR 36.06 a 36.08, 38.04 e 38.12:
 * o `variant="frame"` dá 32 em cima e embaixo, ícone de 32, título 18/26, frase
 * 14/20 e botão de borda 1,5, raio 12 e texto 16/20; aqui, o botão de 48 com
 * recuo de 28 (20 + 8 do texto).
 */
export default function TaskStateCard({ action, ...props }) {
  return (
    <StateCard action={action && { ...action, style: styles.action }} variant="frame" {...props} />
  );
}

const styles = StyleSheet.create({
  action: { height: 48, paddingHorizontal: 28 },
});
