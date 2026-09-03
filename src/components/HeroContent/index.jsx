import { StyleSheet, Text, View } from "react-native";
import Button, {
  BUTTON_CONTENTS,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "../Button";

export default function HeroContent({ onContinue }) {
  return (
    <View>
      <Text style={styles.eyebrow}>TUDO EM UM SÓ LUGAR</Text>
      <Text style={styles.title}>{"Informação fácil\npara o seu dia a dia."}</Text>
      <Text style={styles.description}>
        Encontre o que precisa e acompanhe o que acontece na Rede Andrade.
      </Text>

      <Button
        label="Continuar"
        size={BUTTON_SIZES.GIANT}
        content={BUTTON_CONTENTS.ICON_TEXT}
        buttonStyle={BUTTON_STYLES.SECONDARY}
        style={styles.continueButton}
        onPress={onContinue}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  eyebrow: {
    color: "#DEDDFE",
    fontFamily: "Montserrat_600SemiBold",
    fontSize: 11,
  },
  title: {
    color: "#FFFFFF",
    fontFamily: "Montserrat_700Bold",
    fontSize: 30,
    marginVertical: 14,
  },
  description: {
    color: "#DEDDFE",
    fontFamily: "Montserrat_400Regular",
    fontSize: 16,
  },
  continueButton: {
    marginTop: 28,
    marginBottom: 48,
  },
});
