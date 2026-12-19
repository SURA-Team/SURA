import { Fragment, useState } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Loading from "@/components/ui/Loading";
import SearchField from "@/components/ui/SearchField";
import SegmentedControl from "@/components/ui/SegmentedControl";
import { SEGMENTED_CONTROL_TONES } from "@/components/ui/SegmentedControl/tones";
import {
  GRANT_KINDS,
  describeGrantButton,
  describeGrantTab,
  roleChoices,
  unitChoices,
} from "@/features/files/folder-access-model";
import { colors, fontVariants, typography } from "@/theme";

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
      <GestureHandlerRootView style={styles.overlay}>
        <Pressable accessibilityLabel="Fechar" onPress={onClose} style={styles.backdrop} />
        <View style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 16) }]}>
          <View style={styles.handle} />
          <Text accessibilityRole="header" style={styles.title}>
            Dar acesso
          </Text>
          <SegmentedControl
            accessibilityLabel="Dar acesso por"
            onChange={changeKind}
            options={TABS}
            tone={SEGMENTED_CONTROL_TONES.LIGHT}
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
                onChangeText={setSearch}
                onClear={() => setSearch("")}
                placeholder={kind === GRANT_KINDS.ROLE ? "Buscar perfil" : "Buscar setor ou propriedade"}
                value={search}
                style={styles.search}
              />
              <ScrollView style={styles.listScroll}>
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
                                    ? "security"
                                    : choice.grant.type === "property"
                                      ? "building"
                                      : "users"
                                }
                                size={18}
                              />
                            </View>
                            <View style={styles.texts}>
                              <Text style={styles.choiceTitle}>{choice.title}</Text>
                              <Text style={styles.choiceSubtitle}>{choice.subtitle}</Text>
                            </View>
                            <View style={[styles.checkbox, checked && styles.checkboxChecked]}>
                              {checked ? <Icon color={colors.text.onBrand} name="check" size={14} /> : null}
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
    gap: 14,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  hint: { ...fontVariants.inter.regular, fontSize: 14, color: colors.text.subtle },
  // O campo tem `flex: 1` para dividir a linha com "Filtros"; na folha, de altura
  // limitada, ele ficaria achatado.
  search: { flex: 0, flexShrink: 0 },
  listScroll: { flexGrow: 0, flexShrink: 1 },
  card: {
    paddingHorizontal: 14,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  pressed: { opacity: 0.7 },
  iconBox: {
    width: 38,
    height: 38,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 2 },
  choiceTitle: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.text.primary },
  choiceSubtitle: { ...fontVariants.inter.regular, fontSize: 13, color: colors.text.subtle },
  checkbox: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 1.5,
    borderColor: colors.palette.grey[400],
    alignItems: "center",
    justifyContent: "center",
  },
  checkboxChecked: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  loading: { alignItems: "center", gap: 12, paddingVertical: 24 },
  empty: { ...fontVariants.inter.regular, fontSize: 14, color: colors.text.subtle, paddingVertical: 12 },
  confirm: { borderRadius: 12 },
  cancel: { alignItems: "center", paddingVertical: 12 },
  cancelText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
});
