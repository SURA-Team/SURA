import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import {
  formatManagerLink,
  MANAGER_NAME_UNAVAILABLE,
  sortManagersForDisplay,
} from "@/features/properties/property-presentation";
import { colors, fontVariants } from "@/theme";

/** Selo "Principal", com a estrela (PROP 13.03 e 13.07). */
export function PrimaryManagerBadge() {
  return (
    <View accessibilityLabel="Principal" style={styles.badge}>
      <Icon color={colors.brand.primary} name="star" size={16} />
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
 * @param {"default" | "frame"} [variant] com `frame`, a moldura de erro é a dos campos
 *   da aparência `frame`, para combinar com a mensagem abaixo dela.
 * @param {boolean} [removeDisabled] o "x" aparece, mas não retira: o último
 *   responsável da propriedade ativa na edição (PROP 13.13, FR-004).
 */
export default function PropertyManagersList({
  managers,
  onSetPrimary,
  onRemove,
  invalid = false,
  variant = "default",
  removeDisabled = false,
}) {
  const editable = Boolean(onSetPrimary || onRemove);
  // Na edição, a ordem é a da escolha, para a pessoa não mudar de lugar ao
  // virar principal; na leitura, o principal vem primeiro (FR-005).
  const list = editable ? managers ?? [] : sortManagersForDisplay(managers);

  return (
    <View
      style={[
        styles.frame,
        invalid && styles.frameInvalid,
        invalid && variant === "frame" && styles.frameInvalidStrong,
      ]}
    >
      {list.map((manager, index) => {
        const name = manager.name || "Responsável";
        const link = formatManagerLink(manager);

        return (
          <Fragment key={manager.id}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <View style={styles.row}>
              <Avatar colored name={manager.name} size={40} />
              <View style={styles.texts}>
                <Text style={styles.name}>
                  {name}
                </Text>
                {manager.name ? null : (
                  <Text style={styles.subtitle}>{MANAGER_NAME_UNAVAILABLE.replace(/\.$/, "")}</Text>
                )}
                {link ? (
                  <Text style={styles.subtitle}>{link}</Text>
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
              {/* PROP 13.07: na leitura, o selo fica à direita, no meio da linha. */}
              {!editable && manager.primary ? (
                <View style={styles.badgeRight}>
                  <PrimaryManagerBadge />
                </View>
              ) : null}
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
                  {/* PROP 13.13: o "x" que não retira fica em cinza 400, mais
                      claro que o "x" ativo do PROP 13.11, em cinza 500. */}
                  <Icon
                    color={removeDisabled ? colors.palette.grey[400] : colors.palette.grey[500]}
                    name="x"
                    size={20}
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

// Valores do PROP 13.03 (lista de responsáveis): moldura branca com borda
// cinza 200 e raio 16; pessoa com avatar de 40, nome em 16 e "cargo ·
// propriedade" em 13, que quebra a linha; selo e "Tornar principal" em roxo.
const styles = StyleSheet.create({
  frame: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  // PROP 13.05 e USR 15.57.
  frameInvalid: { borderColor: colors.frames.error },
  // A borda cresce 1 para dentro: o padding compensa, e a lista não pula.
  frameInvalidStrong: {
    paddingHorizontal: 15,
    paddingVertical: 3,
    borderWidth: 2,
    borderColor: colors.frames.error,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { minHeight: 64, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  subtitle: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  badgeBelow: { flexDirection: "row" },
  badgeRight: { alignSelf: "center" },
  badge: {
    paddingVertical: 2,
    paddingHorizontal: 8,
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    alignSelf: "flex-start",
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  badgeText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  link: { alignSelf: "flex-start" },
  linkText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  // Caixa de 32, como no frame; o `hitSlop` leva a área de toque a mais de 44.
  remove: { width: 32, height: 44, alignItems: "center", justifyContent: "center" },
});
