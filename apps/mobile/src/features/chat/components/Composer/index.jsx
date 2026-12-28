import { useContext, useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  Keyboard,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  useWindowDimensions,
  View,
} from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_CONTENTS, BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import FormatToolbar, { appliedFormats } from "@/features/chat/components/FormatToolbar";
import LinkPreviewCard, { LINK_PREVIEW_CARD_VARIANTS } from "@/features/chat/components/LinkPreviewCard";
import MentionList from "@/features/chat/components/MentionList";
import { firstLink } from "@/features/chat/markdown";
import { applyFormat } from "@/features/chat/markdown/apply-format";
import {
  activeMentionQuery,
  caretAfterChange,
  draftMentionsOf,
  insertMention,
  mentionSuggestions,
  mentionsForSend,
  reconcileMentions,
} from "@/features/chat/mention-model";
import CommandSuggestion from "@/features/chat/components/CommandSuggestion";
import {
  COMMAND_TYPE,
  completeTaskCommand,
  parseCommand,
  showsTaskCommandSuggestion,
} from "@/features/chat/command-model";
import {
  COMPOSER_LINE_HEIGHT,
  COMPOSER_MIN_HEIGHT,
  composerMaxHeight,
  fitWebField,
} from "@/features/chat/composer-height";
import { editSaveErrorOf } from "@/features/chat/message-change-feedback";
import { exceedsMessageLimit, isSendableText } from "@/features/chat/message-model";
import useLinkPreviewDraft, { LINK_PREVIEW_DRAFT_STATUS } from "@/features/chat/useLinkPreviewDraft";
import useMentionSuggestions from "@/features/chat/useMentionSuggestions";
import { markUserInteraction } from "@/services/chat/realtime/user-activity";
import { colors, fontVariants } from "@/theme";
import EditingBanner from "./EditingBanner";
import { ReplyingBanner } from "@/features/chat/components/ReplyQuote";
import StickerPicker from "@/features/chat/components/StickerPicker";

// Aviso do limite de tamanho (cenário 1.6; decisão da PO de 2026-11-26). O
// frame não desenha o aviso: texto e posição a confirmar com a UX/UI.
export const MESSAGE_LIMIT_NOTICE = "A mensagem passou do limite de 4.000 caracteres.";

// Dica da marcação abaixo do campo (CHAT 32.03), com o tachado de dois tis
// (resposta da UX/UI de 2026-12-15, tarefa do Suricato 7d5927e6, item 032-3).
export const MARKDOWN_HINT = "Use **negrito**, _itálico_, ~~tachado~~, `código`, listas com - e links.";

const SEND_BUTTON_SIZE = 44;

// Texto do campo vazio (CHAT 24.05).
const DEFAULT_PLACEHOLDER = "Escreva uma mensagem";

/**
 * Altura do teclado aberto. O aplicativo desenha de ponta a ponta, e o sistema
 * não encolhe a tela quando o teclado abre: o rodapé da conversa sobe por
 * conta própria, como o `KeyboardAwareScrollView` faz nas telas com rolagem.
 */
function useKeyboardHeight() {
  const [height, setHeight] = useState(0);

  useEffect(() => {
    const showEvent = Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow";
    const hideEvent = Platform.OS === "ios" ? "keyboardWillHide" : "keyboardDidHide";
    const show = Keyboard.addListener(showEvent, (event) =>
      setHeight(event?.endCoordinates?.height ?? 0),
    );
    const hide = Keyboard.addListener(hideEvent, () => setHeight(0));

    return () => {
      show?.remove?.();
      hide?.remove?.();
    };
  }, []);

  return height;
}

/**
 * No navegador, acompanha o texto linha por linha (AJUSTE-010). Roda a cada
 * desenho, antes de aparecer na tela: a altura também muda com a largura, com
 * o emoji inserido e quando o campo volta depois de uma gravação.
 */
function useWebFieldHeight(inputRef, maxHeight) {
  const isWeb = Platform.OS === "web";
  // Só para desenhar de novo quando a largura muda e o texto quebra em outro lugar.
  const [, setFieldWidth] = useState(0);

  useLayoutEffect(() => {
    if (isWeb) fitWebField(inputRef.current, maxHeight);
  });

  return isWeb ? (event) => setFieldWidth(event.nativeEvent.layout.width) : undefined;
}

/**
 * `Chat / Campo de escrever` (SPEC-024; CHAT 24.05 e 24.06), só para quem
 * escreve na conversa: a tela o esconde por `viewer.canPublish` e `readOnly`
 * (CHAT 24.08), e a regra vale no servidor (princípio VIII).
 *
 * - O botão de enviar só fica ativo com texto que não seja só espaços
 *   (cenário 1.5).
 * - Acima de 4.000 caracteres, contados por ponto de código como no servidor
 *   (pesquisa, R10), o aviso do limite aparece e o envio não acontece
 *   (cenário 1.6).
 * - Ao enviar, o campo é esvaziado na hora; um segundo toque antes disso não
 *   encontra texto, e a mensagem é enviada uma vez só (caso de borda do toque
 *   duplo).
 * - Digitar conta como interação para a conexão em tempo real (ADR-043, item 4).
 * - Com texto selecionado, a barra de formatação aparece acima do campo
 *   (SPEC-032, FR-001a; CHAT 32.02). Cada botão aplica a marcação à seleção
 *   por `applyFormat`, e o texto continua selecionado, com o botão do formato
 *   aplicado ativo. Sem seleção, a barra não aparece (CHAT 32.01 e 32.03).
 * - Com um link no texto, a prévia do primeiro aparece acima do campo
 *   (SPEC-032, `useLinkPreviewDraft`): "carregando" (CHAT 32.05), a prévia com
 *   "remover" (CHAT 32.06) ou nada, só o link, quando indisponível (CHAT
 *   32.08) ou sem conexão (CHAT 32.09). O envio leva `linkPreviewId` só da
 *   prévia pronta e não removida; durante "carregando", sai na hora, sem ela
 *   (DEC-101 q1, N16). Os envios saem na ordem dos toques, mesmo quando um
 *   espera a prévia pedida de novo (N15).
 * - Com o campo em foco e texto escrito, sem seleção e sem a prévia de link,
 *   a dica da marcação aparece abaixo do campo (CHAT 32.03). Os frames com a
 *   barra de formatação (CHAT 32.02) e com a prévia (CHAT 32.05 e 32.06) não a
 *   mostram, nem o campo vazio e sem foco (CHAT 32.01 e 32.08).
 * - Se a prévia do link do texto ficou indisponível (CHAT 32.08), o envio
 *   avisa `onSend` com `{ linkPreviewUnavailable: true }`, para a conversa
 *   mostrar a nota abaixo do balão.
 *
 * O campo fica fixo acima do teclado, fora de uma rolagem; por isso é um
 * `TextInput` próprio, na lista de exceções do `eslint.config.js`.
 *
 * Ele começa com uma linha, cresce com o texto até 6 e depois rola por dentro
 * (AJUSTE-010; `composer-height.js`). O texto de exemplo é um `Text` por cima
 * do campo, e não o `placeholder`: o do campo de várias linhas passaria para a
 * segunda linha em tela estreita, em vez de terminar com "…".
 *
 * SPEC-031 (T042 e T044; CHAT 31.05): com `edit` em edição, o campo mostra a
 * faixa "Editando mensagem" e o texto da edição, e o botão vira o salvar, que
 * fica desabilitado sem `edit.canSave` (texto vazio, só espaços ou igual ao
 * atual; DEC-100 q1), sem mensagem de erro. O estado da edição é de
 * `useMessageEditDraft`; o texto que estava sendo escrito volta depois. Se
 * salvar falha, o campo continua em edição com o rascunho, e o erro aparece
 * logo acima da linha do campo (CHAT 31.17).
 *
 * Em edição, a barra de formatação e a dica da marcação não aparecem. A
 * prévia de link segue a regra N12 da SPEC-032 (T077): com o mesmo primeiro
 * link, o campo mostra a prévia atual da mensagem (`edit.originalLinkPreview`),
 * com "remover", sem pedir de novo, e o salvar manda `linkPreviewId` ausente;
 * removida, manda `null`. Com um link novo, a prévia dele é pedida como na
 * mensagem nova, e o salvar manda o `id` novo quando ela está pronta, ou
 * `null` quando a mensagem tinha prévia. O servidor confere tudo de novo.
 *
 * @param {ReturnType<import("@/features/chat/useMessageEditDraft").default>} [edit]
 * SPEC-030 (T038 e T039; CHAT 30.06, 30.07 e 30.09): com `mention`, digitar
 * `@` no começo do texto ou depois de um espaço abre a lista de menções acima
 * do campo, com quem participa e, quando vale, `@todos`. Escolher troca o
 * `@busca` por `@Nome` e guarda a menção; mexer no trecho da menção a tira. O
 * envio e o salvar da edição levam `mentions` no formato do contrato. A edição
 * começa com as menções da mensagem. Sem conexão, a lista não abre
 * (CHAT 30.21: mencionar volta quando a internet voltar).
 *
 * @param {(body: string, options?: { linkPreviewId?: string,
 *   linkPreviewUnavailable?: boolean, mentions?: object[] }) => boolean} onSend
 * @param {boolean} [isOffline] sem conexão: a prévia não é pedida (CHAT 32.09).
 * @param {object} [context] quem pergunta, só para o mock.
 * @param {{ conversationId: string, conversationType: string, canPublish: boolean,
 *   viewerId?: string }} [mention] a conversa, para a lista de menções.
 *
 * SPEC-030 (T054; CHAT 30.10 e 30.12): com `reply`, a faixa "Respondendo a
 * {nome}" aparece acima do campo, e o "x" chama `reply.onCancel`; quem envia
 * a citação é a tela, no `onSend`. Fora da edição. `placeholder` troca o texto
 * do campo vazio ("Responder no tópico" na thread).
 *
 * @param {{ replyTo: object, onCancel: () => void }} [reply]
 * @param {string} [placeholder]
 *
 * SPEC-030 (T078; CHAT 30.20): com `command`, o texto começando pelo /tarefa
 * mostra a sugestão acima do campo, e o toque completa o comando. Enviar
 * "/tarefa texto" não manda nada para a conversa: o campo é esvaziado e
 * `command.onTask(texto)` abre a criação de tarefa (cenário 5.2). Outro comando,
 * como /tarefas, também não é enviado e fica no campo; `command.onUnknown(nome)`
 * avisa a tela (cenário 5.5; o aviso visual espera a UX/UI).
 *
 * @param {{ onTask: (text: string) => void, onUnknown?: (name: string) => void }} [command]
 */
export default function Composer({
  onSend,
  edit,
  isOffline = false,
  context,
  mention,
  reply,
  placeholder = DEFAULT_PLACEHOLDER,
  onSendSticker,
  command,
  attachments,
}) {
  const [text, setText] = useState("");
  // SPEC-030 (T063): o seletor de emojis e figurinhas do `smile` (CHAT 30.02 e 30.03).
  const [isPickerOpen, setPickerOpen] = useState(false);
  const [isFocused, setIsFocused] = useState(false);
  // O texto atual para o toque no botão, que pode chegar antes da nova
  // renderização (toque duplo).
  const textRef = useRef("");
  // Seleção do campo, para a barra de formatação. `forcedSelection` só vale
  // depois de um botão de formatação, até o campo informar a seleção nova.
  const [selection, setSelection] = useState({ start: 0, end: 0 });
  const [forcedSelection, setForcedSelection] = useState(null);
  const insets = useContext(SafeAreaInsetsContext);
  const keyboardHeight = useKeyboardHeight();
  const linkPreview = useLinkPreviewDraft(text, { isOffline, context });
  // Envios em ordem: o seguinte espera o anterior decidir a prévia.
  const sendQueueRef = useRef(Promise.resolve());
  const waitingSendsRef = useRef(0);
  // O layout do Chat já reserva a área segura inferior abaixo do rodapé.
  const keyboardInset = Math.max(0, keyboardHeight - (insets?.bottom ?? 0));
  const { fontScale, height: windowHeight } = useWindowDimensions();
  const maxHeight = composerMaxHeight({ fontScale, visibleHeight: windowHeight - keyboardHeight });
  const isEditing = Boolean(edit?.isEditing);
  const inputRef = useRef(null);
  const handleFieldLayout = useWebFieldHeight(inputRef, maxHeight);
  const editingId = isEditing ? edit.messageId : null;
  // SPEC-032 (T077, N12): a prévia na edição.
  const editDraft = isEditing ? edit.draft : "";
  const originalPreview = isEditing ? (edit.originalLinkPreview ?? null) : null;
  const [removedOriginalFor, setRemovedOriginalFor] = useState(null);
  // A remoção da prévia atual vale só para a edição aberta: outra edição, ou a
  // mesma aberta de novo, começa com ela.
  const [shownEditingId, setShownEditingId] = useState(editingId);
  if (shownEditingId !== editingId) {
    setShownEditingId(editingId);
    setRemovedOriginalFor(null);
  }
  const editLink = firstLink(editDraft);
  const keepsOriginal =
    Boolean(originalPreview) && removedOriginalFor !== editingId && editLink === originalPreview.url;
  // O link da prévia atual não é pedido de novo; um link novo, sim.
  const editLinkPreview = useLinkPreviewDraft(
    isEditing && editLink !== originalPreview?.url ? editDraft : "",
    { isOffline, context },
  );

  // SPEC-030: as menções do texto novo e as da edição aberta (UTF-16).
  // Num `ref`: o texto, que muda junto, já redesenha o campo.
  const mentionsRef = useRef([]);
  const [editMentions, setEditMentions] = useState({ id: null, items: [] });
  if (editMentions.id !== editingId) {
    setEditMentions({
      id: editingId,
      items: isEditing ? draftMentionsOf(edit.original ?? "", edit.originalMentions) : [],
    });
  }

  // O campo recebe o foco ao abrir a edição (CHAT 31.05).
  useEffect(() => {
    if (editingId) inputRef.current?.focus?.();
  }, [editingId]);

  // E ao escolher responder citando (CHAT 30.10).
  const replyingId = reply?.replyTo?.messageId ?? null;
  useEffect(() => {
    if (replyingId) inputRef.current?.focus?.();
  }, [replyingId]);

  const shownText = isEditing ? edit.draft : text;
  const caret = selection.start === selection.end ? selection.end : -1;
  const mentionQuery = mention && !isOffline ? activeMentionQuery(shownText, caret) : null;
  const mentionSource = useMentionSuggestions(mention?.conversationId, {
    active: Boolean(mentionQuery),
    context,
  });
  const suggestions =
    mentionQuery && mentionSource.status === "ready"
      ? mentionSuggestions(mentionQuery.query, mentionSource.participants, {
          viewerId: mention.viewerId ?? context?.userId,
          conversationType: mention.conversationType,
          canPublish: mention.canPublish,
        })
      : null;
  const overLimit = exceedsMessageLimit(shownText);
  const canSend = isEditing ? Boolean(edit.canSave) : isSendableText(text);
  const saveError = isEditing ? editSaveErrorOf(edit) : null;
  const hasSelection = !isEditing && text.length > 0 && selection.start !== selection.end;

  function updateMentions(next) {
    mentionsRef.current = next;
  }

  // O cursor segue a troca do texto; a seleção avisada pelo campo prevalece.
  function followCaret(previous, value) {
    const caretAt = caretAfterChange(previous, value);
    setSelection({ start: caretAt, end: caretAt });
  }

  function handleChange(value) {
    followCaret(textRef.current, value);
    updateMentions(reconcileMentions(textRef.current, value, mentionsRef.current));
    textRef.current = value;
    setText(value);
    markUserInteraction();
  }

  /** O emoji da aba "Emojis" entra no lugar da seleção, e o cursor fica depois dele. */
  function handleInsertEmoji(emoji) {
    const current = textRef.current;
    const start = Math.min(selection.start, current.length);
    const end = Math.min(Math.max(selection.end, start), current.length);
    const value = `${current.slice(0, start)}${emoji}${current.slice(end)}`;
    const caret = start + emoji.length;
    updateMentions(reconcileMentions(current, value, mentionsRef.current));
    textRef.current = value;
    setText(value);
    setSelection({ start: caret, end: caret });
    setForcedSelection({ start: caret, end: caret });
    markUserInteraction();
  }

  function handleSticker(stickerId) {
    markUserInteraction();
    onSendSticker?.(stickerId);
  }

  function handleSelectMention(target) {
    if (!mentionQuery) return;
    const current = isEditing ? editMentions.items : mentionsRef.current;
    const result = insertMention(shownText, current, mentionQuery, target);
    const nextSelection = { start: result.caret, end: result.caret };
    if (isEditing) {
      setEditMentions({ id: editingId, items: result.mentions });
      edit.setDraft(result.text);
    } else {
      updateMentions(result.mentions);
      textRef.current = result.text;
      setText(result.text);
    }
    setSelection(nextSelection);
    setForcedSelection(nextSelection);
    // O toque na lista tira o foco do campo: ele volta, com o cursor depois da menção.
    inputRef.current?.focus?.();
    markUserInteraction();
  }

  function handleSelectionChange(event) {
    const next = event?.nativeEvent?.selection;
    if (!next) return;
    setSelection({ start: next.start, end: next.end });
    setForcedSelection(null);
  }

  function handleFormat(format) {
    const result = applyFormat(textRef.current, selection, format);
    updateMentions(reconcileMentions(textRef.current, result.text, mentionsRef.current));
    textRef.current = result.text;
    setText(result.text);
    setSelection(result.selection);
    setForcedSelection(result.selection);
    markUserInteraction();
  }

  function handleEditChange(value) {
    followCaret(edit.draft, value);
    setEditMentions({ id: editingId, items: reconcileMentions(edit.draft, value, editMentions.items) });
    edit.setDraft(value);
    markUserInteraction();
  }

  /** `linkPreviewId` do salvar, pela regra N12: ausente, `null` ou o `id` novo. */
  function editLinkPreviewChoice() {
    if (keepsOriginal) return {};
    if (editLinkPreview.status === LINK_PREVIEW_DRAFT_STATUS.READY && editLinkPreview.preview) {
      return { linkPreviewId: editLinkPreview.preview.id };
    }

    return originalPreview ? { linkPreviewId: null } : {};
  }

  function handleSend() {
    if (isEditing) {
      const editedMentions = mentionsForSend(edit.draft, editMentions.items);
      edit.save({ ...editLinkPreviewChoice(), ...(editedMentions.length > 0 ? { mentions: editedMentions } : {}) });
      return;
    }

    const body = textRef.current;
    if (!isSendableText(body)) return;

    // SPEC-030 (T078): o comando não vai para a conversa.
    const parsed = command ? parseCommand(body) : null;
    if (parsed?.type === COMMAND_TYPE.UNKNOWN) {
      command.onUnknown?.(parsed.name);
      return;
    }
    if (parsed?.type === COMMAND_TYPE.TASK) {
      updateMentions([]);
      textRef.current = "";
      setText("");
      setSelection({ start: 0, end: 0 });
      setForcedSelection(null);
      command.onTask(parsed.text);
      return;
    }

    const sentMentions = mentionsForSend(body, mentionsRef.current);
    const withMentions = sentMentions.length > 0 ? { mentions: sentMentions } : {};
    updateMentions([]);
    textRef.current = "";
    setText("");
    setSelection({ start: 0, end: 0 });
    setForcedSelection(null);
    const withPreview = linkPreview.status === LINK_PREVIEW_DRAFT_STATUS.READY;
    const previewUnavailable = linkPreview.status === LINK_PREVIEW_DRAFT_STATUS.UNAVAILABLE;
    const preview = linkPreview.takeForSend(body).catch(() => null);
    // Sem prévia pronta e sem envio esperando, sai na hora (DEC-101 q1).
    if (!withPreview && waitingSendsRef.current === 0) {
      if (previewUnavailable) onSend?.(body, { linkPreviewUnavailable: true, ...withMentions });
      else if (sentMentions.length > 0) onSend?.(body, withMentions);
      else onSend?.(body);
      return;
    }

    waitingSendsRef.current += 1;
    sendQueueRef.current = sendQueueRef.current
      .then(() => preview)
      .then((linkPreviewId) => {
        if (linkPreviewId) onSend?.(body, { linkPreviewId, ...withMentions });
        else if (previewUnavailable) onSend?.(body, { linkPreviewUnavailable: true, ...withMentions });
        else if (sentMentions.length > 0) onSend?.(body, withMentions);
        else onSend?.(body);
      })
      .catch(() => {})
      .finally(() => {
        waitingSendsRef.current -= 1;
      });
  }

  function handleSelectCommand() {
    const value = completeTaskCommand(textRef.current);
    const caretAt = value.length;
    updateMentions(reconcileMentions(textRef.current, value, mentionsRef.current));
    textRef.current = value;
    setText(value);
    setSelection({ start: caretAt, end: caretAt });
    setForcedSelection({ start: caretAt, end: caretAt });
    inputRef.current?.focus?.();
    markUserInteraction();
  }

  function handleRemovePreview() {
    markUserInteraction();
    if (!isEditing) linkPreview.remove();
    else if (keepsOriginal) setRemovedOriginalFor(editingId);
    else editLinkPreview.remove();
  }

  const previewLoading = linkPreview.status === LINK_PREVIEW_DRAFT_STATUS.LOADING;
  const previewReady = linkPreview.status === LINK_PREVIEW_DRAFT_STATUS.READY && linkPreview.preview;
  const editPreviewReady =
    editLinkPreview.status === LINK_PREVIEW_DRAFT_STATUS.READY && editLinkPreview.preview;
  const shownPreviewLoading = isEditing
    ? !keepsOriginal && editLinkPreview.status === LINK_PREVIEW_DRAFT_STATUS.LOADING
    : previewLoading;
  let shownPreview = previewReady ? linkPreview.preview : null;
  if (isEditing) shownPreview = keepsOriginal ? originalPreview : editPreviewReady || null;
  // SPEC-030: o `smile` só fora da edição e onde a tela envia figurinha.
  const showsSmile = !isEditing && typeof onSendSticker === "function";
  // SPEC-030 (CHAT 30.20): a sugestão do /tarefa, fora da edição e sem a lista de menções.
  const showsCommand = Boolean(command) && !isEditing && !suggestions && showsTaskCommandSuggestion(text);
  const showsHint =
    !showsCommand &&
    !isEditing &&
    isFocused &&
    text.length > 0 &&
    !hasSelection &&
    !previewLoading &&
    !previewReady &&
    !suggestions;

  // SPEC-029 (CHAT 29.09 a 29.11): a gravação toma o lugar do campo.
  if (attachments?.recorder) {
    return <View style={[styles.recorderContainer, { paddingBottom: 8 + keyboardInset }]}>{attachments.recorder}</View>;
  }
  // SPEC-029 (`Chat / Campo de escrever`, estados "Anexo" e "Áudio"): o "+"
  // fora da edição, e o microfone no lugar do enviar com o campo vazio.
  const showsAttach = !isEditing && typeof attachments?.onAttach === "function";
  const showsMic = !isEditing && typeof attachments?.onRecordAudio === "function" && text.length === 0;

  return (
    <View style={[styles.container, { paddingBottom: 8 + keyboardInset }]}>
      {overLimit ? (
        <Text accessibilityLiveRegion="polite" accessibilityRole="alert" style={styles.limit}>
          {MESSAGE_LIMIT_NOTICE}
        </Text>
      ) : null}
      {isEditing ? <EditingBanner onCancel={edit.cancel} original={edit.original} /> : null}
      {!isEditing && reply?.replyTo ? (
        // 8 pontos até a linha do campo (CHAT 30.10), com o `gap` de 6.
        <View style={styles.toolbar}>
          <ReplyingBanner onCancel={reply.onCancel} replyTo={reply.replyTo} />
        </View>
      ) : null}
      {saveError ? (
        <View accessibilityLiveRegion="polite" accessibilityRole="alert" accessible style={styles.saveError}>
          <Icon color={colors.palette.red[700]} name="alert-circle" size={16} />
          <Text style={styles.saveErrorText}>{saveError}</Text>
        </View>
      ) : null}
      {shownPreviewLoading || shownPreview ? (
        <View style={styles.preview}>
          <LinkPreviewCard
            context={context}
            loading={shownPreviewLoading}
            onRemove={handleRemovePreview}
            preview={shownPreview}
            variant={LINK_PREVIEW_CARD_VARIANTS.COMPOSER}
          />
        </View>
      ) : null}
      {suggestions ? (
        <View style={styles.mentions}>
          <MentionList
            conversationType={mention.conversationType}
            onSelect={handleSelectMention}
            suggestions={suggestions}
            totalItems={mentionSource.totalItems}
          />
        </View>
      ) : null}
      {showsCommand ? (
        <View style={styles.mentions}>
          <CommandSuggestion onSelect={handleSelectCommand} />
        </View>
      ) : null}
      {hasSelection ? (
        <View style={styles.toolbar}>
          <FormatToolbar active={appliedFormats(text, selection)} onFormat={handleFormat} />
        </View>
      ) : null}
      <View style={styles.row}>
        {showsAttach ? (
          <Pressable
            accessibilityLabel="Anexar"
            accessibilityRole="button"
            onPress={attachments.onAttach}
            style={({ pressed }) => [styles.roundAction, pressed && styles.smilePressed]}
            testID="composer-attach"
          >
            <Icon color={colors.palette.primary[600]} name="plus-phosphor" size={20} />
          </Pressable>
        ) : null}
        <View onLayout={handleFieldLayout} style={styles.field}>
          <TextInput
            accessibilityLabel={placeholder}
            multiline
            onBlur={() => setIsFocused(false)}
            onChangeText={isEditing ? handleEditChange : handleChange}
            onFocus={() => setIsFocused(true)}
            onSelectionChange={handleSelectionChange}
            ref={inputRef}
            // O navegador reserva duas linhas quando não recebe a quantidade.
            rows={Platform.OS === "web" ? 1 : undefined}
            selection={forcedSelection ?? undefined}
            style={[
              styles.input,
              { maxHeight },
              (isFocused || shownText.length > 0) && styles.inputActive,
              showsSmile && styles.inputWithSmile,
            ]}
            textAlignVertical="center"
            value={shownText}
          />
          {shownText.length === 0 ? (
            // O leitor de tela já lê este texto no nome do campo.
            <View
              aria-hidden
              style={[styles.placeholder, showsSmile && styles.placeholderWithSmile]}
              testID="composer-placeholder"
            >
              <Text ellipsizeMode="tail" numberOfLines={1} style={styles.placeholderText}>
                {placeholder}
              </Text>
            </View>
          ) : null}
          {showsSmile ? (
            <Pressable
              accessibilityLabel="Emojis e figurinhas"
              accessibilityRole="button"
              hitSlop={4}
              onPress={() => setPickerOpen(true)}
              style={({ pressed }) => [styles.smile, pressed && styles.smilePressed]}
              testID="composer-smile"
            >
              <Icon color={colors.palette.grey[500]} name="smile" size={20} />
            </Pressable>
          ) : null}
        </View>
        {showsMic ? (
          <Pressable
            accessibilityLabel="Gravar áudio"
            accessibilityRole="button"
            onPress={attachments.onRecordAudio}
            style={({ pressed }) => [styles.roundAction, pressed && styles.smilePressed]}
            testID="composer-mic"
          >
            <Icon color={colors.palette.primary[600]} name="mic" size={20} />
          </Pressable>
        ) : (
        <Button
          accessibilityLabel={isEditing ? "Salvar edição" : "Enviar mensagem"}
          content={BUTTON_CONTENTS.ICON_ONLY}
          disabled={!canSend}
          iconColor={canSend ? colors.text.onBrand : colors.palette.grey[400]}
          iconLeft={isEditing ? "check" : "send"}
          onPress={handleSend}
          size={BUTTON_SIZES.MEDIUM}
          style={[styles.send, canSend ? styles.sendActive : styles.sendInactive]}
        />
        )}
      </View>
      {showsHint ? <Text style={styles.hint}>{MARKDOWN_HINT}</Text> : null}
      {showsSmile ? (
        <StickerPicker
          onClose={() => setPickerOpen(false)}
          onEmoji={handleInsertEmoji}
          onSticker={handleSticker}
          visible={isPickerOpen}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    paddingTop: 8,
    paddingHorizontal: 12,
    gap: 6,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  row: { flexDirection: "row", alignItems: "flex-end", gap: 8 },
  // SPEC-029: a barra da gravação, sem o espaço lateral do campo (CHAT 29.09).
  recorderContainer: {
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    backgroundColor: colors.surface.default,
  },
  // "+" e microfone (`Chat / Campo de escrever`, estados "Anexo" e "Áudio").
  roundAction: {
    width: SEND_BUTTON_SIZE,
    height: SEND_BUTTON_SIZE,
    borderRadius: SEND_BUTTON_SIZE / 2,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  field: { flex: 1 },
  // O `smile` dentro do campo, à direita (CHAT 30.03, `Chat / Campo de escrever`).
  inputWithSmile: { paddingRight: 41 },
  smile: {
    position: "absolute",
    right: 2,
    bottom: 0,
    width: SEND_BUTTON_SIZE,
    height: SEND_BUTTON_SIZE,
    alignItems: "center",
    justifyContent: "center",
  },
  smilePressed: { opacity: 0.72 },
  // 8 pontos entre a barra e o campo (CHAT 32.02), com o `gap` de 6.
  toolbar: { marginBottom: 2 },
  // A lista de menções logo acima do campo (CHAT 30.06).
  mentions: { marginBottom: 2 },
  // 8 pontos entre a prévia de link e o campo (CHAT 32.05 e 32.06).
  preview: { marginBottom: 2 },
  // Com a borda, o texto fica a 14 das laterais, e uma linha ocupa 44 de altura.
  input: {
    minHeight: COMPOSER_MIN_HEIGHT,
    paddingHorizontal: 13,
    paddingVertical: 9.5,
    borderRadius: 22,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.brown[100],
    fontSize: 16,
    lineHeight: COMPOSER_LINE_HEIGHT,
    ...fontVariants.inter.regular,
    color: colors.text.input,
  },
  // A borda cresce 1 para dentro: o texto não sai do lugar.
  inputActive: {
    borderWidth: 2,
    borderColor: colors.palette.primary[600],
    paddingHorizontal: 12,
    paddingVertical: 8.5,
  },
  placeholder: {
    position: "absolute",
    top: 0,
    right: 14,
    bottom: 0,
    left: 14,
    justifyContent: "center",
    // O toque passa para o campo.
    pointerEvents: "none",
  },
  placeholderWithSmile: { right: 42 },
  placeholderText: {
    fontSize: 16,
    lineHeight: COMPOSER_LINE_HEIGHT,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  send: {
    alignSelf: "flex-end",
    width: SEND_BUTTON_SIZE,
    height: SEND_BUTTON_SIZE,
    borderRadius: SEND_BUTTON_SIZE / 2,
    paddingHorizontal: 0,
    // O estado inativo tem cor própria (CHAT 24.05), sem a transparência
    // padrão do botão desabilitado.
    opacity: 1,
  },
  sendActive: {
    borderColor: colors.palette.primary[600],
    backgroundColor: colors.palette.primary[600],
  },
  sendInactive: {
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.palette.grey[200],
  },
  // 8 pontos entre o campo e a dica (CHAT 32.03), com o `gap` de 6.
  hint: {
    marginTop: 2,
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  // Falha ao salvar a edição (CHAT 31.17, "Erro").
  saveError: { flexDirection: "row", alignItems: "center", gap: 6 },
  saveErrorText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
  limit: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.red[700],
  },
});
