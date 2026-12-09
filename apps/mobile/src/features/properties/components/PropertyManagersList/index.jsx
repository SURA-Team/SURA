import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import {
  formatManagerLink,
  MANAGER_NAME_UNAVAILABLE,
  sortManagersForDisplay,
} from "@/features/properties/property-presentation";
import { colors, fontVariants, typography } from "@/theme";

/** Selo "Principal", com a estrela (PROP 13.03 e 13.07). */
export function PrimaryManagerBadge() {
  return (
    <View accessibilityLabel="Principal" style={styles.badge}>
      <Icon color={colors.brand.primary} name="star" size={12} />
      <Text style={styles.badgeText}>Principal</Text>
    </View>
  );
}

/**
 * Lista de responsáveis da propriedade numa moldura, com divisórias (SPEC-013,
 * página SPEC 013 do Figma): `Avatar` e nome de cada um, com o principal
 * primeiro.
 *
 * - Sem `onSetPrimary` e `onRemove`, é a leitura do detalhe (PROP 13.07): o selo
 *   "Principal" fica à direita.
 * - Com eles, é a edição (PROP 13.03): o selo ou "Tornar principal" ficam
 *   abaixo do nome, e o "x" à direita retira a pessoa.
 *
 * Abaixo do nome, "cargo · propriedade" do vínculo oficial, só com os campos
 * que vieram (`jobTitleName` e `linkPropertyName`, research D10).
 *
 * Sem o nome (Serviço de Usuários fora do ar), a linha mostra "Responsável" e
 * o aviso abaixo (PROP 13.09).
 *
 * @param {{ id: string, name?: string, primary: boolean, jobTitleName?: string,
 *   linkPropertyName?: string }[]} managers
 * @param {boolean} [invalid] moldura de erro (PROP 13.05).
 * @param {boolean} [removeDisabled] o "x" aparece, mas não retira: o último
 *   responsável da propriedade ativa na edição (PROP 13.13, FR-004).
 */
export default function PropertyManagersList({
  managers,
  onSetPrimary,
  onRemove,
  invalid = false,
  removeDisabled = false,
}) {
  const editable = Boolean(onSetPrimary || onRemove);
  // Na edição, a ordem é a da escolha, para a pessoa não mudar de lugar ao
  // virar principal; na leitura, o principal vem primeiro (FR-005).
  const list = editable ? managers ?? [] : sortManagersForDisplay(managers);

  return (
    <View style={[styles.frame, invalid && styles.frameInvalid]}>
      {list.map((manager, index) => {
        const name = manager.name || "Responsável";
        const link = formatManagerLink(manager);

        return (
          <Fragment key={manager.id}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <View style={styles.row}>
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
                {editable && manager.primary ? (
                  <View style={styles.badgeBelow}>
                    <PrimaryManagerBadge />
                  </View>
                ) : null}
                {editable && !manager.primary && onSetPrimary ? (
                  <Pressable
                    accessibilityLabel={`Tornar ${name} principal`}
                    accessibilityRole="button"
                    hitSlop={8}
                    onPress={() => onSetPrimary(manager.id)}
                    style={styles.link}
                  >
                    <Text style={styles.linkText}>Tornar principal</Text>
                  </Pressable>
                ) : null}
              </View>
              {!editable && manager.primary ? <PrimaryManagerBadge /> : null}
              {onRemove ? (
                <Pressable
                  accessibilityLabel={`Retirar ${name}`}
                  accessibilityRole="button"
                  accessibilityState={{ disabled: removeDisabled }}
                  disabled={removeDisabled}
                  hitSlop={10}
                  onPress={() => onRemove(manager.id)}
                  style={styles.remove}
                >
                  <Icon
                    color={removeDisabled ? colors.palette.grey[300] : colors.palette.grey[600]}
                    name="close"
                    size={18}
                  />
                </Pressable>
              ) : null}
            </View>
          </Fragment>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: {
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[300],
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  frameInvalid: { borderColor: colors.wireframe.errorStrong },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { minHeight: 72, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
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
  badgeBelow: { flexDirection: "row", marginTop: 4 },
  badge: {
    paddingVertical: 2,
    paddingHorizontal: 8,
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    alignSelf: "flex-start",
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  badgeText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  link: { alignSelf: "flex-start", marginTop: 2 },
  linkText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  remove: { padding: 4 },
});
