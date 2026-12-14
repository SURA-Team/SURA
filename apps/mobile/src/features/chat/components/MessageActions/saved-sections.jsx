import { useCallback, useState } from "react";
import AppModal from "@/components/ui/AppModal";
import PinDurationSheet, { PinLimitNotice } from "@/features/chat/components/PinDurationSheet";
import { isPinnedMessage } from "@/features/chat/saved-messages-model";
import { CONVERSATION_TYPE, SAVED_MESSAGES_ERROR_CODES } from "@/services/chat/chat-types";
import { colors } from "@/theme";

/** Id da seção desta spec no menu de ações (plano, N15). */
export const SAVED_SECTION_ID = "saved";

// Nota de quem não pode fixar (CHAT 34.02). O frame só a mostra no grupo e no
// canal: na conversa 1 pra 1 os dois fixam, e ela não se aplica.
const NO_PIN_NOTE = "Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal.";
const NOTE_TYPES = new Set([CONVERSATION_TYPE.GROUP, CONVERSATION_TYPE.CHANNEL]);

// Falhas sem frame (pedido à UX/UI): a recusa que não é a do limite.
const FAILURES = Object.freeze({
  pin: "Não foi possível fixar a mensagem",
  unpin: "Não foi possível desafixar a mensagem",
});

/**
 * As entradas desta spec no menu de ações da mensagem (SPEC-034, T034; CHAT
 * 34.01 a 34.04) e o que elas abrem.
 *
 * - "Fixar no topo" com `canPinMessages`, e "Desafixar" quando a mensagem já
 *   está fixada; sem a permissão, nenhuma das duas, e no grupo e no canal a
 *   nota do CHAT 34.02 (cenário 1.3). Quem decide é o servidor (princípio VIII).
 * - "Fixar no topo" abre "Fixar por quanto tempo?" (CHAT 34.03); a recusa
 *   `PINNED_MESSAGES_LIMIT_REACHED` abre "Já há 3 mensagens fixadas" (CHAT
 *   34.04), com "Ver mensagens fixadas" (`onOpenPinnedList`).
 * - As outras recusas avisam e buscam as fixadas de novo, porque a permissão
 *   ou a mensagem podem ter mudado.
 *
 * Favoritar e Categorizar entram nesta mesma seção nas histórias 2 e 3.
 *
 * @param {object} params
 * @param {object} [params.conversation] a `Conversation` aberta.
 * @param {ReturnType<import("@/features/chat/usePinnedMessages").default>} params.pinned
 * @param {() => void} params.onOpenPinnedList
 * @returns {{ sectionsFor: (message: object) => object[], overlays: import("react").ReactNode }}
 */
export default function useSavedMessageActions({ conversation, pinned, onOpenPinnedList }) {
  const [pinTarget, setPinTarget] = useState(null);
  const [limitVisible, setLimitVisible] = useState(false);
  const [failure, setFailure] = useState(null);
  const { pin, unpin, reload, pinnedMessages, canPinMessages } = pinned;

  const fail = useCallback(
    (title) => {
      setFailure(title);
      reload?.();
    },
    [reload],
  );

  const confirmPin = useCallback(
    async (duration) => {
      const target = pinTarget;
      if (!target) return;

      try {
        await pin(target.id, duration);
        setPinTarget(null);
      } catch (error) {
        setPinTarget(null);
        if (error?.code === SAVED_MESSAGES_ERROR_CODES.PINNED_MESSAGES_LIMIT_REACHED) {
          setLimitVisible(true);
        } else {
          fail(FAILURES.pin);
        }
      }
    },
    [fail, pin, pinTarget],
  );

  const unpinMessage = useCallback(
    async (message) => {
      try {
        await unpin(message.id);
      } catch {
        fail(FAILURES.unpin);
      }
    },
    [fail, unpin],
  );

  function sectionsFor(message) {
    if (!message) return [];

    const items = [];
    let note;
    if (canPinMessages) {
      items.push(
        isPinnedMessage(pinnedMessages, message.id)
          ? { id: "unpin", icon: "pin", iconColor: colors.palette.primary[600], label: "Desafixar", onPress: unpinMessage }
          : {
              id: "pin",
              icon: "pin",
              iconColor: colors.palette.primary[600],
              label: "Fixar no topo",
              description: "Todos os participantes veem",
              onPress: setPinTarget,
            },
      );
    } else if (NOTE_TYPES.has(conversation?.type)) {
      note = NO_PIN_NOTE;
    }

    return [{ id: SAVED_SECTION_ID, items, note }];
  }

  const overlays = (
    <>
      <PinDurationSheet onClose={() => setPinTarget(null)} onConfirm={confirmPin} visible={Boolean(pinTarget)} />
      <PinLimitNotice
        onClose={() => setLimitVisible(false)}
        onOpenPinnedList={onOpenPinnedList}
        visible={limitVisible}
      />
      <AppModal
        description="Tente de novo em alguns instantes."
        onRequestClose={() => setFailure(null)}
        primaryAction={{ label: "Entendi", onPress: () => {} }}
        title={failure ?? ""}
        variant="frame"
        visible={Boolean(failure)}
      />
    </>
  );

  return { sectionsFor, overlays };
}
