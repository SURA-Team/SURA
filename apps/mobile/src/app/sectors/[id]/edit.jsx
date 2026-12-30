import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, {
  BUTTON_DISABLED_APPEARANCES,
  BUTTON_SIZES,
  BUTTON_STYLES,
} from "@/components/ui/Button";
import InlineNotice, { NOTICE_APPEARANCES, NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import SummaryCard from "@/components/ui/SummaryCard";
import { discardChangesDialog } from "@/features/properties/property-dialogs";
import { getFormErrorNotice } from "@/features/properties/property-form-model";
import SectorDataFields from "@/features/sectors/components/SectorDataFields";
import {
  sectorChangesDialog,
  sectorConflictDialog,
  sectorDiscardDraftDialog,
  sectorLatestUnavailableDialog,
  sectorForbiddenDialog,
  sectorNameChangeDialog,
} from "@/features/sectors/sector-dialogs";
import {
  describeSectorVersionChanges,
  getSectorStatusPresentation,
  getSectorTypeLabel,
  hasSectorNameChanged,
} from "@/features/sectors/sector-presentation";
import {
  hasSectorChanges,
  readSectorSubmitError,
  toSectorFormValues,
  toSectorInput,
  validateSectorForm,
} from "@/features/sectors/sector-form-model";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  getSector,
  getSectorFormOptions,
  updateSector,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants } from "@/theme";

/**
 * Edição de setor, dados gerais (TASK-ORG-013; SET 06.49 e 04.5 a 04.7).
 *
 * Salva com o `ETag` da leitura em `If-Match`; com HTTP 412, nada foi salvo e
 * a tela recarrega antes de nova tentativa, sem repetir o envio (ADR-017). A
 * seção "Cargos" do SET 04.4 é do menu Vínculos (TASK-DOC-043), e o seletor de
 * seção não aparece com uma seção só.
 *
 * Só a troca de nome abre "Antes de confirmar" (SET 04; clarificação de
 * 2026-11-27). No conflito, "Ver alterações" mostra o que a outra pessoa mudou
 * e deixa revisar as próprias mudanças sobre a versão atual (SPEC-006, D16).
 */

// Aviso nos campos que o colaborador e a outra pessoa mudaram, ao revisar sobre a versão
// atual: texto aprovado na DEC-116 q5 (Bee, 2026-12-15), que complementa a tela "Ver
// alterações" da DEC-029 q6 (item 8 das "Pendências" do plano).
const CONFLICT_FIELD_MESSAGE = "A outra pessoa também alterou este campo. Confira antes de salvar.";
export default function EditSectorScreen() {
  const { id } = useLocalSearchParams();
  const sectorId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [values, setValues] = useState(null);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  // O estado só chega ao botão na próxima renderização; um toque duplo antes
  // disso enviaria a edição duas vezes.
  const isSubmittingRef = useRef(false);
  const [showSaved, setShowSaved] = useState(false);
  const scrollRef = useRef(null);
  const [dialog, setDialog] = useState(null);

  useEffect(() => {
    let isMounted = true;

    Promise.all([getUserPermissions({ roles }), getSectorFormOptions(), getSector(sectorId)])
      .then(([nextPermissions, nextOptions, nextRecord]) => {
        if (!isMounted) return;
        setPermissions(nextPermissions);
        setOptions(nextOptions);
        setRecord(nextRecord);
        setValues(toSectorFormValues(nextRecord.sector));
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") {
          setLoadState("forbidden");
          return;
        }
        setLoadState(error?.code === "SECTOR_NOT_FOUND" ? "not-found" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, roles, sectorId]);

  // Com os botões na barra fixa, dá para salvar com o topo fora da vista: o
  // resultado aparece lá, e a tela volta até ele.
  useEffect(() => {
    if (showSaved || submitError) scrollRef.current?.scrollTo({ y: 0, animated: true });
  }, [showSaved, submitError]);

  const sector = record?.sector;
  const canUpdate = Boolean(permissions?.includes(PERMISSIONS.SECTORS_UPDATE));
  const savedValues = useMemo(() => (sector ? toSectorFormValues(sector) : null), [sector]);
  const isDirty = Boolean(values && savedValues && hasSectorChanges(values, savedValues));

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  const leaveForm = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/sectors/${sectorId}`);
  }, [sectorId]);

  const handleCancel = useCallback(() => {
    if (isDirty) setDialog(discardChangesDialog(leaveForm));
    else leaveForm();
  }, [isDirty, leaveForm]);

  useHardwareBack(
    useCallback(() => {
      handleCancel();
      return true;
    }, [handleCancel]),
  );

  function updateValue(field, value) {
    setShowSaved(false);
    setSubmitError("");
    setErrors((current) => {
      if (!current[field]) return current;

      const next = { ...current };
      delete next[field];
      return next;
    });
    setValues((current) => ({ ...current, [field]: value }));
  }

  // Recarrega a versão atual: o formulário recomeça a partir dela. Devolve o
  // setor recarregado, ou `null` quando a leitura falha; nesse caso o
  // formulário continua como estava (HIST 12.23; SPEC-012, história 4).
  async function reloadSector() {
    try {
      const latest = await getSector(sectorId);
      setRecord(latest);
      setValues(toSectorFormValues(latest.sector));
      return latest.sector;
    } catch {
      return null;
    }
  }

  // "Ver alterações" do conflito (SPEC-006, D16; SPEC-012, história 4): os campos
  // que a outra pessoa mudou, sem quem nem quando e sem consultar o histórico.
  // Sem conseguir ler a versão atual, mostra o erro do HIST 12.23, e "Tentar
  // novamente" lê de novo. Descartar pede a confirmação do HIST 12.24.
  async function showConflictChanges(opened, draft, latest) {
    const current = latest ?? (await reloadSector());
    if (!current) {
      setDialog(sectorLatestUnavailableDialog(() => showConflictChanges(opened, draft)));
      return;
    }

    const openChanges = () =>
      setDialog(
        sectorChangesDialog(describeSectorVersionChanges(opened, current), {
          onReview: () => reviewOverCurrent(opened, current, draft),
          onDiscard: () =>
            setDialog(
              sectorDiscardDraftDialog({
                onConfirm: () => setErrors({}),
                onBack: openChanges,
              }),
            ),
        }),
      );
    openChanges();
  }

  function handleSubmit() {
    if (isSubmittingRef.current) return;

    const nextErrors = validateSectorForm(values);
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    Keyboard.dismiss();
    if (hasSectorNameChanged(sector.name, values.name)) {
      setDialog(
        sectorNameChangeDialog(async () => {
          setDialog(null);
          await save();
        }),
      );
      return;
    }

    save();
  }

  // "Revisar sobre a versão atual": a versão atual, com as mudanças do
  // colaborador por cima e os campos que os dois mudaram em destaque (D16).
  function reviewOverCurrent(opened, latest, draft) {
    const openedValues = toSectorFormValues(opened);
    const latestValues = toSectorFormValues(latest);
    const revised = { ...latestValues };
    const conflicts = {};

    Object.keys(latestValues).forEach((field) => {
      if (draft[field] === openedValues[field]) return;
      revised[field] = draft[field];
      if (latestValues[field] !== openedValues[field]) conflicts[field] = CONFLICT_FIELD_MESSAGE;
    });

    setValues(revised);
    setErrors(conflicts);
  }

  async function save() {
    setErrors({});
    setSubmitError("");
    setShowSaved(false);
    isSubmittingRef.current = true;
    setIsSubmitting(true);

    try {
      const result = await updateSector(sectorId, toSectorInput(values), {
        etag: record.etag,
        roles,
      });

      setRecord(result);
      setValues(toSectorFormValues(result.sector));
      setShowSaved(true);
    } catch (error) {
      // SET 04.6. 428 chega quando a leitura não trouxe `ETag` (ADR-017);
      // recarregar também resolve.
      if (error?.code === "PRECONDITION_FAILED" || error?.code === "PRECONDITION_REQUIRED") {
        // Guarda as três versões: a aberta, a atual e a do formulário (D16). O
        // formulário já recomeça da atual, com o `ETag` novo; sem conseguir lê-la,
        // continua como estava, e "Ver alterações" tenta de novo.
        const opened = record.sector;
        const draft = values;
        const latest = await reloadSector();
        setDialog(
          sectorConflictDialog({
            onShowChanges: () => showConflictChanges(opened, draft, latest),
          }),
        );
        return;
      }

      if (error?.code === "FORBIDDEN") {
        setDialog(sectorForbiddenDialog("editar"));
        return;
      }

      const { field, fieldMessage, message } = readSectorSubmitError(error);
      if (field) setErrors({ [field]: fieldMessage });
      else setSubmitError(message);
    } finally {
      isSubmittingRef.current = false;
      setIsSubmitting(false);
    }
  }

  function renderBlocked() {
    if (loadState === "loading") return <SkeletonList count={2} label="Carregando" />;

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.dismissTo("/sectors") }}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="list"
          title="Setor não encontrado"
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o setor"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <StateCard
        action={{ label: "Voltar ao setor", onPress: leaveForm }}
        description="Seu perfil não permite editar setores. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = loadState === "ready" && canUpdate;
  const statusLabel = sector ? getSectorStatusPresentation(sector.status).label : undefined;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        ref={scrollRef}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para o setor"
          onBack={handleCancel}
          subtitle={canShowForm ? `Atualize os dados gerais do setor ${sector.name}.` : undefined}
          title="Editar setor"
          variant="frame"
        />

        {canShowForm ? (
          <>
            {showSaved ? (
              <InlineNotice
                message="O histórico do setor foi atualizado."
                title="Alterações salvas"
                tone={NOTICE_TONES.SUCCESS}
              />
            ) : null}

            {submitError ? (
              <InlineNotice appearance={NOTICE_APPEARANCES.FRAME} message={submitError} />
            ) : null}

            {/* SET 06.49: os dados salvos, e não os que estão sendo digitados. */}
            <SummaryCard
              caption={`${getSectorTypeLabel(sector.type)} • ${statusLabel}`}
              icon="building"
              title={sector.name}
            />

            <SectorDataFields
              errors={errors}
              isEditing
              notice={getFormErrorNotice(errors)}
              onChange={updateValue}
              statusLabel={statusLabel}
              typeOptions={options.types}
              values={values}
            />

            <Text style={styles.footnote}>As mudanças ficam no histórico do setor.</Text>
          </>
        ) : (
          renderBlocked()
        )}
      </KeyboardAwareScrollView>

      {canShowForm ? (
        // Fora da rolagem, a barra fica fixa no rodapé (SET 06.49).
        <View style={styles.actionBar} testID="sector-edit-action-bar">
          <View style={styles.actions}>
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              disabled={isSubmitting}
              label="Cancelar"
              onPress={handleCancel}
              size={BUTTON_SIZES.LARGE}
              style={styles.cancelButton}
            />
            <Button
              disabled={!isDirty}
              disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
              label="Salvar alterações"
              loading={isSubmitting}
              loadingLabel="Enviando…"
              onPress={handleSubmit}
              shrinkLabel
              size={BUTTON_SIZES.LARGE}
              style={styles.submitButton}
            />
          </View>
        </View>
      ) : null}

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
    paddingTop: 11,
    gap: 16,
  },
  footnote: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  // O texto começa a 28 da borda da tela, e a borda do botão conta 1.
  cancelButton: { alignSelf: "auto", paddingHorizontal: 11 },
  submitButton: { flex: 1, alignSelf: "auto" },
});
