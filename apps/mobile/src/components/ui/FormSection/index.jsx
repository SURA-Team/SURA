import { StyleSheet, Text, View } from "react-native";
import { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Bloco de formulário: um cartão com título, descrição opcional e os campos.
 *
 * O espaçamento entre os filhos vem do próprio cartão, então os campos entram
 * como irmãos diretos, sem precisar de um agrupador.
 *
 * @param {"default" | "edit" | "frame"} [appearance] o cadastro tem borda cinza
 *   e sombra (PROP 02.x); a edição, borda bege e sem sombra (PROP 04.x); os
 *   frames por spec, raio 16, sem sombra e descrição cinza (CARG 07.14 e PROP
 *   05.02).
 * @param {boolean} [optional] "Opcional" à direita do título, como no bloco
 *   Foto da revisão do cadastro (PROP 05.52).
 * @param {React.ReactNode} [action] ação à direita do título, como o "Alterar"
 *   dos blocos da revisão.
 * @param {object} [style] estilo próprio do cartão, como o raio dos frames de
 *   cargo.
 * @param {object} [titleStyle] estilo próprio do título, como o de 15 dos blocos
 *   da revisão (PROP 05.52).
 * @param {object} [descriptionStyle] estilo próprio da descrição; nos frames
 *   de cargo, ela é cinza (CARG 07.14).
 */
export default function FormSection({
  title,
  description,
  appearance = FIELD_APPEARANCES.DEFAULT,
  optional = false,
  action,
  children,
  style,
  titleStyle,
  descriptionStyle,
}) {
  const isFrame = appearance === FIELD_APPEARANCES.FRAME;

  return (
    <View
      style={[
        styles.card,
        appearance === FIELD_APPEARANCES.EDIT ? styles.cardEdit : styles.cardDefault,
        isFrame && styles.cardFrame,
        style,
      ]}
    >
      <View style={styles.header}>
        <View style={styles.titleRow}>
          <Text accessibilityRole="header" style={[styles.title, titleStyle]}>
            {title}
          </Text>
          {optional ? (
            <Text style={[styles.optional, isFrame && styles.optionalFrame]}>Opcional</Text>
          ) : null}
          {action}
        </View>
        {description ? (
          <Text style={[styles.description, isFrame && styles.descriptionFrame, descriptionStyle]}>
            {description}
          </Text>
        ) : null}
      </View>

      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    padding: 16,
    gap: 16,
    borderWidth: 1,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  cardDefault: {
    borderColor: colors.palette.grey[200],
    shadowColor: "#000000",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.04,
    shadowRadius: 6,
    elevation: 1,
  },
  cardEdit: { borderColor: colors.wireframe.cardBorderWarm },
  cardFrame: { borderRadius: 16, shadowOpacity: 0, elevation: 0 },
  header: { gap: 4 },
  titleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  optional: {
    ...fontVariants.inter.regular,
    fontSize: 12,
    lineHeight: 16,
    color: colors.palette.grey[600],
  },
  optionalFrame: { fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
  title: {
    flex: 1,
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  descriptionFrame: { color: colors.palette.grey[500] },
});
