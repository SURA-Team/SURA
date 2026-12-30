import { createContext, useContext, useEffect, useRef, useState } from "react";
import {
  Keyboard,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import * as SafeArea from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { KeyboardFocusProvider } from "@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext";
import DateField from "@/components/ui/DateField";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import { keyboardOverlap } from "@/features/properties/components/PropertyManagersSheet";
import { colors, fontVariants } from "@/theme";
import {
  HISTORY_PERIODS,
  HISTORY_PERIOD_OPTIONS,
  findPeriodErrors,
  formatApplyLabel,
  formatClearLabel,
  getDefaultHistoryFilters,
  getHistoryActionOptions,
  hasPeriodError,
  maskDate,
  toggleAction,
  togglePeriod,
} from "../../history-filters";

// As margens da área segura, quando há provedor, como na folha dos responsáveis.
const InsetsContext = SafeArea.SafeAreaInsetsContext ?? createContext(null);

const KEYBOARD_TOP_GAP = 8;
const KEYBOARD_SHOW_EVENT = Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow";
const KEYBOARD_HIDE_EVENT = Platform.OS === "ios" ? "keyboardWillHide" : "keyboardDidHide";

/** `screenY` do teclado aberto, ou `null`: a folha sobe, porque o `Modal` não. */
function useKeyboardTop() {
  const [keyboardTop, setKeyboardTop] = useState(null);

  useEffect(() => {
    const show = Keyboard.addListener(KEYBOARD_SHOW_EVENT, (event) =>
      setKeyboardTop(event.endCoordinates.screenY),
    );
    const hide = Keyboard.addListener(KEYBOARD_HIDE_EVENT, () => setKeyboardTop(null));

    return () => {
      show.remove();
      hide.remove();
    };
  }, []);

  return keyboardTop;
}

function FilterChip({ label, selected, role, onPress }) {
  return (
    <Pressable
      accessibilityLabel={label}
      accessibilityRole={role}
      accessibilityState={{ checked: selected }}
      onPress={onPress}
      style={({ pressed }) => [
        styles.chip,
        selected && styles.chipSelected,
        pressed && styles.pressed,
      ]}
    >
      {selected ? <Icon color={colors.brand.primary} name="check" size={16} /> : null}
      <Text style={[styles.chipText, selected && styles.chipTextSelected]}>{label}</Text>
    </Pressable>
  );
}

/**
 * Folha "Filtrar histórico" (HIST 12.11, 12.12 e 12.17; PROP 09.31): período e
 * tipo de evento. As escolhas só valem em "Ver eventos"; com o período inválido, a
 * folha continua aberta, com o erro, e nada é consultado (cenário 2.3).
 *
 * Quem usa monta a folha só enquanto ela está aberta, para cada abertura começar
 * com os filtros aplicados.
 *
 * @param {object} filters filtros aplicados.
 * @param {string} subject `HISTORY_SUBJECTS`, que define os tipos de evento.
 * @param {(filters: object) => Promise<number>} [onCount] total de eventos que as
 *   escolhas vão mostrar, para "Ver 2 eventos"; memorizada com `useCallback`.
 *   Sem ela, o botão é "Ver eventos" (PROP 09.31).
 */
export default function HistoryFilterSheet({ filters, subject, onCount, onApply, onClose }) {
  const insets = useContext(InsetsContext);
  const keyboardTop = useKeyboardTop();
  const [overlayLayout, setOverlayLayout] = useState(null);
  const [draft, setDraft] = useState(filters);
  // A data incompleta só é acusada ao aplicar.
  const [isSubmitted, setIsSubmitted] = useState(false);
  // Total guardado com o rascunho que o contou.
  const [count, setCount] = useState({ draft: null, total: null });
  const scrollRef = useRef(null);
  const datesTopRef = useRef(0);
  const isDateFocusedRef = useRef(false);
  const errors = findPeriodErrors(draft);
  const isCustom = draft.period === HISTORY_PERIODS.CUSTOM;

  useEffect(() => {
    if (!onCount || hasPeriodError(draft)) return undefined;

    let isCurrent = true;
    onCount(draft).then(
      (total) => {
        if (isCurrent) setCount({ draft, total });
      },
      () => {
        // Sem a contagem, o botão continua valendo, como "Ver eventos".
      },
    );

    return () => {
      isCurrent = false;
    };
  }, [draft, onCount]);

  const lift = keyboardOverlap(overlayLayout, keyboardTop);
  const sheetLayout =
    lift > 0 && overlayLayout
      ? {
          maxHeight: Math.max(
            0,
            overlayLayout.height - lift - (insets?.top ?? 0) - KEYBOARD_TOP_GAP,
          ),
          paddingBottom: 12,
        }
      : { paddingBottom: Math.max(insets?.bottom ?? 0, 16) };

  function changeDraft(next) {
    setDraft(next);
    setIsSubmitted(false);
  }

  // A folha já sobe com o teclado; aqui só se garante que as datas fiquem à vista
  // quando a área de rolagem encolhe.
  function showDates() {
    if (isDateFocusedRef.current) scrollRef.current?.scrollTo({ y: datesTopRef.current });
  }

  function handleDateFocus() {
    isDateFocusedRef.current = true;
    showDates();
  }

  function handleApply() {
    if (hasPeriodError(draft)) {
      setIsSubmitted(true);
      return;
    }
    onApply(draft);
  }

  const formatError = isSubmitted ? (errors.from ?? errors.to) : undefined;

  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent transparent visible>
      <Pressable
        accessibilityLabel="Fechar"
        // Senão, o leitor de tela do iPhone lê a folha inteira como um botão só e não
        // chega às datas nem ao calendário. Para ele, quem fecha é o "x".
        accessible={false}
        onLayout={(event) => setOverlayLayout(event.nativeEvent.layout)}
        onPress={onClose}
        style={[styles.overlay, lift > 0 && { paddingBottom: lift }]}
      >
        {/* O toque dentro da folha não pode fechá-la junto com o de fora. */}
        <Pressable accessible={false} onPress={() => {}} style={[styles.sheet, sheetLayout]}>
          <View style={styles.handle} />
          <View style={styles.header}>
            <Text accessibilityRole="header" style={styles.title}>
              Filtrar histórico
            </Text>
            <Pressable
              accessibilityLabel="Fechar"
              accessibilityRole="button"
              onPress={onClose}
              style={styles.close}
            >
              <Icon color={colors.palette.grey[900]} name="x" size={20} />
            </Pressable>
          </View>

          <ScrollView
            bounces={false}
            contentContainerStyle={styles.content}
            keyboardShouldPersistTaps="handled"
            onLayout={showDates}
            ref={scrollRef}
            showsVerticalScrollIndicator={false}
            style={styles.scroll}
          >
            <Text style={styles.sectionLabel}>PERÍODO</Text>
            <View accessibilityLabel="Período" accessibilityRole="radiogroup" style={styles.chips}>
              {HISTORY_PERIOD_OPTIONS.map(({ key, label }) => (
                <FilterChip
                  key={key}
                  label={label}
                  onPress={() => changeDraft(togglePeriod(draft, key))}
                  role="radio"
                  selected={draft.period === key}
                />
              ))}
            </View>
            {isCustom ? (
              <KeyboardFocusProvider onInputFocus={handleDateFocus}>
                <View
                  onLayout={(event) => {
                    datesTopRef.current = event.nativeEvent.layout.y;
                  }}
                  style={styles.dates}
                >
                  <DateField
                    accessibilityLabel="De"
                    invalid={Boolean(errors.order || (isSubmitted && errors.from))}
                    label="DE"
                    onChangeText={(text) => changeDraft({ ...draft, from: maskDate(text) })}
                    value={draft.from}
                  />
                  <DateField
                    accessibilityLabel="Até"
                    invalid={Boolean(errors.order || (isSubmitted && errors.to))}
                    label="ATÉ"
                    onChangeText={(text) => changeDraft({ ...draft, to: maskDate(text) })}
                    value={draft.to}
                  />
                </View>
                <FieldError message={errors.order ?? formatError} />
              </KeyboardFocusProvider>
            ) : null}

            <Text style={styles.sectionLabel}>TIPO DE EVENTO</Text>
            <View style={styles.chips}>
              {getHistoryActionOptions(subject).map(({ action, label }) => (
                <FilterChip
                  key={action}
                  label={label}
                  onPress={() => changeDraft(toggleAction(draft, action))}
                  role="checkbox"
                  selected={draft.actions.includes(action)}
                />
              ))}
            </View>
          </ScrollView>

          <Button
            label={formatApplyLabel(count.draft === draft ? count.total : null)}
            onPress={handleApply}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label={formatClearLabel(draft)}
            onPress={() => changeDraft(getDefaultHistoryFilters(subject))}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: colors.overlay.modal },
  sheet: {
    maxHeight: "90%",
    paddingTop: 10,
    paddingHorizontal: 16,
    gap: 12,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    flexShrink: 0,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  header: {
    minHeight: 44,
    flexShrink: 0,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingLeft: 20,
    marginRight: -12,
    marginVertical: -8,
  },
  title: {
    ...fontVariants.inter.bold,
    flex: 1,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
  },
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  scroll: { flexGrow: 0, flexShrink: 1 },
  content: { gap: 8 },
  sectionLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginBottom: 4 },
  chip: {
    minHeight: 45,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  chipSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  chipTextSelected: { color: colors.brand.primary },
  dates: { flexDirection: "row", gap: 10 },
  button: { flexShrink: 0, borderRadius: 12 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  pressed: { opacity: 0.72 },
});
