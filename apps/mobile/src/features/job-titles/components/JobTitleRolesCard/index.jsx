import { StyleSheet, Text, View } from "react-native";
import Card from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import { colors, fontVariants, typography } from "@/theme";

export const JOB_TITLE_ROLES_CARD_TITLE = "Perfis do cargo";
// CARG 07.43: qualquer falha de `getJobTitleRoles`, menos `FORBIDDEN` (D15).
export const JOB_TITLE_ROLES_UNAVAILABLE = "Perfis indisponíveis no momento.";
// PENDENTE: texto provisório (UX/UI, item 9 das "Pendências" do plano; DEC-056
// q1). Nenhum frame desenha o card do cargo sem perfil (SPEC-007, D15; T077).
export const JOB_TITLE_WITHOUT_ROLES = "Nenhum perfil definido.";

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
 * @param {{ code: string, name: string }[]} [roles] perfis do cargo.
 * @param {boolean} [unavailable] a consulta dos perfis falhou.
 */
export default function JobTitleRolesCard({ roles = [], unavailable = false }) {
  const sorted = sortRolesByName(roles);

  return (
    <Card elevated title={JOB_TITLE_ROLES_CARD_TITLE}>
      {unavailable ? (
        <Text style={styles.message}>{JOB_TITLE_ROLES_UNAVAILABLE}</Text>
      ) : sorted.length === 0 ? (
        <Text style={styles.message}>{JOB_TITLE_WITHOUT_ROLES}</Text>
      ) : (
        <View accessibilityLabel={`Perfis: ${sorted.map((role) => role.name).join(", ")}`} style={styles.chips}>
          {sorted.map((role) => (
            <Chip key={role.code} label={role.name} />
          ))}
        </View>
      )}
    </Card>
  );
}

const styles = StyleSheet.create({
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  message: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
});
