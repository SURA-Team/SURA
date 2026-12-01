import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Área das mensagens da conversa. Aparece para todo participante, publique ele
 * ou não (cenário 2.6): ler é sempre possível.
 *
 * As mensagens e o `Chat / Balão de mensagem` são da SPEC-024. Até lá, a área
 * mostra o estado vazio, e `children` fica reservado para a lista dela.
 */
export default function MessageArea({ children }) {
  return (
    <ScrollView
      accessibilityLabel="Mensagens da conversa"
      contentContainerStyle={styles.content}
      showsVerticalScrollIndicator={false}
      style={styles.area}
    >
      {children ?? (
        <View style={styles.empty}>
          <View style={styles.icon}>
            <Icon color={colors.brand.primary} name="chat" size={26} />
          </View>
          <Text style={styles.title}>Nenhuma mensagem por aqui</Text>
          <Text style={styles.description}>As mensagens desta conversa aparecem aqui.</Text>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  area: { flex: 1, backgroundColor: colors.background.default },
  content: {
    flexGrow: 1,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 16,
    justifyContent: "center",
  },
  empty: { alignItems: "center", gap: 8, paddingVertical: 32 },
  icon: {
    width: 52,
    height: 52,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 26,
    backgroundColor: colors.surface.tint,
  },
  title: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
});
