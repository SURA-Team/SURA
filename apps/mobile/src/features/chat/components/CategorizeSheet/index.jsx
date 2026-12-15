import { useContext, useState } from "react";
import { Modal, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import Loading from "@/components/ui/Loading";
import CategoryNameSheet, { categoryLimitMessageOf } from "@/features/chat/components/CategoryNameSheet";
import {
  CATEGORY_REFUSAL,
  categoryIdsOf,
  hasCategorySelectionChanged,
  toggleCategoryId,
} from "@/features/chat/message-categories-model";
import { LOAD_STATUS } from "@/features/chat/useConversationMessages";
import useMessageCategories from "@/features/chat/useMessageCategories";
import useServiceContext from "@/features/users/useServiceContext";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });

/**
 * "Categorizar" (SPEC-034, T064; CHAT 34.15, cenário 3.2): folha com as
 * categorias da pessoa, cada uma com a caixa de marcar, "Nova categoria" e
 * "Salvar".
 *
 * - Abre com as categorias em que a mensagem já está (`viewerMarks`) marcadas.
 *   A lista é buscada a cada abertura (`useMessageCategories`), porque não há
 *   evento das categorias entre os aparelhos (N4).
 * - "Salvar" troca o conjunto inteiro (`setMessageCategories`, N1). Sem
 *   mudança, só fecha. Gravado: `onSaved(message)`, com o `viewerMarks` novo.
 * - "Nova categoria" abre a folha do CHAT 34.13 por cima desta; a categoria
 *   criada entra na lista já marcada (Suricato ef322258, 034-17). Com o limite
 *   de categorias (`maxCategories`), "Nova categoria" fica indisponível, com o
 *   aviso do CHAT 34.20 abaixo dela (T066).
 * - Recusas (quem saiu, mensagem excluída, categoria que sumiu, sem conexão) e
 *   falhas vão a `onFailure(outcome, "save")`; as da criação, a
 *   `onFailure(outcome, "create")`. Sem conexão, "Nova categoria" e "Salvar" ficam
 *   indisponíveis (CHAT 34.18).
 *
 * O carregamento e a falha da lista não têm frame (pedido à UX/UI).
 *
 * @param {object} props
 * @param {object} props.message a `Message` a categorizar.
 * @param {(message: object) => void} props.onSaved
 * @param {(outcome: object, step: "save" | "create") => void} props.onFailure
 * @param {() => void} props.onClose
 */
export default function CategorizeSheet({ message, onSaved, onFailure, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const context = useServiceContext();
  const categories = useMessageCategories(context);
  const [initialIds] = useState(() => categoryIdsOf(message));
  const [selectedIds, setSelectedIds] = useState(initialIds);
  const [naming, setNaming] = useState(false);
  const [saving, setSaving] = useState(false);

  const ready = categories.status === LOAD_STATUS.READY;
  const canEdit = categories.canEdit && !saving;
  const atLimit = categories.maxCategories != null && categories.items.length >= categories.maxCategories;
  const canCreate = canEdit && !atLimit;

  function markCreated(category) {
    setNaming(false);
    if (category?.id) setSelectedIds((ids) => (ids.includes(category.id) ? ids : [...ids, category.id]));
  }

  async function save() {
    if (!canEdit) return;
    if (!hasCategorySelectionChanged(initialIds, selectedIds)) {
      onClose?.();
      return;
    }

    setSaving(true);
    let outcome;
    try {
      outcome = await categories.setMessageCategories(message, selectedIds);
    } catch (error) {
      setSaving(false);
      onFailure?.(error, "save");
      return;
    }
    setSaving(false);

    if (outcome?.ok) onSaved?.(outcome.message);
    else if (outcome?.refusal !== CATEGORY_REFUSAL.BUSY) onFailure?.(outcome, "save");
  }

  const close = saving ? () => {} : onClose;

  function renderList() {
    if (categories.isLoading) {
      return (
        <View style={styles.loading}>
          <Loading accessibilityLabel="Carregando categorias…" size={32} />
        </View>
      );
    }

    if (!ready) {
      return <InlineAlert title="Não foi possível carregar as categorias" tone={ALERT_TONES.DANGER} />;
    }

    return categories.items.map((category) => {
      const checked = selectedIds.includes(category.id);

      return (
        <Pressable
          accessibilityLabel={category.name}
          accessibilityRole="checkbox"
          accessibilityState={{ checked, disabled: saving }}
          disabled={saving}
          key={category.id}
          onPress={() => setSelectedIds((ids) => toggleCategoryId(ids, category.id))}
          style={({ pressed }) => [styles.row, pressed && styles.pressed]}
        >
          <Icon color={colors.palette.primary[600]} name="tag" size={20} />
          <Text style={styles.name}>{category.name}</Text>
          <View style={[styles.box, checked && styles.boxChecked]}>
            {checked ? <Icon color={colors.surface.default} name="check-regular" size={16} /> : null}
          </View>
        </Pressable>
      );
    });
  }

  return (
    <Modal animationType="fade" onRequestClose={close} statusBarTranslucent transparent visible>
      <Pressable accessibilityLabel="Fechar" onPress={close} style={styles.overlay}>
        <Pressable onPress={() => {}} style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}>
          <View style={styles.handle} />
          <Text accessibilityRole="header" style={styles.title}>
            Categorizar
          </Text>
          <Pressable
            accessibilityLabel="Fechar categorizar"
            accessibilityRole="button"
            disabled={saving}
            onPress={onClose}
            style={({ pressed }) => [styles.closeButton, pressed && styles.pressed]}
          >
            <Icon color={colors.palette.grey[900]} name="x" size={20} />
          </Pressable>
          <ScrollView bounces={false} style={styles.list}>
            {renderList()}
            {ready ? (
              <Pressable
                accessibilityLabel="Nova categoria"
                accessibilityRole="button"
                accessibilityState={{ disabled: !canCreate }}
                disabled={!canCreate}
                onPress={() => setNaming(true)}
                style={({ pressed }) => [styles.row, !canCreate && styles.disabled, pressed && styles.pressed]}
              >
                <Icon color={colors.palette.primary[600]} name="plus" size={20} />
                <Text style={styles.newCategory}>Nova categoria</Text>
              </Pressable>
            ) : null}
            {ready && atLimit ? (
              <Text style={styles.limit}>{categoryLimitMessageOf(categories.maxCategories)}</Text>
            ) : null}
          </ScrollView>
          <Button
            buttonStyle={BUTTON_STYLES.PRIMARY}
            disabled={!ready || !categories.canEdit}
            label="Salvar"
            loading={saving}
            loadingLabel="Salvando…"
            onPress={save}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
        </Pressable>
      </Pressable>
      <CategoryNameSheet
        maxCategories={categories.maxCategories}
        onClose={() => setNaming(false)}
        onCreated={markCreated}
        onFailure={(outcome) => {
          setNaming(false);
          onFailure?.(outcome, "create");
        }}
        onSubmit={categories.createCategory}
        visible={naming}
      />
    </Modal>
  );
}

// Valores do CHAT 34.15.
const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    maxHeight: "85%",
    alignSelf: "center",
    alignItems: "stretch",
    gap: 6,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  title: {
    fontSize: 18,
    lineHeight: 26,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  closeButton: {
    position: "absolute",
    top: 11,
    right: 4,
    width: 44,
    height: 44,
    alignItems: "center",
    justifyContent: "center",
  },
  list: { flexGrow: 0 },
  loading: { alignItems: "center", paddingVertical: 16 },
  row: {
    minHeight: 44,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 4,
    paddingVertical: 12,
  },
  name: {
    flex: 1,
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  box: {
    width: 22,
    height: 22,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
    borderRadius: 6,
    borderColor: colors.palette.grey[400],
    backgroundColor: colors.surface.default,
  },
  boxChecked: {
    borderWidth: 0,
    backgroundColor: colors.palette.primary[600],
  },
  newCategory: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.semiBold,
    color: colors.palette.primary[600],
  },
  // Nota do limite, como a da barra fixa do CHAT 34.20.
  limit: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
    textAlign: "center",
  },
  button: { borderRadius: 12 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  disabled: { opacity: 0.45 },
  pressed: { opacity: 0.72 },
});
