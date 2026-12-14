import { useCallback, useState } from "react";
import AppModal from "@/components/ui/AppModal";
import CategorizeSheet from "@/features/chat/components/CategorizeSheet";
import PinDurationSheet, { PinLimitNotice } from "@/features/chat/components/PinDurationSheet";
import { withCategories } from "@/features/chat/message-categories-model";
import { FAVORITE_ACTION, favoriteActionOf, isPinnedMessage, viewerMarksOf } from "@/features/chat/saved-messages-model";
import useRealtimeStatus from "@/features/chat/useRealtimeStatus";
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
  favorite: "Não foi possível favoritar a mensagem",
  unfavorite: "Não foi possível desfavoritar a mensagem",
  categorize: "Não foi possível categorizar a mensagem",
  createCategory: "Não foi possível criar a categoria",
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
 * - "Favoritar" ou "Desfavoritar", pelo `viewerMarks` da mensagem, para todos
 *   (história 2, CHAT 34.01 e 34.02), indisponível sem conexão (CHAT 34.18).
 *   A marcação muda na hora e volta atrás na recusa, com aviso
 *   (`useFavoriteMessage`). Com ela, o menu sempre tem um item e abre também
 *   para quem não fixa, com a nota do CHAT 34.02.
 *
 * - "Categorizar" (história 3, CHAT 34.01), para todos, indisponível sem
 *   conexão (CHAT 34.18), abre a folha do CHAT 34.15 (`CategorizeSheet`). O
 *   `viewerMarks` gravado volta à conversa por `patchMessage`.
 *
 * @param {object} params
 * @param {object} [params.conversation] a `Conversation` aberta.
 * @param {ReturnType<import("@/features/chat/usePinnedMessages").default>} params.pinned
 * @param {ReturnType<import("@/features/chat/useFavoriteMessage").default>} [params.favorite]
 * @param {() => void} params.onOpenPinnedList
 * @param {(id: string, patch: Function) => boolean} [params.patchMessage] troca a
 *   mensagem na conversa (`useConversationMessages`); sem ela, não há "Categorizar".
 * @returns {{ sectionsFor: (message: object) => object[], overlays: import("react").ReactNode }}
 */
export default function useSavedMessageActions({ conversation, pinned, favorite, onOpenPinnedList, patchMessage }) {
  const [pinTarget, setPinTarget] = useState(null);
  const [categorizeTarget, setCategorizeTarget] = useState(null);
  const { isOffline } = useRealtimeStatus();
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

  const toggleFavorite = useCallback(
    async (message, marked) => {
      try {
        await favorite?.setFavorite(message, marked);
      } catch {
        setFailure(marked ? FAILURES.favorite : FAILURES.unfavorite);
      }
    },
    [favorite],
  );

  function favoriteItemFor(message) {
    const disabled = !favorite?.canMark;

    return favoriteActionOf(message) === FAVORITE_ACTION.UNFAVORITE
      ? {
          id: "unfavorite",
          icon: "star-fill",
          iconColor: colors.palette.yellow[600],
          label: "Desfavoritar",
          disabled,
          onPress: (target) => toggleFavorite(target, false),
        }
      : {
          id: "favorite",
          icon: "star-regular",
          iconColor: colors.palette.yellow[600],
          label: "Favoritar",
          description: "Só você vê",
          disabled,
          onPress: (target) => toggleFavorite(target, true),
        };
  }

  const saveCategories = useCallback(
    (saved) => {
      setCategorizeTarget(null);
      patchMessage?.(saved.id, (current) => withCategories(current, viewerMarksOf(saved).categories));
    },
    [patchMessage],
  );

  const failCategorize = useCallback((_outcome, step) => {
    setCategorizeTarget(null);
    setFailure(step === "create" ? FAILURES.createCategory : FAILURES.categorize);
  }, []);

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
    if (favorite) items.push(favoriteItemFor(message));
    if (patchMessage) {
      items.push({
        id: "categorize",
        icon: "tag",
        iconColor: colors.palette.primary[600],
        label: "Categorizar",
        description: "Organize nas suas categorias",
        disabled: isOffline,
        onPress: setCategorizeTarget,
      });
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
      {categorizeTarget ? (
        <CategorizeSheet
          message={categorizeTarget}
          onClose={() => setCategorizeTarget(null)}
          onFailure={failCategorize}
          onSaved={saveCategories}
        />
      ) : null}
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
