import { View } from "react-native";

/**
 * Na web não há o calendário do celular, e o pacote dele não a suporta: o ícone
 * é só enfeite, e a pessoa digita a data. O toque passa para o campo.
 */
export default function CalendarButton({ children, style }) {
  return (
    <View pointerEvents="none" style={style}>
      {children}
    </View>
  );
}
