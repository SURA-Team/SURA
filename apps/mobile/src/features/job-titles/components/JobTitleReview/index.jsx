import { StyleSheet, Text, View } from "react-native";
import Card from "@/components/ui/Card";
import LabeledValue from "@/components/ui/LabeledValue";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Etapa "Revisão" do cadastro de cargo (CARG 02.2, 02.6 e VINC 07.4): o card
 * com o nome em destaque e a situação "Ativo", e o card "Descrição e
 * responsabilidades".
 *
 * O frame não desenha o perfil, obrigatório no cadastro (RN-ORG-107 e
 * ADR-030): ele aparece no card do nome, abaixo dele, até a UX/UI desenhá-lo
 * (TASK-UX-015). O cargo não tem setor (RN-ORG-201).
 *
 * @param {{ name: string, roleNames: string[], description: string }} props
 */
export default function JobTitleReview({ name, roleNames, description }) {
  return (
    <View style={styles.container}>
      <Card elevated>
        <View style={styles.summary}>
          <Text accessibilityRole="header" style={styles.name}>
            {name}
          </Text>
          {roleNames.length > 0 ? (
            <Text style={styles.roles}>
              {`${roleNames.length === 1 ? "Perfil" : "Perfis"}: ${roleNames.join(", ")}`}
            </Text>
          ) : null}
          <View style={styles.statusBox}>
            <Text style={styles.statusText}>Ativo</Text>
          </View>
        </View>
      </Card>
      <Card
        description="Confira as informações antes de cadastrar."
        elevated
        title="Descrição e responsabilidades"
      >
        <LabeledValue
          emptyLabel="Não informada"
          label="DESCRIÇÃO"
          style={styles.description}
          value={description}
        />
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  summary: { gap: 12 },
  name: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  roles: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  statusBox: {
    paddingHorizontal: 12,
    paddingVertical: 12,
    minHeight: 56,
    borderWidth: 1,
    borderColor: colors.palette.primary[100],
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
  statusText: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
  },
  description: { paddingVertical: 0 },
});
