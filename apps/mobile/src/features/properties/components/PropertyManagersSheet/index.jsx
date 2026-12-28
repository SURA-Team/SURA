import { createContext, useContext, useEffect, useRef, useState } from "react";
import {
  Keyboard,
  LayoutAnimation,
  Modal,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import * as SafeArea from "react-native-safe-area-context";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import SearchField from "@/components/ui/SearchField";
import { formatManagerLink } from "@/features/properties/property-presentation";
import { colors, fontVariants, typography } from "@/theme";

// As margens da área segura, quando há provedor. Sem ele (o pop-up da
// reativação) ou sem o contexto (testes que simulam o pacote), a margem é a
// mínima.
const InsetsContext = SafeArea.SafeAreaInsetsContext ?? createContext(null);

/** Folga entre o topo da tela (abaixo da área segura) e a folha erguida pelo teclado. */
const KEYBOARD_TOP_GAP = 8;

// No iOS, o aviso chega antes de o teclado se mover, e a folha sobe junto com
// ele; no Android, só o aviso de depois existe.
const KEYBOARD_SHOW_EVENT = Platform.OS === "ios" ? "keyboardWillShow" : "keyboardDidShow";
const KEYBOARD_HIDE_EVENT = Platform.OS === "ios" ? "keyboardWillHide" : "keyboardDidHide";

/**
 * Quanto o teclado cobre da folha: a distância entre o fim da camada escura e o
 * topo do teclado. Quando a janela já encolheu com o teclado (Android sem
 * edge-to-edge), a camada termina acima dele e nada precisa subir.
 *
 * @param {{ y: number, height: number } | null} overlay posição da camada na janela.
 * @param {number | null} keyboardTop `screenY` do teclado aberto, ou `null`.
 */
export function keyboardOverlap(overlay, keyboardTop) {
  if (!overlay || keyboardTop == null) return 0;
  return Math.max(0, overlay.y + overlay.height - keyboardTop);
}

/** Espera entre a digitação e a busca no servidor. */
const SEARCH_DEBOUNCE_MS = 300;

/** Texto do estado indisponível da escolha de responsáveis (PROP 13.06). */
export const MANAGER_CANDIDATES_UNAVAILABLE =
  "Não foi possível carregar as pessoas agora. Tente novamente em alguns instantes.";

/**
 * Folha inferior "Adicionar responsáveis" (PROP 13.02): busca por nome nos
 * candidatos de `listPropertyManagers` e seleção de várias pessoas de uma vez,
 * confirmada em "Adicionar (N)".
 *
 * Quem já é responsável não aparece (`excludedIds`), e a seleção para em
 * `remaining`, o que ainda cabe no limite de 5 (FR-011): as demais caixas
 * ficam desabilitadas. O servidor confere a lista ao salvar (constituição, VIII).
 *
 * Cada pessoa mostra, abaixo do nome, "cargo · propriedade" do vínculo, quando
 * a busca os traz (research D10).
 *
 * @param {(query: string) => Promise<{ id: string, name: string, jobTitleName?: string,
 *   linkPropertyName?: string }[]>} onSearch
 * @param {{ id: string, name: string }[]} [initialItems] resultado da busca
 *   vazia, já carregado pelo campo, para a folha abrir sem esperar.
 * @param {(people: object[]) => void} onConfirm recebe as pessoas na ordem em
 *   que foram marcadas.
 *
 * Quem usa monta a folha só enquanto ela está aberta, para cada abertura
 * começar limpa, sem busca nem marcações.
 *
 * A edição dos responsáveis do setor (SPEC-009, PROP 09.15 e 09.48) usa a mesma
 * folha com `title`, `searchPlaceholder` e `hint` próprios, mostra quem já é
 * responsável desabilitado, com "Já é responsável" no lugar do cargo
 * (`currentIds`), e troca a
 * busca sem resultado por `emptyState(query)`, com "Limpar busca".
 *
 * Sem `emptyState`, a busca sem resultado dos responsáveis da propriedade segue o
 * mesmo padrão do PROP 09.48, com "Nenhuma pessoa encontrada" (DEC-078, q5).
 */
/** Busca sem resultado na folha dos responsáveis da propriedade (DEC-078, q5). */
function defaultEmptyState(query) {
  return {
    title: "Nenhuma pessoa encontrada",
    description: `Não encontramos pessoas para “${query}”. Revise a busca.`,
  };
}

export default function PropertyManagersSheet({
  visible,
  onSearch,
  initialItems,
  excludedIds = [],
  currentIds = [],
  remaining,
  onConfirm,
  onClose,
  title = "Adicionar responsáveis",
  searchPlaceholder = "Buscar por nome",
  hint,
  emptyState = defaultEmptyState,
}) {
  const insets = useContext(InsetsContext);
  const bottomInset = insets?.bottom ?? 0;
  const topInset = insets?.top ?? 0;
  const [overlayLayout, setOverlayLayout] = useState(null);
  const [keyboardTop, setKeyboardTop] = useState(null);
  const [query, setQuery] = useState("");
  const [items, setItems] = useState(initialItems ?? []);
  const [status, setStatus] = useState(initialItems ? "ready" : "loading");
  const [selected, setSelected] = useState([]);
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const requestRef = useRef(0);

  useEffect(() => {
    if (!visible) return undefined;
    // A busca vazia já veio pronta do campo.
    if (query === "" && initialItems) return undefined;

    const request = ++requestRef.current;
    const timer = setTimeout(
      () => {
        setStatus("loading");
        onSearch(query)
          .then((result) => {
            if (request !== requestRef.current) return;
            setItems(result);
            setStatus("ready");
          })
          .catch(() => {
            if (request !== requestRef.current) return;
            setStatus("unavailable");
          });
      },
      query === "" ? 0 : SEARCH_DEBOUNCE_MS,
    );

    return () => clearTimeout(timer);
  }, [visible, query, onSearch, initialItems]);

  // O teclado não empurra o conteúdo de um `Modal` (no Android com edge-to-edge,
  // nem a janela encolhe): a folha sobe sozinha, para a busca e a lista ficarem
  // visíveis enquanto se digita (homologação do #150, 2026-12-10).
  useEffect(() => {
    if (!visible) return undefined;

    function animate(event) {
      if (Platform.OS !== "ios" || !event?.duration) return;
      LayoutAnimation.configureNext(
        LayoutAnimation.create(event.duration, LayoutAnimation.Types.keyboard, "opacity"),
      );
    }

    const show = Keyboard.addListener(KEYBOARD_SHOW_EVENT, (event) => {
      animate(event);
      setKeyboardTop(event.endCoordinates.screenY);
    });
    const hide = Keyboard.addListener(KEYBOARD_HIDE_EVENT, (event) => {
      animate(event);
      setKeyboardTop(null);
    });

    return () => {
      show.remove();
      hide.remove();
    };
  }, [visible]);

  const keyboardLift = keyboardOverlap(overlayLayout, keyboardTop);
  // Com o teclado aberto, a folha usa o espaço que sobra acima dele, e a lista
  // rola entre a busca e "Adicionar".
  const liftedSheet =
    keyboardLift > 0 && overlayLayout
      ? {
          maxHeight: Math.max(0, overlayLayout.height - keyboardLift - topInset - KEYBOARD_TOP_GAP),
          paddingBottom: 16,
        }
      : { paddingBottom: Math.max(bottomInset, 32) };

  const selectedIds = selected.map((person) => person.id);
  const isFull = selected.length >= remaining;
  const visibleItems = items.filter((item) => !excludedIds.includes(item.id));

  /**
   * Ao apagar a busca ou tocar em "Limpar busca", volta aos candidatos que vieram
   * prontos do campo e descarta a resposta de uma busca ainda pendente.
   */
  function changeQuery(text) {
    setQuery(text);
    if (text === "" && initialItems) {
      requestRef.current += 1;
      setItems(initialItems);
      setStatus("ready");
    }
  }

  function toggle(person) {
    setSelected((current) =>
      current.some((item) => item.id === person.id)
        ? current.filter((item) => item.id !== person.id)
        : current.length >= remaining
          ? current
          : [...current, person],
    );
  }

  function renderBody() {
    if (status === "unavailable") {
      return <Text style={styles.message}>{MANAGER_CANDIDATES_UNAVAILABLE}</Text>;
    }
    if (status === "loading" && visibleItems.length === 0) {
      return <Text style={styles.message}>Buscando pessoas…</Text>;
    }
    if (visibleItems.length === 0) {
      const empty = query ? emptyState(query) : null;
      if (empty) {
        return (
          <View style={styles.empty}>
            <View style={styles.emptyIcon}>
              <Icon color={colors.palette.grey[500]} name="search" size={32} />
            </View>
            <Text style={styles.emptyTitle}>{empty.title}</Text>
            <Text style={styles.emptyDescription}>{empty.description}</Text>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Limpar busca"
              onPress={() => changeQuery("")}
              size={BUTTON_SIZES.LARGE}
              style={styles.emptyButton}
              textStyle={styles.emptyButtonText}
            />
          </View>
        );
      }
      return <Text style={styles.message}>Ninguém encontrado com esse nome.</Text>;
    }

    return (
      <View style={styles.list}>
        {visibleItems.map((person, index) => {
          const isCurrent = currentIds.includes(person.id);
          const checked = selectedIds.includes(person.id);
          const disabled = isCurrent || (!checked && isFull);
          const link = formatManagerLink(person);

          return (
            <View key={person.id}>
              {index > 0 ? <View style={styles.divider} /> : null}
              <Pressable
                accessibilityLabel={person.name}
                accessibilityRole="checkbox"
                accessibilityState={{ checked, disabled }}
                disabled={disabled}
                onPress={() => toggle(person)}
                style={({ pressed }) => [
                  styles.option,
                  disabled && styles.disabled,
                  pressed && styles.pressed,
                ]}
              >
                <Avatar colored name={person.name} size={40} />
                <View style={styles.optionTexts}>
                  <Text numberOfLines={2} style={styles.optionName}>
                    {person.name}
                  </Text>
                  {/* PROP 09.15: quem já é responsável mostra isso no lugar do cargo. */}
                  {isCurrent ? (
                    <Text style={styles.optionLink}>Já é responsável</Text>
                  ) : link ? (
                    <Text numberOfLines={1} style={styles.optionLink}>
                      {link}
                    </Text>
                  ) : null}
                </View>
                {isCurrent ? null : (
                  <View style={[styles.box, checked && styles.boxChecked]}>
                    {checked ? <Icon color={colors.text.onBrand} name="check" size={14} /> : null}
                  </View>
                )}
              </Pressable>
            </View>
          );
        })}
      </View>
    );
  }

  return (
    <Modal
      animationType="fade"
      onRequestClose={onClose}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <Pressable
        accessibilityLabel="Fechar"
        onLayout={(event) => setOverlayLayout(event.nativeEvent.layout)}
        onPress={onClose}
        style={[styles.overlay, keyboardLift > 0 && { paddingBottom: keyboardLift }]}
      >
        {/* O toque dentro da folha não pode fechar o modal junto com o de fora. */}
        <Pressable onPress={() => {}} style={[styles.sheet, liftedSheet]}>
          <View style={[styles.handle, styles.fixed]} />
          <View style={[styles.header, styles.fixed]}>
            <Text accessibilityRole="header" style={styles.title}>
              {title}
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

          {/* PROP 09.15 e 09.48: campo de 50, raio 12, borda roxa de 2 em foco
              e o "x" que apaga a busca. */}
          <SearchField
            accessibilityLabel={searchPlaceholder}
            onBlur={() => setIsSearchFocused(false)}
            onChangeText={changeQuery}
            onClear={() => changeQuery("")}
            onFocus={() => setIsSearchFocused(true)}
            placeholder={searchPlaceholder}
            placeholderTextColor={colors.palette.grey[500]}
            style={[styles.search, isSearchFocused && styles.searchFocused]}
            value={query}
            variant="frame"
          />
          {hint ? <Text style={styles.hint}>{hint}</Text> : null}

          <ScrollView
            bounces={false}
            contentContainerStyle={styles.scroll}
            style={styles.scrollArea}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
          >
            {renderBody()}
          </ScrollView>

          <Button
            disabled={selected.length === 0}
            label={selected.length > 0 ? `Adicionar (${selected.length})` : "Adicionar"}
            onPress={() => onConfirm(selected)}
            size={BUTTON_SIZES.LARGE}
            style={[styles.confirm, selected.length === 0 && styles.confirmDisabled]}
            textStyle={selected.length === 0 ? styles.confirmDisabledText : undefined}
          />
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  hint: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  // PROP 09.48: busca sem resultado num cartão, com o ícone num círculo cinza,
  // o título em 18 e "Limpar busca" contornado.
  empty: {
    alignItems: "center",
    gap: 12,
    paddingVertical: 32,
    paddingHorizontal: 24,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
  },
  emptyIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.palette.grey[100],
  },
  emptyTitle: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  emptyDescription: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  emptyButton: { alignSelf: "center", paddingHorizontal: 28, borderRadius: 12, borderWidth: 1.5 },
  emptyButtonText: { fontSize: 16, lineHeight: 20, ...fontVariants.inter.semiBold },
  confirm: { borderRadius: 12 },
  confirmDisabled: {
    opacity: 1,
    backgroundColor: colors.palette.grey[200],
    borderColor: colors.palette.grey[200],
  },
  confirmDisabledText: { color: colors.palette.grey[400] },
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: colors.overlay.modal,
  },
  sheet: {
    // O PROP 13.02 ocupa cerca de 58% da tela, com 4 pessoas; com mais, a lista rola.
    maxHeight: "60%",
    paddingHorizontal: 16,
    paddingTop: 10,
    paddingBottom: 32,
    gap: 12,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.palette.grey[300],
  },
  // PROP 13.02: título em 18, "x" numa área de toque de 44 à direita; o campo
  // de busca não encolhe quando a lista é longa, e a lista rola entre eles.
  header: {
    minHeight: 44,
    paddingLeft: 20,
    marginRight: -12,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  title: {
    flex: 1,
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  close: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  fixed: { flexShrink: 0 },
  // `flex: 0` e não `flexBasis: "auto"`: no aplicativo (Yoga), o "auto" cai no
  // `flex: 1` do campo e a base vira 0, o que espremia a busca a uma linha.
  search: { flex: 0, flexGrow: 0, flexShrink: 0, height: 50, borderRadius: 12 },
  searchFocused: { paddingHorizontal: 13, borderWidth: 2, borderColor: colors.brand.primary },
  scrollArea: { flexGrow: 0, flexShrink: 1 },
  scroll: { paddingBottom: 4 },
  list: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  option: { minHeight: 68, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  optionTexts: { flex: 1, minWidth: 0, gap: 2 },
  optionName: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  optionLink: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  box: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    borderRadius: 6,
    backgroundColor: colors.surface.default,
  },
  boxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  message: {
    ...typography.p,
    ...fontVariants.inter.regular,
    paddingVertical: 12,
    color: colors.palette.grey[600],
  },
  disabled: { opacity: 0.5 },
  pressed: { opacity: 0.72 },
});
