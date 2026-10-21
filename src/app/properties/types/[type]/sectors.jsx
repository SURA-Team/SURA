import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  discardChangesDialog,
  sectorRemovalBlockedDialog,
  typeSectorsChangesDialog,
  typeSectorsConflictDialog,
  typeSectorsReachDialog,
} from "@/features/properties/property-dialogs";
import { getPropertyTypeLabel } from "@/features/properties/property-presentation";
import {
  EMPTY_SELECTION_MESSAGE,
  buildSectorChoices,
  describeBlockedRemoval,
  describeTypeSectorChanges,
  formatAvailableCount,
  formatSelectionCounter,
  isSameSelection,
  typeSectorsErrorMessage,
} from "@/features/properties/property-type-sectors-model";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  getPropertyTypeSectors,
  listSectors,
  replacePropertyTypeSectors,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

const PROPERTY_TYPES = ["hotel", "headquarters"];
// Máximo de `pageSize` do contrato.
const SECTORS_PAGE_SIZE = 100;

/** Todos os setores ativos, página a página (sem `status`, os inativos não vêm). */
async function listAllActiveSectors() {
  const sectors = [];
  let page = 1;
  let totalPages = 1;

  do {
    const response = await listSectors({ page, pageSize: SECTORS_PAGE_SIZE });
    sectors.push(...response.items);
    totalPages = response.pagination?.totalPages ?? 1;
    page += 1;
  } while (page <= totalPages);

  return sectors;
}

function SectorCheckbox({ sector, checked, onToggle }) {
  return (
    <Pressable
      accessibilityLabel={sector.name}
      accessibilityRole="checkbox"
      accessibilityState={{ checked }}
      onPress={() => onToggle(sector.id)}
      style={({ pressed }) => [styles.option, pressed && styles.pressed]}
    >
      <View style={[styles.box, checked && styles.boxChecked]}>
        {checked ? <Icon color={colors.text.onBrand} name="check" size={14} /> : null}
      </View>
      <Text style={styles.optionText}>{sector.name}</Text>
    </Pressable>
  );
}

/**
 * Setores do tipo de propriedade (seção 5.6 da especificação de UX/UI; PROP
 * 06.1 a 06.4; ADR-017; TASK-ORG-006 e TASK-ORG-012).
 *
 * PROVISÓRIO: a especificação ainda não define onde a tela fica na navegação e
 * a leva ao menu Vínculos (TASK-DOC-043). Por decisão de Eduardo Kipper, ela é
 * aberta pelo detalhe da propriedade até lá.
 *
 * Envia sempre a lista completa, com o `ETag` da leitura em `If-Match`. Com
 * HTTP 412, nada foi salvo: a tela recarrega a lista do tipo e mostra o que
 * mudou antes de nova tentativa, sem repetir o envio.
 */
export default function PropertyTypeSectorsScreen() {
  const params = useLocalSearchParams();
  const type = Array.isArray(params.type) ? params.type[0] : params.type;
  const from = Array.isArray(params.from) ? params.from[0] : params.from;
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const roles = user?.roles;
  const typeLabel = getPropertyTypeLabel(type);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [choices, setChoices] = useState([]);
  const [saved, setSaved] = useState({ sectors: [], etag: null });
  const [selectedIds, setSelectedIds] = useState([]);
  const [isSaving, setIsSaving] = useState(false);
  const [showEmptyError, setShowEmptyError] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [showSaved, setShowSaved] = useState(false);
  const [dialog, setDialog] = useState(null);

  const savedIds = saved.sectors.map((sector) => sector.id);
  const isDirty = !isSameSelection(selectedIds, savedIds);

  const isKnownType = PROPERTY_TYPES.includes(type);
  const screenState = isKnownType ? loadState : "not-found";

  useEffect(() => {
    if (!isKnownType) return undefined;

    let isMounted = true;

    Promise.all([
      getUserPermissions({ roles }),
      listAllActiveSectors(),
      getPropertyTypeSectors(type),
    ])
      .then(([permissions, available, current]) => {
        if (!isMounted) return;
        if (!permissions.includes(PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE)) {
          setLoadState("forbidden");
          return;
        }
        setChoices(buildSectorChoices({ available, current: current.sectors }));
        setSaved({ sectors: current.sectors, etag: current.etag });
        setSelectedIds(current.sectors.map((sector) => sector.id));
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [isKnownType, reloadKey, roles, type]);

  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(from ? `/properties/${from}` : "/properties");
  }, [from]);

  const handleCancel = useCallback(() => {
    if (isDirty) setDialog(discardChangesDialog(leave));
    else leave();
  }, [isDirty, leave]);

  useHardwareBack(
    useCallback(() => {
      handleCancel();
      return true;
    }, [handleCancel]),
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  function toggle(sectorId) {
    setShowSaved(false);
    setSaveError(null);
    setShowEmptyError(false);
    setSelectedIds((current) =>
      current.includes(sectorId)
        ? current.filter((id) => id !== sectorId)
        : [...current, sectorId],
    );
  }

  function clearSelection() {
    setShowSaved(false);
    setSaveError(null);
    setSelectedIds([]);
  }

  /** Recarrega a lista do tipo e recomeça a seleção por ela. */
  async function reloadTypeSectors() {
    try {
      const latest = await getPropertyTypeSectors(type);
      setSaved({ sectors: latest.sectors, etag: latest.etag });
      setSelectedIds(latest.sectors.map((sector) => sector.id));
      setChoices((current) => buildSectorChoices({ available: current, current: latest.sectors }));
      return latest.sectors;
    } catch {
      retryLoad();
      return null;
    }
  }

  async function applyToAll() {
    setIsSaving(true);
    setSaveError(null);

    // A ordem das opções, sem repetidos: a lista enviada é a completa (ADR-017).
    const sectorIds = choices
      .map((sector) => sector.id)
      .filter((id) => selectedIds.includes(id));

    try {
      const result = await replacePropertyTypeSectors(
        type,
        { sectorIds },
        { etag: saved.etag, roles },
      );

      setSaved({ sectors: result.sectors, etag: result.etag });
      setSelectedIds(result.sectors.map((sector) => sector.id));
      setDialog(null);
      setShowSaved(true);
    } catch (error) {
      switch (error?.code) {
        case "SECTOR_HAS_LINKED_USERS":
          setDialog(sectorRemovalBlockedDialog(describeBlockedRemoval(error.details, typeLabel)));
          return;
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED": {
          const before = saved.sectors;
          const latest = await reloadTypeSectors();
          setDialog(
            typeSectorsConflictDialog({
              onShowChanges: () =>
                setDialog(
                  typeSectorsChangesDialog(describeTypeSectorChanges(before, latest ?? before)),
                ),
            }),
          );
          return;
        }
        case "SESSION_ENDED":
          setDialog(null);
          return;
        default:
          // Nada foi alterado; a seleção continua na tela (PROP 06.4).
          setDialog(null);
          setSaveError(typeSectorsErrorMessage(error));
      }
    } finally {
      setIsSaving(false);
    }
  }

  function handleSave() {
    setShowSaved(false);
    setSaveError(null);

    if (selectedIds.length === 0) {
      // PROP 06.3: a alteração não é enviada.
      setShowEmptyError(true);
      return;
    }

    setDialog(typeSectorsReachDialog(typeLabel, applyToAll));
  }

  function renderBlocked() {
    if (screenState === "loading") return <SkeletonList count={3} label="Carregando" />;

    if (screenState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: leave }}
          description="Não encontramos este tipo de propriedade. Volte e tente de novo."
          icon="building"
          title="Tipo de propriedade não encontrado"
        />
      );
    }

    if (screenState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: leave }}
          description="Seu perfil não permite alterar os setores do tipo de propriedade. Fale com o administrador do SURA."
          icon="lock"
          title="Sem permissão para esta ação"
        />
      );
    }

    return (
      <StateCard
        action={{ label: "Tentar novamente", onPress: retryLoad }}
        description="Verifique sua conexão e tente novamente."
        icon="alert-circle"
        title="Não foi possível carregar os setores do tipo"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={handleCancel}
          subtitle="Escolha quais setores fazem parte deste tipo."
          title="Setores do tipo de propriedade"
        />

        {screenState !== "ready" ? (
          renderBlocked()
        ) : (
          <>
            {showSaved ? (
              <InlineNotice message="Setores atualizados." tone={NOTICE_TONES.SUCCESS} />
            ) : null}
            {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}

            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text style={styles.summaryTitle}>{typeLabel}</Text>
              <Text style={styles.caption}>{formatAvailableCount(choices.length)}</Text>
            </Card>

            <Card
              description="Marque os setores que estarão disponíveis para as propriedades deste tipo."
              headerRight={
                <Pressable
                  accessibilityRole="button"
                  disabled={selectedIds.length === 0}
                  hitSlop={8}
                  onPress={clearSelection}
                >
                  <Text style={[styles.link, selectedIds.length === 0 && styles.linkDisabled]}>
                    Limpar seleção
                  </Text>
                </Pressable>
              }
              title="Setores"
            >
              <Text accessibilityLiveRegion="polite" style={styles.counter}>
                {formatSelectionCounter(selectedIds.length, choices.length)}
              </Text>
              {showEmptyError ? <FieldError message={EMPTY_SELECTION_MESSAGE} /> : null}
              <View style={styles.options}>
                {choices.map((sector) => (
                  <SectorCheckbox
                    checked={selectedIds.includes(sector.id)}
                    key={sector.id}
                    onToggle={toggle}
                    sector={sector}
                  />
                ))}
              </View>
            </Card>

            <View style={styles.actions}>
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Cancelar"
                onPress={handleCancel}
                size={BUTTON_SIZES.LARGE}
                style={styles.actionButton}
              />
              <Button
                disabled={!isDirty || isSaving}
                label="Salvar alterações"
                loading={isSaving}
                onPress={handleSave}
                size={BUTTON_SIZES.LARGE}
                style={styles.actionButton}
              />
            </View>
            <Text style={styles.caption}>
              As alterações serão registradas no histórico do tipo de propriedade.
            </Text>
          </>
        )}
      </ScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  summary: { gap: 6 },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  counter: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
  link: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
  linkDisabled: { color: colors.text.subtle },
  options: { gap: 4 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.brand.primary },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.primary,
  },
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8 },
});
