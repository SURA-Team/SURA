import { useLocalSearchParams } from "expo-router";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import ConversationHeader from "@/features/chat/components/ConversationHeader";
import { DETAIL_SEPARATOR } from "@/features/chat/conversation-presentation";
import {
  RESTRICTED_CONTACT_LOCK,
  RESTRICTED_SUBTITLE,
  restrictedContactCardOf,
} from "@/features/chat/request-model";
import useBackTo from "@/hooks/useBackTo";
import { CONVERSATION_TYPE } from "@/services/chat/chat-types";
import { colors, fontVariants } from "@/theme";

/** O `ChatProfile` vem da busca de colegas, em JSON no parâmetro `profile`. */
function profileFrom(raw) {
  try {
    const value = JSON.parse(Array.isArray(raw) ? raw[0] : raw ?? "{}");

    return value && typeof value === "object" ? value : {};
  } catch {
    return {};
  }
}

/**
 * Pessoa de perfil restrito, para quem não tem a permissão de conversar com
 * ela (SPEC-023, cenário 2.1; CHAT 23.15). Aberta pela busca de colegas quando o
 * Serviço de Chat recusa a conversa (`openDirectConversation`, 403): nada é criado.
 * Mostra o cartão que orienta a falar com a liderança e, no rodapé, o aviso com
 * o cadeado no lugar do campo de escrever.
 */
export default function RestrictedContactScreen() {
  const { profile: rawProfile } = useLocalSearchParams();
  const profile = profileFrom(rawProfile);
  const leave = useBackTo("/chat/new");
  const card = restrictedContactCardOf(profile);
  const subtitle = [profile.jobTitle?.name, RESTRICTED_SUBTITLE].filter(Boolean).join(DETAIL_SEPARATOR);

  return (
    <View style={styles.screen}>
      <ConversationHeader
        conversation={{ type: CONVERSATION_TYPE.DIRECT, counterpart: profile }}
        onBack={leave}
        subtitle={subtitle}
      />
      <ScrollView contentContainerStyle={styles.content}>
        <StateCard
          description={card.description}
          icon="shield"
          iconColor={colors.palette.yellow[700]}
          title={card.title}
          tone={STATE_CARD_TONES.WARNING}
          variant="frame"
        />
      </ScrollView>
      <View style={styles.lock}>
        <Icon color={colors.text.black} name="lock" size={20} />
        <Text style={styles.lockText}>{RESTRICTED_CONTACT_LOCK}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 12,
    paddingVertical: 16,
  },
  lock: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 16,
    paddingVertical: 14,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  lockText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    flex: 1,
    color: colors.text.secondary,
  },
});
