import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import { jobTitleTagStyles } from "@/features/job-titles/job-title-tag-styles";
import { colors, fontVariants, typography } from "@/theme";

export const JOB_TITLE_ROLES_CARD_TITLE = "Perfis do cargo";
// CARG 07.43: qualquer falha de `getJobTitleRoles`, menos `FORBIDDEN` (D15).
export const JOB_TITLE_ROLES_UNAVAILABLE = "Perfis indisponíveis no momento.";
// Cargo sem perfil (DEC-056 q1; CARG 07.44 e 07.45; SPEC-007, D15).
export const JOB_TITLE_WITHOUT_ROLES = "Nenhum perfil definido.";
export const COMPLETE_IN_LINKS_LABEL = "Concluir em Vínculos → Cargos";

/** Perfis em ordem alfabética do nome, como em Vínculos → Cargos (D15). */
export function sortRolesByName(roles = []) {
  return [...roles].sort((a, b) => a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }));
}

/**
 * Card "Perfis do cargo" do detalhe (CARG 07.27, 07.29, 07.30 e 07.43;
 * SPEC-007, D15; DEC-055 q1): um chip por perfil, em ordem alfabética. Com
 * `unavailable`, mostra "Perfis indisponíveis no momento.", sem ação; o resto do
 * detalhe aparece normalmente (FR-014).
 *
 * Cargo sem perfil (DEC-056 q1): "Nenhum perfil definido." e, só para quem
 * pode editar os perfis do cargo, **Concluir em Vínculos → Cargos** com contorno,
 * na largura do card (CARG 07.44); quem só lê vê só o aviso (CARG 07.45).
 *
 * @param {{ code: string, name: string }[]} [roles] perfis do cargo.
 * @param {boolean} [unavailable] a consulta dos perfis falhou.
 * @param {() => void} [onCompleteInLinks] abre Vínculos → Cargos; sem ela,
 *   o cargo sem perfil mostra só o aviso.
 */
export default function JobTitleRolesCard({ roles = [], unavailable = false, onCompleteInLinks }) {
  const sorted = sortRolesByName(roles);

  return (
    <Card title={JOB_TITLE_ROLES_CARD_TITLE} variant={CARD_VARIANTS.FRAME}>
      {unavailable ? (
        <Text style={styles.message}>{JOB_TITLE_ROLES_UNAVAILABLE}</Text>
      ) : sorted.length === 0 ? (
        <View style={styles.empty}>
          <Text style={styles.message}>{JOB_TITLE_WITHOUT_ROLES}</Text>
          {onCompleteInLinks ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={COMPLETE_IN_LINKS_LABEL}
              onPress={onCompleteInLinks}
              size={BUTTON_SIZES.LARGE}
              style={styles.completeButton}
              textStyle={styles.completeText}
            />
          ) : null}
        </View>
      ) : (
        <View accessibilityLabel={`Perfis: ${sorted.map((role) => role.name).join(", ")}`} style={styles.chips}>
          {sorted.map((role) => (
            <Chip
              key={role.code}
              label={role.name}
              style={jobTitleTagStyles.roleChip}
              textStyle={jobTitleTagStyles.roleChipText}
            />
          ))}
        </View>
      )}
    </Card>
  );
}

const styles = StyleSheet.create({
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  empty: { gap: 12 },
  // CARG 07.44: contorno de 1,5 sobre o card, raio 12.
  completeButton: {
    borderRadius: 12,
    borderWidth: 1.5,
    borderColor: colors.brand.primary,
    backgroundColor: "transparent",
  },
  completeText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  // Texto de apoio em cinza (CARG 07.43 a 07.45).
  message: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
