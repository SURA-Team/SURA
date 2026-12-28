import { StyleSheet, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { colors } from "@/theme";

// Fundo do ícone nos frames CHAT 22.01, 22.11 e 24.04; não está nas escalas do tema.
const TILE_COLOR = "#EBEEFA";

/**
 * `Chat / Ícone de conversa`: a foto ou as iniciais coloridas do colega na conversa
 * 1 pra 1 e o ícone do tipo nas demais (canal geral, canal
 * da propriedade, grupo e canal manual). Decorativo: o tipo também aparece em
 * texto ao lado.
 *
 * @param {{ icon: string, avatar: { name: string, uri?: string } | null }} presentation
 *   resultado de `describeConversation`.
 */
export default function ConversationIcon({ presentation, size = 48 }) {
  if (presentation.avatar) {
    return <Avatar colored name={presentation.avatar.name} size={size} uri={presentation.avatar.uri} />;
  }

  return (
    <View
      importantForAccessibility="no-hide-descendants"
      style={[styles.tile, { width: size, height: size, borderRadius: Math.round(size * 0.28) }]}
    >
      <Icon color={colors.brand.primary} name={presentation.icon} size={size >= 64 ? 32 : 20} />
    </View>
  );
}

const styles = StyleSheet.create({
  // Quadrado de cantos arredondados, como nos frames CHAT 22.01 e 22.10.
  tile: {
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: TILE_COLOR,
  },
});
