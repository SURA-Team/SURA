import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

// Textos do frame TAR 35.15. O frame mostra, abaixo do título, quem escreveu,
// a conversa e a hora da mensagem; a rota só traz os identificadores (D9), e
// por isso a segunda linha diz só "Mensagem do Chat", como na T087.
// PENDENTE (UX/UI): confirmar a segunda linha sem autor, conversa e hora.
export const TASK_SOURCE_TEXTS = Object.freeze({
  title: "Mensagem de origem",
  detail: "Mensagem do Chat",
});

/**
 * Origem da tarefa no formulário (SPEC-035, história 3; frame 35.15). Nesta
 * spec é só informativa: abrir a mensagem e os estados "Sem acesso" e
 * "Mensagem apagada" são da história 5 da SPEC-030 (DEC-034).
 *
 * No detalhe, `isInline` mostra só o texto, dentro da linha "Origem" dos dados da
 * tarefa, como no TAR 35.17.
 *
 * Sem `source`, não mostra nada.
 */
export default function TaskSourceLink({ source, isInline = false }) {
  if (!source) return null;

  if (isInline) {
    return (
      <Text style={styles.inline} testID="task-source">
        {TASK_SOURCE_TEXTS.detail}
      </Text>
    );
  }

  return (
    <View
      accessibilityLabel={`${TASK_SOURCE_TEXTS.title}: ${TASK_SOURCE_TEXTS.detail}`}
      accessible
      style={styles.card}
      testID="task-source"
    >
      <Icon color={colors.brand.primary} name="link" size={18} />
      <View style={styles.texts}>
        <Text style={styles.title}>{TASK_SOURCE_TEXTS.title}</Text>
        <Text style={styles.detail}>{TASK_SOURCE_TEXTS.detail}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    padding: 12,
    borderRadius: 8,
    backgroundColor: colors.status.infoBackground,
  },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  title: { ...typography.small, ...fontVariants.inter.semiBold, color: colors.brand.primary },
  inline: {
    ...fontVariants.inter.medium,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  detail: { ...typography.small, ...fontVariants.inter.regular, color: colors.text.muted },
});
