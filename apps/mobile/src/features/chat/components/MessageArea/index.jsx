import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/** Junta os avisos pela divisão de data, na ordem em que vêm. */
function groupByDay(notices) {
  const groups = [];

  for (const notice of notices) {
    const last = groups[groups.length - 1];
    if (last && last.day === notice.day) last.items.push(notice);
    else groups.push({ day: notice.day, items: [notice] });
  }

  return groups;
}

/**
 * Área das mensagens da conversa. Aparece para todo participante, publique ele
 * ou não (cenário 2.6): ler é sempre possível.
 *
 * As mensagens e o `Chat / Balão de mensagem` são da SPEC-024; `children` fica
 * reservado para a lista dela. Até lá, a área mostra, no pé, os avisos do
 * histórico sob a divisão de data, como "Você criou o grupo…" e "<nome> saiu
 * do grupo" (CHAT 22.10 e 22.28): `{ id, icon, text, time, day }`, do mais
 * antigo ao mais recente. Sem avisos, o estado vazio.
 */
export default function MessageArea({ children, notices = [] }) {
  const hasNotices = notices.length > 0;

  return (
    <ScrollView
      accessibilityLabel="Mensagens da conversa"
      contentContainerStyle={[styles.content, hasNotices ? styles.toBottom : styles.centered]}
      showsVerticalScrollIndicator={false}
      style={styles.area}
    >
      {hasNotices ? (
        <View accessibilityLabel="Avisos da conversa" style={styles.notices}>
          {groupByDay(notices).map((group) => (
            <View key={`${group.day}-${group.items[0].id}`} style={styles.group}>
              {group.day ? (
                <View style={styles.dayChip}>
                  <Text style={styles.dayText}>{group.day}</Text>
                </View>
              ) : null}
              {group.items.map((notice) => (
                <View
                  accessibilityLabel={[notice.text, notice.time].filter(Boolean).join(", ")}
                  accessible
                  key={notice.id}
                  style={styles.notice}
                >
                  {notice.icon ? <Icon color={colors.icon.muted} name={notice.icon} size={16} /> : null}
                  <Text style={styles.noticeText}>{notice.text}</Text>
                </View>
              ))}
            </View>
          ))}
        </View>
      ) : null}
      {children ??
        (hasNotices ? null : (
          <View style={styles.empty}>
            <View style={styles.icon}>
              <Icon color={colors.brand.primary} name="chat" size={26} />
            </View>
            <Text style={styles.title}>Nenhuma mensagem por aqui</Text>
            <Text style={styles.description}>As mensagens desta conversa aparecem aqui.</Text>
          </View>
        ))}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  area: { flex: 1, backgroundColor: colors.background.default },
  content: {
    flexGrow: 1,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    padding: 12,
  },
  centered: { justifyContent: "center" },
  toBottom: { justifyContent: "flex-end" },
  notices: { gap: 12 },
  group: { alignItems: "center", gap: 8 },
  dayChip: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: colors.palette.yellow[50],
  },
  dayText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.secondary,
  },
  notice: {
    alignSelf: "stretch",
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 8,
    backgroundColor: colors.palette.grey[100],
  },
  noticeText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    flexShrink: 1,
    color: colors.text.secondary,
    textAlign: "center",
  },
  empty: { alignItems: "center", gap: 8, paddingVertical: 32 },
  icon: {
    width: 52,
    height: 52,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 26,
    backgroundColor: colors.surface.tint,
  },
  title: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  description: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
});
