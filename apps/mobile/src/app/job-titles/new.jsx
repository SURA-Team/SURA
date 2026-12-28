import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_DISABLED_APPEARANCES, BUTTON_STYLES } from "@/components/ui/Button";
import PageHeading, { PAGE_HEADING_APPEARANCES } from "@/components/ui/PageHeading";
import ReviewStepForm, { REVIEW_STEP_FORM_APPEARANCES } from "@/components/ui/ReviewStepForm";
import SkeletonList from "@/components/ui/SkeletonList";
import { STEPPER_VARIANTS } from "@/components/ui/Stepper";
import StateCard, { STATE_CARD_APPEARANCES, STATE_CARD_TONES } from "@/components/ui/StateCard";
import JobTitleDataFields from "@/features/job-titles/components/JobTitleDataFields";
import JobTitleOfflineBanner, {
  JOB_TITLE_OFFLINE_MESSAGES,
} from "@/features/job-titles/components/JobTitleOfflineBanner";
import JobTitleResultCard from "@/features/job-titles/components/JobTitleResultCard";
import JobTitleReview from "@/features/job-titles/components/JobTitleReview";
import {
  jobTitleCreatedResult,
  jobTitleCreatedWithoutRolesResult,
  jobTitleForbiddenDialog,
} from "@/features/job-titles/job-title-dialogs";
import {
  INITIAL_JOB_TITLE_FORM_VALUES,
  describeJobTitleReview,
  formatJobTitleFormNotice,
  isJobTitleOfflineError,
  readJobTitleSubmitError,
  toJobTitleInput,
  toRoleOptions,
  validateNewJobTitleForm,
} from "@/features/job-titles/job-title-form-model";
import useReconnectWatch from "@/features/job-titles/use-reconnect-watch";
import {
  HANDOFF_KINDS,
  LINKS_ORIGIN,
  handoffItem,
  offerItemHandoff,
} from "@/features/links/item-handoff";
import useAuth from "@/hooks/useAuth";
import {
  listRoles,
  replaceJobTitleRoles,
} from "@/services/job-title-roles/job-title-roles-service";
import { createJobTitle } from "@/services/job-titles/job-titles-service";
import {
  JOB_TITLE_FORM_PERMISSIONS,
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import { colors, fontVariants } from "@/theme";

// O máximo de `pageSize` no contrato de Usuários; os perfis cabem numa página.
const ROLES_PAGE_SIZE = 100;

/**
 * Texto acima das barras (FR-007; SPEC-007, D9): "Etapa X de 2" à esquerda e
 * "cerca de 1 min" à direita, nas duas etapas, como nos frames CARG 07.14 e
 * 07.17 (resposta da UX/UI de 2026-12-10).
 */
function formatJobTitleStepProgress(stepIndex, totalSteps) {
  return `Etapa ${stepIndex + 1} de ${totalSteps}`;
}

const STEP_PROGRESS_HINT = "cerca de 1 min";

// Título e subtítulo do CARG 07.14.
const TITLE = "Cadastrar novo cargo";
const SUBTITLE = "O cargo não fica preso a um setor. Cada setor escolhe seus cargos em Vínculos.";

/**
 * Cadastro de cargo em duas etapas (TASK-ORG-013; CARG 02.1, 02.2 e 02.5 a
 * 02.8; seção 7.2 da especificação de UX/UI). O cargo nasce ativo
 * (RN-ORG-106); o código é gerado pelo servidor e não aparece (RN-ORG-109 e
 * RN-ORG-110).
 *
 * Grava em duas etapas, conforme o ADR-030: `createJobTitle` e, em seguida,
 * `replaceJobTitleRoles` com ao menos um perfil, sem o `admin`. Se a segunda
 * falhar, inclusive por rede, o cargo fica criado e sem perfil, e a tela mostra
 * "Cargo criado sem perfis" (CARG 07.23; SPEC-007, D9). Os dois resultados são
 * um cartão na própria página, no lugar do formulário (CARG 07.18 e 07.23).
 *
 * Sem conexão em `createJobTitle` (CARG 07.26; D8; DEC-096 q3): a faixa aparece,
 * sem botão, o preenchido fica e **Cadastrar cargo** fica indisponível. Quando a
 * conexão volta, a faixa sai sozinha e o botão volta, sem reenviar.
 *
 * Aberto pela seleção dos cargos do setor, em Vínculos (`origin=links`,
 * DEC-045; SPEC-008), oferece o cargo à seleção assim que ele existe e, ao
 * concluir, volta para ela, sem o cartão de cadastro concluído. Se os perfis
 * falharem, o cartão "Cargo criado sem perfis" continua; voltar dele leva à
 * seleção com o cargo marcado (FR-018 e D6 da SPEC-008). Sem o parâmetro,
 * nada muda.
 */
export default function NewJobTitleScreen() {
  const params = useLocalSearchParams();
  const origin = Array.isArray(params?.origin) ? params.origin[0] : params?.origin;
  const fromLinks = origin === LINKS_ORIGIN;
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [availableRoles, setAvailableRoles] = useState(null);
  // `false`, `"error"` ou `"offline"` (SPEC-007, D8).
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [dialog, setDialog] = useState(null);
  // Trocar a chave remonta o formulário vazio, para "Cadastrar outro cargo"
  // (CARG 02.8), como no cadastro de propriedade.
  const [formKey, setFormKey] = useState(0);
  const [isOffline, setIsOffline] = useState(false);
  // Resultado do cadastro (CARG 07.18 ou 07.23), mostrado no lugar do formulário.
  const [result, setResult] = useState(null);

  useReconnectWatch(isOffline, () => setIsOffline(false));

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then(async (nextPermissions) => {
        // Sem a leitura de perfis, o cadastro não tem o que oferecer: a tela
        // mostra "Sem permissão" sem chamar `listRoles`.
        const nextRoles = nextPermissions.includes(PERMISSIONS.ROLES_READ)
          ? (await listRoles({ pageSize: ROLES_PAGE_SIZE }, { roles })).items
          : [];

        if (!isMounted) return;
        setPermissions(nextPermissions);
        setAvailableRoles(nextRoles);
      })
      .catch((error) => {
        if (isMounted) setLoadError(isJobTitleOfflineError(error) ? "offline" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, roles]);

  const isLoading = !loadError && (permissions === null || availableRoles === null);
  // Cadastrar cargo pede também ler e gravar os perfis (seção 8 da
  // especificação; ADR-030).
  const canCreate = JOB_TITLE_FORM_PERMISSIONS.every((permission) =>
    permissions?.includes(permission),
  );
  const roleOptions = useMemo(() => toRoleOptions(availableRoles ?? []), [availableRoles]);

  function leaveForm() {
    if (router.canGoBack()) router.back();
    else router.replace("/job-titles");
  }

  // DEC-099 q2: Cancelar sai sem pop-up de descarte e sem guardar rascunho,
  // com ou sem campos preenchidos.
  function handleCancel() {
    leaveForm();
  }

  async function handleSubmit(values) {
    let jobTitle;

    try {
      jobTitle = await createJobTitle(toJobTitleInput(values), { roles });
    } catch (error) {
      // CARG 07.25: a recusa por permissão é um pop-up, não erro de campo.
      if (error?.code === "FORBIDDEN") {
        setDialog(jobTitleForbiddenDialog("cadastrar"));
        return;
      }

      // CARG 07.26: a faixa de sem conexão, sem perder o preenchido (D8).
      if (isJobTitleOfflineError(error)) {
        setIsOffline(true);
        return;
      }

      throw error;
    }

    // Daqui em diante o cargo existe: uma falha não volta ao formulário, que
    // tentaria criá-lo de novo.
    if (fromLinks) offerItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE, handoffItem(jobTitle));
    const actions = {
      onShowJobTitle: () => router.replace(`/job-titles/${jobTitle.id}`),
      onBackToList: leaveForm,
      onCreateAnother: () => {
        setResult(null);
        setFormKey((key) => key + 1);
      },
    };

    // A falha de rede aqui também cai em "Cargo criado sem perfis": o cargo
    // já existe (SPEC-007, D8 e D9).
    try {
      await replaceJobTitleRoles(jobTitle.id, { roles: values.roles }, { roles });
    } catch {
      setResult(
        jobTitleCreatedWithoutRolesResult(jobTitle.name, {
          onCompleteInLinks: () => router.replace(`/links/job-titles/${jobTitle.id}`),
          onShowJobTitle: () => router.replace(`/job-titles/${jobTitle.id}`),
        }),
      );
      return;
    }

    if (fromLinks) {
      leaveForm();
      return;
    }

    const { roleNames } = describeJobTitleReview(values, roleOptions);
    setResult(jobTitleCreatedResult(jobTitle.name, roleNames, actions));
  }

  function retryLoad() {
    setLoadError(false);
    setReloadKey((key) => key + 1);
  }

  function renderBlocked() {
    // Sem conexão antes de carregar, o erro de carregamento, com o texto das
    // Mensagens (seção 4.1 da especificação de UX/UI; DEC-096 q3).
    if (loadError) {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          appearance={STATE_CARD_APPEARANCES.FRAME}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o cadastro"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (isLoading) return <SkeletonList count={2} label="Carregando" />;

    // CARG 07.25: sem permissão, o pop-up abaixo; "Entendi" volta à lista.
    return null;
  }

  const canShowForm = !result && !loadError && !isLoading && canCreate;
  const isWithoutPermission = !loadError && !isLoading && !canCreate;
  const noPermissionDialog = {
    ...jobTitleForbiddenDialog("cadastrar"),
    primaryAction: { label: "Entendi", onPress: leaveForm },
  };
  const modalProps = dialog ?? (isWithoutPermission ? noPermissionDialog : null);

  return (
    <View style={styles.screen}>
      {canShowForm ? (
        // O formulário rola sozinho, com a barra de ação fixa (FR-007; D9).
        <ReviewStepForm
          key={formKey}
          // CARG 07.14 a 07.26: topo, etapas, aviso e barra como nos frames.
          appearance={REVIEW_STEP_FORM_APPEARANCES.FRAME}
          banner={
            isOffline ? <JobTitleOfflineBanner message={JOB_TITLE_OFFLINE_MESSAGES.form} /> : null
          }
          backIconColor={colors.brand.deep}
          cancelButtonStyle={BUTTON_STYLES.CLEAR}
          // CARG 07.26: "Cadastrar cargo" indisponível em cinza.
          disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
          fixedActionBar
          // CARG 07.19: "Preencha…"; o nome já usado (07.21) fica sem aviso.
          formatNotice={formatJobTitleFormNotice}
          formatProgress={formatJobTitleStepProgress}
          initialValues={INITIAL_JOB_TITLE_FORM_VALUES}
          nextLabel="Continuar: Revisão"
          onCancel={handleCancel}
          onSubmit={handleSubmit}
          progressHint={STEP_PROGRESS_HINT}
          readSubmitError={readJobTitleSubmitError}
          renderDataStep={(stepProps) => (
            <JobTitleDataFields {...stepProps} roleOptions={roleOptions} />
          )}
          renderReview={(values) => (
            <JobTitleReview {...describeJobTitleReview(values, roleOptions)} />
          )}
          // CARG 07.14 e 07.17: uma barra por etapa.
          stepperVariant={STEPPER_VARIANTS.BARS}
          submitDisabled={isOffline}
          submitLabel="Cadastrar cargo"
          subtitle={SUBTITLE}
          title={TITLE}
          validate={validateNewJobTitleForm}
        />
      ) : result ? (
        // CARG 07.18 e 07.23: o resultado num cartão, no lugar do formulário.
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <JobTitleResultCard result={result}>
            {result.summary ? (
              <View style={styles.summary}>
                {result.summary.map((row) => (
                  <View
                    accessibilityLabel={`${row.label}: ${row.value}`}
                    accessible
                    key={row.label}
                    style={styles.summaryRow}
                  >
                    <Text style={styles.summaryLabel}>{row.label}</Text>
                    <Text style={styles.summaryValue}>{row.value}</Text>
                  </View>
                ))}
              </View>
            ) : null}
          </JobTitleResultCard>
        </KeyboardAwareScrollView>
      ) : (
        <KeyboardAwareScrollView
          contentContainerStyle={[styles.content, styles.contentWithBack]}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <PageHeading
            appearance={PAGE_HEADING_APPEARANCES.FRAME}
            backIconColor={colors.brand.deep}
            onBack={leaveForm}
            subtitle={SUBTITLE}
            title={TITLE}
          />
          {renderBlocked()}
        </KeyboardAwareScrollView>
      )}

      <AppModal
        {...(modalProps ?? {})}
        onRequestClose={() => (dialog ? setDialog(null) : leaveForm())}
        visible={Boolean(modalProps)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // CARG 07.18: resumo lilás de raio 12, chave cinza e valor semibold de 13.
  summary: {
    alignSelf: "stretch",
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  summaryRow: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  summaryLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  summaryValue: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  // Com o "Voltar", 11 acima da linha dele, que tem 44 (CARG 07.14).
  contentWithBack: { paddingTop: 11 },
});
