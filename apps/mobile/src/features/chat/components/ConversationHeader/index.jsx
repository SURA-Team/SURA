import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import ConversationIcon from "@/features/chat/components/ConversationIcon";
import {
  AvatarPresenceDot,
  PRESENCE_LABEL,
  presenceTextColorOf,
} from "@/features/chat/components/PresenceIndicator";
import { describeConversation, headerSubtitleOf } from "@/features/chat/conversation-presentation";
import { colors, fontVariants, typography } from "@/theme";

// O mesmo que o espaço até a lupa, para o toque do "⋮" não passar por cima dela.
const MENU_HIT_SLOP = 8;

/**
 * `Chat / Cabeçalho da conversa` (CHAT 22.10 e 22.18 a 22.20): voltar, ícone
 * ou avatar, nome e, abaixo, "Grupo · 4 participantes", "Canal · somente
 * leitura", "Colaborador inativado" ou o cargo e a propriedade do colega.
 *
 * Com `onOpenDetails`, o nome e o "⋮" abrem o detalhe do grupo ou canal
 * (participantes, dono e ações, CHAT 22.11 a 22.14).
 *
 * Com `onSearch`, a lupa ao lado do "⋮" abre a busca nas mensagens da conversa
 * (AJUSTE-006; CHAT 24.01 e 24.04).
 *
 * `subtitle` troca a linha de baixo, como o "Sem conexão" enquanto o tempo
 * real está fora (SPEC-024, CHAT 24.09).
 *
 * `presence` (SPEC-027), só na conversa 1 pra 1: `"online"` ou `"away"` põe o
 * ponto no avatar e "Online" ou "Ausente" na linha de baixo (CHAT 27.01 e
 * 27.02); `null` não mostra indicador. Com `subtitle`, a presença não aparece.
 *
 * SPEC-028 (T021; CHAT 28.06 e 28.07): `muted` põe o sino cortado ao lado do
 * nome. Com `onOpenMenu`, o "⋮" abre o menu da conversa, também na conversa 1
 * pra 1; o nome continua abrindo o detalhe.
 */
export default function ConversationHeader({
  conversation,
  onBack,
  onOpenDetails,
  onOpenMenu,
  onSearch,
  muted = false,
  subtitle: override,
  presence = null,
}) {
  const presentation = describeConversation(conversation);
  const shownPresence = override ? null : (PRESENCE_LABEL[presence] ? presence : null);
  const subtitle = override ?? (shownPresence ? PRESENCE_LABEL[shownPresence] : headerSubtitleOf(conversation));

  const identity = (
    <>
      <View>
        <ConversationIcon presentation={presentation} size={40} />
        <AvatarPresenceDot presence={shownPresence} size={40} />
      </View>
      <View style={styles.texts}>
        <View style={styles.titleLine}>
          <Text accessibilityRole="header" numberOfLines={1} style={styles.title}>
            {presentation.title}
          </Text>
          {muted ? <Icon accessibilityLabel="Silenciada" color={colors.icon.muted} name="bell-off" size={16} /> : null}
        </View>
        {subtitle ? (
          <Text
            numberOfLines={1}
            style={[styles.subtitle, shownPresence && { color: presenceTextColorOf(shownPresence) }]}
          >
            {subtitle}
          </Text>
        ) : null}
      </View>
    </>
  );

  const searchButton = onSearch ? (
    <Pressable
      accessibilityLabel="Buscar na conversa"
      accessibilityRole="button"
      onPress={onSearch}
      style={({ pressed }) => [styles.searchButton, pressed && styles.pressed]}
    >
      <Icon color={colors.palette.grey[600]} name="search" size={20} />
    </Pressable>
  ) : null;

  const menuButton = onOpenMenu ? (
    <Pressable
      accessibilityLabel="Mais opções"
      accessibilityRole="button"
      hitSlop={MENU_HIT_SLOP}
      onPress={onOpenMenu}
      style={({ pressed }) => [styles.iconButton, pressed && styles.pressed]}
    >
      <Icon color={colors.icon.default} name="dots-vertical" size={22} />
    </Pressable>
  ) : null;

  return (
    <View style={styles.header}>
      <BackArrow onBack={onBack} />
      {onOpenDetails ? (
        <>
          <Pressable
            accessibilityHint="Abre os participantes e as opções da conversa"
            accessibilityLabel={[presentation.title, subtitle].filter(Boolean).join(", ")}
            accessibilityRole="button"
            onPress={onOpenDetails}
            style={({ pressed }) => [styles.identity, pressed && styles.pressed]}
          >
            {identity}
          </Pressable>
          {searchButton}
          {menuButton ?? (
            <Pressable
              accessibilityLabel="Mais opções"
              accessibilityRole="button"
              hitSlop={MENU_HIT_SLOP}
              onPress={onOpenDetails}
              style={({ pressed }) => [styles.iconButton, pressed && styles.pressed]}
            >
              <Icon color={colors.icon.default} name="dots-vertical" size={22} />
            </Pressable>
          )}
        </>
      ) : (
        <>
          <View style={styles.identity}>{identity}</View>
          {searchButton}
          {menuButton}
        </>
      )}
    </View>
  );
}

function BackArrow({ onBack, label = "Voltar às conversas" }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole="button"
      hitSlop={10}
      onPress={onBack}
      style={({ pressed }) => [styles.iconButton, pressed && styles.pressed]}
    >
      <Icon color={colors.icon.default} name="arrow-left" size={22} />
    </Pressable>
  );
}

/**
 * Cabeçalho da thread (SPEC-030, T054; CHAT 30.12 a 30.14): voltar, o ícone
 * de thread, "Tópico" e, abaixo, "em {nome da conversa}". O "⋮" do frame não
 * tem ações definidas e fica fora até a resposta da UX/UI.
 *
 * @param {{ conversation?: object, onBack: () => void }} props
 */
export function ThreadHeader({ conversation, onBack }) {
  const conversationTitle = conversation ? describeConversation(conversation).title : null;

  return (
    <View style={styles.header}>
      <BackArrow label="Voltar à conversa" onBack={onBack} />
      <View style={styles.identity}>
        <ConversationIcon presentation={{ icon: "thread", avatar: null }} size={40} />
        <View style={styles.texts}>
          <Text accessibilityRole="header" numberOfLines={1} style={styles.title}>
            Tópico
          </Text>
          {conversationTitle ? (
            <Text numberOfLines={1} style={styles.subtitle}>
              {`em ${conversationTitle}`}
            </Text>
          ) : null}
        </View>
      </View>
    </View>
  );
}

/** Cabeçalho enquanto a conversa carrega ou falha: só o voltar. */
export function ConversationHeaderPlaceholder({ onBack }) {
  return (
    <View style={styles.header}>
      <BackArrow onBack={onBack} />
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    minHeight: 60,
    paddingHorizontal: 12,
    paddingVertical: 8,
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    borderBottomWidth: 1,
    borderBottomColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  iconButton: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
  },
  searchButton: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  pressed: { opacity: 0.72 },
  identity: { flex: 1, minWidth: 0, flexDirection: "row", alignItems: "center", gap: 10 },
  texts: { flex: 1, minWidth: 0, gap: 2 },
  titleLine: { flexDirection: "row", alignItems: "center", gap: 6 },
  title: {
    flexShrink: 1,
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.text.heading,
  },
  subtitle: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
