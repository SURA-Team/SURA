import { Fragment, useState } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import SearchField, { SEARCH_FIELD_APPEARANCES } from "@/components/ui/SearchField";
import SegmentedControl, { SEGMENTED_CONTROL_APPEARANCES } from "@/components/ui/SegmentedControl";
import {
  GRANT_KINDS,
  describeGrantButton,
  describeGrantTab,
  roleChoices,
  unitChoices,
} from "@/features/files/folder-access-model";
import useSheetKeyboard from "@/hooks/useSheetKeyboard";
import { colors, fontVariants } from "@/theme";

const TABS = [
  { value: GRANT_KINDS.ROLE, label: "Perfil" },
  { value: GRANT_KINDS.UNIT, label: "Unidade" },
  { value: GRANT_KINDS.PERSON, label: "Pessoa" },
];

/**
 * Folha "Dar acesso" (ARQ 02.22): perfis e unidades vêm de `getFolderGrantOptions`
 * (D1 do plano), sem os que já têm acesso. A aba "Pessoa" leva ao formulário do
 * acesso individual (ARQ 02.29), que é exceção.
 *
 * @param {(grants: object[]) => void} onConfirm recebe as concessões escolhidas,
 *   no formato da lista, para o rascunho da tela.
 */
export default function GrantForm({
  visible,
  targetName,
  options,
  optionsState = "ready",
  onRetryOptions,
  current = [],
  onConfirm,
  onPerson,
  onClose,
}) {
  const insets = useSafeAreaInsets();
  const { isKeyboardOpen, lift, overlayHeight, onOverlayLayout } = useSheetKeyboard();
  const [kind, setKind] = useState(GRANT_KINDS.ROLE);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState({});

  // A cada abertura, a folha volta à aba de perfil, sem busca nem marcação.
  const [wasVisible, setWasVisible] = useState(visible);
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setKind(GRANT_KINDS.ROLE);
      setSearch("");
      setSelected({});
    }
  }

  const choices =
    kind === GRANT_KINDS.ROLE
      ? roleChoices(options, current, search)
      : kind === GRANT_KINDS.UNIT
        ? unitChoices(options, current, search)
        : [];
  const picked = Object.values(selected).filter((choice) => choice.kind === kind);

  // Com o teclado aberto, a folha usa toda a altura acima dele. Num celular baixo, o que sobra fica
  // atrás do teclado: "Cancelar" e, por último, o botão; nunca a busca nem a lista.
  const sheetSize = isKeyboardOpen
    ? { gap: 8, maxHeight: overlayHeight - insets.top, paddingBottom: lift + 8 }
    : { paddingBottom: Math.max(insets.bottom, 32) };

  function changeKind(next) {
    setKind(next);
    setSearch("");
  }

  function toggle(choice) {
    setSelected((current) => {
      const next = { ...current };
      if (next[choice.key]) delete next[choice.key];
      else next[choice.key] = { ...choice, kind };
      return next;
    });
  }

  function confirm() {
    onConfirm(picked.map((choice) => ({ ...choice.grant, draftId: choice.key })));
  }

  return (
    <Modal animationType="slide" onRequestClose={onClose} statusBarTranslucent transparent visible={visible}>
      {/* No Android, o Modal fica fora da raiz de gestos do app: sem esta raiz, o
          toque nas abas (SegmentedControl, gesto do gesture-handler) não chega. */}
      <GestureHandlerRootView onLayout={onOverlayLayout} style={styles.overlay}>
        <Pressable accessibilityLabel="Fechar" onPress={onClose} style={styles.backdrop} />
        <View style={[styles.sheet, sheetSize]}>
          <View style={styles.handle} />
          <Text accessibilityRole="header" style={styles.title}>
            Dar acesso
          </Text>
          <SegmentedControl
            accessibilityLabel="Dar acesso por"
            appearance={SEGMENTED_CONTROL_APPEARANCES.SOFT}
            onChange={changeKind}
            options={TABS}
            value={kind}
          />
          <Text style={styles.hint}>{describeGrantTab(kind, targetName)}</Text>

          {kind === GRANT_KINDS.PERSON ? (
            <Button label="Escolher pessoa" onPress={onPerson} size={BUTTON_SIZES.LARGE} style={styles.confirm} />
          ) : optionsState === "loading" ? (
            <View style={styles.loading}>
              <Loading accessibilityLabel="Carregando as opções" />
            </View>
          ) : optionsState === "error" ? (
            <View style={styles.loading}>
              <Text style={styles.empty}>Não foi possível carregar as opções.</Text>
              <Button label="Tentar novamente" onPress={onRetryOptions} size={BUTTON_SIZES.LARGE} />
            </View>
          ) : (
            <>
              <SearchField
                accessibilityLabel={kind === GRANT_KINDS.ROLE ? "Buscar perfil" : "Buscar setor ou propriedade"}
                appearance={SEARCH_FIELD_APPEARANCES.FRAME}
                onChangeText={setSearch}
                onClear={() => setSearch("")}
                placeholder={kind === GRANT_KINDS.ROLE ? "Buscar perfil" : "Buscar setor ou propriedade"}
                value={search}
              />
              <ScrollView
                keyboardShouldPersistTaps="handled"
                style={[styles.listScroll, isKeyboardOpen && styles.listWithKeyboard]}
              >
                {choices.length ? (
                  <View style={styles.card}>
                    {choices.map((choice, index) => {
                      const checked = Boolean(selected[choice.key]);
                      return (
                        <Fragment key={choice.key}>
                          {index > 0 ? <View style={styles.divider} /> : null}
                          <Pressable
                            accessibilityLabel={`${choice.title}, ${choice.subtitle}`}
                            accessibilityRole="checkbox"
                            accessibilityState={{ checked }}
                            onPress={() => toggle(choice)}
                            style={({ pressed }) => [styles.row, pressed && styles.pressed]}
                          >
                            <View style={styles.iconBox}>
                              <Icon
                                color={colors.brand.primary}
                                name={
                                  kind === GRANT_KINDS.ROLE
                                    ? "shield"
                                    : choice.grant.type === "property"
                                      ? "building"
                                      : "users"
                                }
                                size={20}
                              />
                            </View>
                            <View style={styles.texts}>
                              <Text style={styles.choiceTitle}>{choice.title}</Text>
                              <Text style={styles.choiceSubtitle}>{choice.subtitle}</Text>
                            </View>
                            <View style={[styles.checkbox, checked && styles.checkboxChecked]}>
                              {checked ? <Icon color={colors.text.onBrand} name="check" size={16} /> : null}
                            </View>
                          </Pressable>
                        </Fragment>
                      );
                    })}
                  </View>
                ) : (
                  <Text style={styles.empty}>
                    {search ? `Nada encontrado com "${search}".` : "Todas as opções já têm acesso."}
                  </Text>
                )}
              </ScrollView>
              <Button
                disabled={!picked.length}
                label={describeGrantButton(kind, picked.length)}
                onPress={confirm}
                size={BUTTON_SIZES.LARGE}
                style={styles.confirm}
              />
            </>
          )}
          <Pressable accessibilityRole="button" onPress={onClose} style={styles.cancel}>
            <Text style={styles.cancelText}>Cancelar</Text>
          </Pressable>
        </View>
      </GestureHandlerRootView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: colors.overlay.modal },
  backdrop: { flex: 1 },
  sheet: {
    maxHeight: "88%",
    gap: 12,
    paddingHorizontal: 16,
    paddingTop: 10,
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
  title: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 26,
    color: colors.palette.grey[900],
  },
  hint: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  listScroll: { flexGrow: 0, flexShrink: 1 },
  // Uma opção inteira (70), com a borda e o respiro do cartão.
  listWithKeyboard: { minHeight: 80 },
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  pressed: { opacity: 0.7 },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 4 },
  choiceTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  choiceSubtitle: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.palette.grey[400],
    alignItems: "center",
    justifyContent: "center",
  },
  checkboxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  loading: { alignItems: "center", gap: 12, paddingVertical: 24 },
  empty: { ...fontVariants.inter.regular, fontSize: 14, color: colors.text.subtle, paddingVertical: 12 },
  confirm: { borderRadius: 12 },
  cancel: { alignItems: "center", paddingVertical: 14 },
  cancelText: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 20,
    color: colors.brand.primary,
  },
});
