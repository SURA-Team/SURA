import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Keyboard, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import SectionSelect from "@/components/ui/SectionSelect";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_APPEARANCES, STATE_CARD_TONES } from "@/components/ui/StateCard";
import JobTitleDataFields from "@/features/job-titles/components/JobTitleDataFields";
import {
  jobTitleDiscardChangesDialog,
  jobTitleForbiddenDialog,
} from "@/features/job-titles/job-title-dialogs";
import {
  formatJobTitleFormNotice,
  hasJobTitleChanges,
  readJobTitleSubmitError,
  toJobTitleFormValues,
  toJobTitleInput,
  validateJobTitleForm,
} from "@/features/job-titles/job-title-form-model";
import { getJobTitleStatusPresentation } from "@/features/job-titles/job-title-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { getJobTitle, updateJobTitle } from "@/services/job-titles/job-titles-service";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * Edição de cargo (TASK-ORG-013 e TASK-ORG-044; CARG 04, 04.1, 04.3 e 07.2). Sem
 * controle otimista nem estado de conflito: o CARG 04.2 não é usado
 * (TASK-DOC-042). A troca de nome com ocupantes ativos é permitida e não gera
 * aviso (RN-ORG-103).
 *
 * O resumo do CARG 04 mostra só o nome e a situação: o setor e o código
 * (`CAR-0012`) do frame ficam de fora, pendentes na TASK-ORG-044 (RN-ORG-88 e
 * RN-ORG-201).
 *
 * PENDENTE na especificação (seção 7.4): o "Status" selecionável e o "Setor
 * vinculado" do CARG 04. A situação muda por "Inativar cargo", no detalhe, e o
 * cargo do catálogo não tem setor (RN-ORG-201; TASK-DOC-043).
 */
/**
 * Seções do "Seção da edição" (CARG 04). O frame só traz "Dados gerais": os
 * perfis e o cargo superior ficam em Vínculos → Cargos (TASK-ORG-018).
 */
const EDIT_SECTION_OPTIONS = Object.freeze([
  Object.freeze({ label: "Dados gerais", value: "data" }),
]);

export default function EditJobTitleScreen() {
  const { id } = useLocalSearchParams();
  const jobTitleId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [jobTitle, setJobTitle] = useState(null);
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
  const [dialog, setDialog] = useState(null);
  const [section, setSection] = useState(EDIT_SECTION_OPTIONS[0].value);

  useEffect(() => {
    let isMounted = true;

    Promise.all([getUserPermissions({ roles }), getJobTitle(jobTitleId, { roles })])
      .then(([nextPermissions, nextJobTitle]) => {
        if (!isMounted) return;
        setPermissions(nextPermissions);
        setJobTitle(nextJobTitle);
        setValues(toJobTitleFormValues(nextJobTitle));
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") {
          setLoadState("forbidden");
          return;
        }
        setLoadState(error?.code === "JOB_TITLE_NOT_FOUND" ? "not-found" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [jobTitleId, reloadKey, roles]);

  const canUpdate = Boolean(permissions?.includes(PERMISSIONS.JOB_TITLES_UPDATE));
  const savedValues = useMemo(
    () => (jobTitle ? toJobTitleFormValues(jobTitle) : null),
    [jobTitle],
  );
  const isDirty = Boolean(values && savedValues && hasJobTitleChanges(values, savedValues));

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  const leaveForm = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/job-titles/${jobTitleId}`);
  }, [jobTitleId]);

  const handleCancel = useCallback(() => {
    if (isDirty) setDialog(jobTitleDiscardChangesDialog(leaveForm));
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

  async function handleSubmit() {
    if (isSubmittingRef.current) return;

    const nextErrors = validateJobTitleForm(values);
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    Keyboard.dismiss();
    setErrors({});
    setSubmitError("");
    setShowSaved(false);
    isSubmittingRef.current = true;
    setIsSubmitting(true);

    try {
      const result = await updateJobTitle(jobTitleId, toJobTitleInput(values), { roles });

      setJobTitle(result);
      setValues(toJobTitleFormValues(result));
      setShowSaved(true);
    } catch (error) {
      if (error?.code === "FORBIDDEN") {
        setDialog(jobTitleForbiddenDialog("editar"));
        return;
      }

      const { field, fieldMessage, message } = readJobTitleSubmitError(error);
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
          action={{ label: "Voltar à lista", onPress: () => router.dismissTo("/job-titles") }}
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="search"
          title="Cargo não encontrado"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o cargo"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <StateCard
        action={{ label: "Voltar ao cargo", onPress: leaveForm }}
        appearance={STATE_CARD_APPEARANCES.FRAME}
        description="Seu perfil não permite editar cargos. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
        tone={STATE_CARD_TONES.NEUTRAL}
      />
    );
  }

  const canShowForm = loadState === "ready" && canUpdate;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          appearance={PAGE_HEADING_APPEARANCES.FRAME}
          backAccessibilityLabel="Voltar para o cargo"
          backIconColor={colors.brand.deep}
          onBack={handleCancel}
          subtitle={
            canShowForm ? "Atualize as informações e mantenha o cadastro completo." : undefined
          }
          title="Editar cargo"
        />

        {canShowForm ? (
          <>
            {showSaved ? (
              <InlineNotice
                message="O histórico do cargo foi atualizado."
                title="Alterações salvas"
                tone={NOTICE_TONES.SUCCESS}
              />
            ) : null}

            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text numberOfLines={2} style={styles.summaryTitle}>
                {jobTitle.name}
              </Text>
              <Text style={styles.summaryMeta}>
                {getJobTitleStatusPresentation(jobTitle.status).label}
              </Text>
            </Card>

            <SectionSelect
              label="Seção da edição"
              onChange={setSection}
              options={EDIT_SECTION_OPTIONS}
              value={section}
            />

            <JobTitleDataFields
              errors={errors}
              isEditing
              notice={formatJobTitleFormNotice(errors)}
              onChange={updateValue}
              values={values}
            />

            {submitError ? <InlineNotice message={submitError} /> : null}

            <Text style={styles.footnote}>
              As alterações serão registradas no histórico do cargo.
            </Text>
          </>
        ) : (
          renderBlocked()
        )}
      </KeyboardAwareScrollView>

      {canShowForm ? (
        // Fora da rolagem, a barra fica fixa no rodapé (CARG 04).
        <View style={styles.actionBar} testID="job-title-edit-action-bar">
          <View style={styles.actions}>
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              disabled={isSubmitting}
              label="Cancelar"
              onPress={handleCancel}
              size={BUTTON_SIZES.LARGE}
              style={[styles.actionButton, isSubmitting && styles.dimmed]}
              textStyle={styles.actionText}
            />
            <Button
              disabled={!isDirty}
              label="Salvar alterações"
              loading={isSubmitting}
              loadingLabel="Enviando…"
              onPress={handleSubmit}
              size={BUTTON_SIZES.LARGE}
              style={[
                styles.actionButton,
                styles.submitButton,
                !isDirty && !isSubmitting && styles.dimmed,
              ]}
              textStyle={styles.actionText}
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
    // 11 acima do "Voltar", que tem a própria linha de 44, como nas outras
    // telas de cargo (CARG 07.14 e 07.27).
    paddingTop: 11,
    gap: 16,
  },
  summary: { gap: 6 },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  // Textos de apoio em cinza, como nas telas de cargo com frame.
  summaryMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  actionBar: {
    backgroundColor: colors.surface.default,
    borderTopWidth: 1,
    borderTopColor: colors.border.subtle,
    paddingHorizontal: 16,
    paddingVertical: 12,
    ...shadows.actionBar,
  },
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
  },
  // Raio 12 e texto de 16, como os botões dos frames de cargo.
  actionButton: { borderRadius: 12 },
  submitButton: { flex: 1 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  dimmed: { opacity: 0.5 },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
