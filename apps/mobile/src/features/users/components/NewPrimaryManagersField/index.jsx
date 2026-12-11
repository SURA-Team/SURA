import { StyleSheet, Text, View } from "react-native";
import { fieldStyles } from "@/components/ui/TextField";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import { NEW_PRIMARY_MESSAGES } from "@/features/users/new-primary-managers";
import { colors, fontVariants, typography } from "@/theme";

/** "1 responsável" ou "2 responsáveis". */
function formatCount(count) {
  return count === 1 ? "1 responsável" : `${count} responsáveis`;
}

/**
 * Escolha do novo principal (SPEC-013, T078; PROP 13.24, 13.25 e 13.27): um
 * bloco por propriedade em que a pessoa é a principal, com os responsáveis que
 * ficam na lista de responsáveis. O escolhido leva o selo "Principal", e os
 * demais, "Tornar principal"; não há "x", porque a lista não muda aqui. Cada
 * pessoa mostra o nome e, abaixo, "cargo · propriedade", quando o 409 os traz
 * (research D10).
 *
 * - Na inativação (PROP 13.24 e 13.25), cada bloco tem o título "Novo
 *   principal da <propriedade>" e a orientação.
 * - Na transferência (`compact`, PROP 13.27), o pop-up já explica a troca: o
 *   bloco só tem "Responsáveis que ficam" e o contador.
 *
 * @param {{ propertyId: string, propertyName: string, remainingManagers: object[] }[]} blocks
 * @param {{ [propertyId: string]: string }} choices quem foi escolhido em cada propriedade.
 * @param {(propertyId: string, userId: string) => void} onChoose
 * @param {string} userName quem está sendo inativado ou transferido.
 * @param {string} verb "inativar" ou "transferir", para a mensagem do PROP 13.25.
 * @param {boolean} [compact] o bloco da transferência.
 * @param {boolean} [showErrors] marca os blocos sem escolha com a mensagem do PROP 13.25.
 * @param {boolean} [disabled] durante o envio.
 */
export default function NewPrimaryManagersField({
  blocks,
  choices,
  onChoose,
  userName,
  verb,
  compact = false,
  showErrors = false,
  disabled = false,
}) {
  return (
    <View style={[styles.blocks, disabled && styles.dimmed]} pointerEvents={disabled ? "none" : "auto"}>
      {blocks.map((block) => {
        const chosen = choices?.[block.propertyId];
        const invalid = showErrors && !chosen;
        const title = NEW_PRIMARY_MESSAGES.title(block.propertyName);
        const managers = block.remainingManagers.map((manager) => ({
          ...manager,
          primary: manager.id === chosen,
        }));

        return (
          <View accessibilityLabel={title} key={block.propertyId} style={styles.block}>
            {compact ? (
              <View style={styles.header}>
                <Text style={[fieldStyles.label, styles.label, styles.compactLabel]}>
                  {NEW_PRIMARY_MESSAGES.remainingTitle}
                </Text>
                <Text style={styles.count}>{formatCount(managers.length)}</Text>
              </View>
            ) : (
              <>
                <Text accessibilityRole="header" style={styles.title}>
                  {title}
                </Text>
                <Text style={styles.hint}>
                  {NEW_PRIMARY_MESSAGES.hint(userName, block.propertyName)}
                </Text>
              </>
            )}
            <PropertyManagersList
              invalid={invalid}
              managers={managers}
              onSetPrimary={(userId) => onChoose(block.propertyId, userId)}
            />
            {invalid ? (
              <Text accessibilityLiveRegion="polite" style={styles.error}>
                {NEW_PRIMARY_MESSAGES.required(block.propertyName, userName, verb)}
              </Text>
            ) : null}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  blocks: { gap: 20 },
  block: { gap: 8 },
  title: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.wireframe.heading,
  },
  hint: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  label: { marginBottom: 0 },
  // PROP 13.27: rótulo em 13, sem espaçamento entre as letras, e a contagem
  // em cinza 500.
  compactLabel: { fontSize: 13, lineHeight: 19, letterSpacing: 0, color: colors.palette.grey[600] },
  count: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  error: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.wireframe.errorStrong,
  },
  dimmed: { opacity: 0.55 },
});
