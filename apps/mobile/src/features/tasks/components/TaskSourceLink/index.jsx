import { router } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import useMessageReference, { SOURCE_REFERENCE } from "@/features/tasks/useMessageReference";
import { colors, fontVariants, typography } from "@/theme";

// Textos do frame TAR 35.15. O frame mostra, abaixo do título, quem escreveu,
// a conversa e a hora da mensagem; a rota só traz os identificadores (D9), e
// por isso a segunda linha diz só "Mensagem do Chat", como na T087.
// PENDENTE (UX/UI): confirmar a segunda linha sem autor, conversa e hora.
export const TASK_SOURCE_TEXTS = Object.freeze({
  title: "Mensagem de origem",
  detail: "Mensagem do Chat",
  // SPEC-030, história 5: TAR 35.17 a 35.19.
  noAccess: "Você não participa desta conversa.",
  deleted: "Mensagem apagada",
  removed: "Removida pela moderação",
  copiedTextKept: "O texto copiado na criação continua nesta tarefa.",
});

/**
 * Origem da tarefa no formulário (SPEC-035, história 3; frame 35.15), só
 * informativa.
 *
 * No detalhe, `isInline` fica dentro da linha "Origem" dos dados da tarefa e
 * consulta a mensagem (SPEC-030, T080; DEC-034; `getMessageReference`):
 * - existe para quem abre: "Mensagem do Chat" abre a conversa nela;
 * - HTTP 404 (não participa ou está fora do que vê): "Mensagem do Chat", sem
 *   link, e "Você não participa desta conversa." com o cadeado (TAR 35.17), como para
 *   o gestor que abre a tarefa pelo Painel da equipe (SPEC-038, TAR 38.13);
 * - apagada ou removida pela moderação: o selo da SPEC-031 e "O texto copiado na
 *   criação continua nesta tarefa." (TAR 35.18 e 35.19);
 * - carregando ou sem resposta: só "Mensagem do Chat", sem link.
 *
 * Sem `source`, não mostra nada.
 */
export default function TaskSourceLink({ source, isInline = false }) {
  if (!source) return null;

  if (isInline) return <InlineSource source={source} />;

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

function InlineSource({ source }) {
  const reference = useMessageReference(source);

  if (reference.status === SOURCE_REFERENCE.AVAILABLE) {
    return (
      <Pressable
        accessibilityRole="link"
        onPress={() =>
          router.push({
            pathname: "/chat/[id]",
            params: { id: source.conversationId, open: "message", seq: String(reference.seq) },
          })
        }
        testID="task-source"
      >
        <Text style={styles.inline}>{TASK_SOURCE_TEXTS.detail}</Text>
      </Pressable>
    );
  }

  if (reference.status === SOURCE_REFERENCE.NO_ACCESS) {
    return (
      <View style={styles.group} testID="task-source">
        <Text style={styles.inline}>{TASK_SOURCE_TEXTS.detail}</Text>
        <View style={styles.noAccess}>
          <Icon color={colors.palette.grey[500]} name="lock" size={16} />
          <Text style={styles.caption}>{TASK_SOURCE_TEXTS.noAccess}</Text>
        </View>
      </View>
    );
  }

  if (reference.status === SOURCE_REFERENCE.DELETED || reference.status === SOURCE_REFERENCE.REMOVED) {
    const removed = reference.status === SOURCE_REFERENCE.REMOVED;
    return (
      <View style={styles.group} testID="task-source">
        <View style={styles.chip}>
          <Icon color={colors.palette.grey[500]} name={removed ? "shield-check" : "trash"} size={16} />
          <Text style={styles.chipText}>{removed ? TASK_SOURCE_TEXTS.removed : TASK_SOURCE_TEXTS.deleted}</Text>
        </View>
        <Text style={styles.caption}>{TASK_SOURCE_TEXTS.copiedTextKept}</Text>
      </View>
    );
  }

  return (
    <Text style={styles.inline} testID="task-source">
      {TASK_SOURCE_TEXTS.detail}
    </Text>
  );
}

const styles = StyleSheet.create({
  // TAR 35.17 a 35.19: 4 entre as linhas da origem; texto de apoio em 13, cinza 500.
  group: { gap: 4 },
  noAccess: { flexDirection: "row", alignItems: "center", gap: 6 },
  caption: {
    flex: 1,
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  chip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderRadius: 10,
    backgroundColor: colors.palette.grey[100],
  },
  chipText: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: colors.palette.grey[600] },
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
