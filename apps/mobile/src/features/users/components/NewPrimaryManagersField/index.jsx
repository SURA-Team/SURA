import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import {
  formatManagerLink,
  MANAGER_NAME_UNAVAILABLE,
} from "@/features/properties/property-presentation";
import { NEW_PRIMARY_MESSAGES } from "@/features/users/new-primary-managers";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Blocos "Novo principal da <propriedade>" (SPEC-013, T078; PROP 13.24, 13.25 e
 * 13.27): um por propriedade em que a pessoa é a principal, cada um com os
 * responsáveis que ficam, de opção única. Cada pessoa mostra o nome e, abaixo,
 * "cargo · propriedade", quando o 409 os traz (research D10).
 *
 * @param {{ propertyId: string, propertyName: string, remainingManagers: object[] }[]} blocks
 * @param {{ [propertyId: string]: string }} choices quem foi escolhido em cada propriedade.
 * @param {(propertyId: string, userId: string) => void} onChoose
 * @param {boolean} [showErrors] marca os blocos sem escolha com a mensagem de PROP 13.25.
 * @param {boolean} [disabled] durante o envio.
 */
export default function NewPrimaryManagersField({
  blocks,
  choices,
  onChoose,
  showErrors = false,
  disabled = false,
}) {
  return (
    <View style={[styles.blocks, disabled && styles.dimmed]} pointerEvents={disabled ? "none" : "auto"}>
      {blocks.map((block) => {
        const chosen = choices?.[block.propertyId];
        const invalid = showErrors && !chosen;
        const title = NEW_PRIMARY_MESSAGES.title(block.propertyName);

        return (
          <View accessibilityLabel={title} key={block.propertyId} style={styles.block}>
            <Text accessibilityRole="header" style={styles.title}>
              {title}
            </Text>
            <Text style={styles.hint}>{NEW_PRIMARY_MESSAGES.hint}</Text>
            <View accessibilityRole="radiogroup" style={[styles.frame, invalid && styles.frameInvalid]}>
              {block.remainingManagers.map((manager, index) => {
                const checked = chosen === manager.id;
                const name = manager.name || "Responsável";
                const link = formatManagerLink(manager);

                return (
                  <Fragment key={manager.id}>
                    {index > 0 ? <View style={styles.divider} /> : null}
                    <Pressable
                      accessibilityLabel={name}
                      accessibilityRole="radio"
                      accessibilityState={{ checked, disabled }}
                      disabled={disabled}
                      onPress={() => onChoose(block.propertyId, manager.id)}
                      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
                    >
                      <Avatar name={manager.name} size={40} />
                      <View style={styles.texts}>
                        <Text numberOfLines={2} style={styles.name}>
                          {name}
                        </Text>
                        {manager.name ? null : (
                          <Text style={styles.subtitle}>{MANAGER_NAME_UNAVAILABLE.replace(/\.$/, "")}</Text>
                        )}
                        {link ? (
                          <Text numberOfLines={1} style={styles.subtitle}>
                            {link}
                          </Text>
                        ) : null}
                      </View>
                      <View style={[styles.radio, checked && styles.radioChecked]}>
                        {checked ? <View style={styles.radioDot} /> : null}
                      </View>
                    </Pressable>
                  </Fragment>
                );
              })}
            </View>
            {invalid ? (
              <Text accessibilityLiveRegion="polite" style={styles.error}>
                {NEW_PRIMARY_MESSAGES.required}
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
  frame: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[300],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  frameInvalid: { borderColor: colors.wireframe.errorStrong },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { minHeight: 68, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  subtitle: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  radio: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1.5,
    borderColor: colors.palette.grey[400],
    borderRadius: 11,
  },
  radioChecked: { borderColor: colors.brand.primary },
  radioDot: { width: 12, height: 12, borderRadius: 6, backgroundColor: colors.brand.primary },
  error: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.wireframe.errorStrong,
  },
  pressed: { opacity: 0.72 },
  dimmed: { opacity: 0.55 },
});
