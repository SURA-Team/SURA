import { StyleSheet, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import { colors } from "@/theme";

/**
 * `Chat / Ícone de conversa`: a foto ou as iniciais do colega na conversa 1 pra
 * 1 (Avatar do Design System) e o ícone do tipo nas demais (canal geral, canal
 * da propriedade, grupo e canal manual). Decorativo: o tipo também aparece em
 * texto ao lado.
 *
 * @param {{ icon: string, avatar: { name: string, uri?: string } | null }} presentation
 *   resultado de `describeConversation`.
 */
export default function ConversationIcon({ presentation, size = 44 }) {
  if (presentation.avatar) {
    return <Avatar name={presentation.avatar.name} size={size} uri={presentation.avatar.uri} />;
  }

  return (
    <View
      importantForAccessibility="no-hide-descendants"
      style={[styles.tile, { width: size, height: size, borderRadius: Math.round(size * 0.27) }]}
    >
      <Icon color={colors.brand.primary} name={presentation.icon} size={Math.round(size * 0.5)} />
    </View>
  );
}

const styles = StyleSheet.create({
  // Quadrado de cantos arredondados, como nos frames CHAT 22.01 e 22.10.
  tile: {
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.surface.tint,
  },
});
