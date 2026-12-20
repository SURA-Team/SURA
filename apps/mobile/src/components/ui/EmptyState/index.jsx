import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Bloco de estado no lugar do conteúdo: lista vazia, nenhum resultado, erro de
 * carregamento ou falta de acesso. Título, frase de apoio e, se houver, uma
 * ação.
 *
 * @param {{ label: string, onPress: () => void, iconLeft?: string,
 *   buttonStyle?: string }} [action] botão do bloco.
 */
export default function EmptyState({ iconName, title, description, action, alert = false, style }) {
  return (
    <View
      accessibilityLiveRegion={alert ? "polite" : undefined}
      accessibilityRole={alert ? "alert" : undefined}
      style={[styles.container, style]}
    >
      {iconName ? (
        <View style={styles.icon}>
          <Icon color={colors.brand.primary} name={iconName} size={26} />
        </View>
      ) : null}
      <Text style={styles.title}>{title}</Text>
      {description ? <Text style={styles.description}>{description}</Text> : null}
      {action ? (
        <Button
          buttonStyle={action.buttonStyle ?? BUTTON_STYLES.PRIMARY}
          iconLeft={action.iconLeft}
          label={action.label}
          onPress={action.onPress}
          size={BUTTON_SIZES.MEDIUM}
          style={styles.action}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    minHeight: 220,
    padding: 24,
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 17,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  icon: {
    width: 52,
    height: 52,
    marginBottom: 4,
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
    maxWidth: 420,
    color: colors.text.secondary,
    textAlign: "center",
  },
  action: { marginTop: 8, alignSelf: "center", borderRadius: 10 },
});
