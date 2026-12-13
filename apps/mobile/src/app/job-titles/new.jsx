import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useMemo, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import PageHeading from "@/components/ui/PageHeading";
import ReviewStepForm from "@/components/ui/ReviewStepForm";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import JobTitleDataFields from "@/features/job-titles/components/JobTitleDataFields";
import {
  jobTitleCreatedDialog,
  jobTitleForbiddenDialog,
  jobTitleRolesNotSavedDialog,
} from "@/features/job-titles/job-title-dialogs";
import {
  INITIAL_JOB_TITLE_FORM_VALUES,
  describeJobTitleReview,
  readJobTitleSubmitError,
  toJobTitleInput,
  toRoleOptions,
  validateNewJobTitleForm,
} from "@/features/job-titles/job-title-form-model";
import {
  HANDOFF_KINDS,
  LINKS_ORIGIN,
  handoffItem,
  offerItemHandoff,
} from "@/features/links/item-handoff";
import { discardChangesDialog } from "@/features/properties/property-dialogs";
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
import { colors } from "@/theme";

// O máximo de `pageSize` no contrato de Usuários; os perfis cabem numa página.
const ROLES_PAGE_SIZE = 100;

/**
 * Cadastro de cargo em duas etapas (TASK-ORG-013; CARG 02.1, 02.2 e 02.5 a
 * 02.8; seção 7.2 da especificação de UX/UI). O cargo nasce ativo
 * (RN-ORG-106); o código é gerado pelo servidor e não aparece (RN-ORG-109 e
 * RN-ORG-110).
 *
 * Grava em duas etapas, conforme o ADR-030: `createJobTitle` e, em seguida,
 * `replaceJobTitleRoles` com ao menos um perfil, sem o `admin`. Se a segunda
 * falhar, o cargo fica criado e sem perfil, e a tela avisa para concluir em
 * Vínculos → Cargos.
 *
 * Aberto pela seleção dos cargos do setor, em Vínculos (`origin=links`,
 * DEC-045), ao concluir oferece o cargo à seleção e volta para ela, sem a
 * confirmação de cadastro concluído.
 * Se os perfis falharem, o pop-up "Perfis não gravados" continua e, ao ser
 * fechado, volta à seleção com o cargo marcado: o cargo já existe (FR-018 e
 * D6 da SPEC-008). Sem o parâmetro, nada muda.
 */
export default function NewJobTitleScreen() {
  const params = useLocalSearchParams();
  const origin = Array.isArray(params?.origin) ? params.origin[0] : params?.origin;
  const fromLinks = origin === LINKS_ORIGIN;
  // Ação ao fechar o pop-up "Perfis não gravados" sem escolher "Ir para Vínculos".
  const afterDialogCloseRef = useRef(null);
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [availableRoles, setAvailableRoles] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [isDirty, setIsDirty] = useState(false);
  const [dialog, setDialog] = useState(null);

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
      .catch(() => {
        if (isMounted) setLoadError(true);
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

  function handleCancel() {
    if (isDirty) setDialog(discardChangesDialog(leaveForm));
    else leaveForm();
  }

  async function handleSubmit(values) {
    let jobTitle;

    try {
      jobTitle = await createJobTitle(toJobTitleInput(values), { roles });
    } catch (error) {
      // CARG 07.1: a recusa por permissão é um pop-up, não erro de campo.
      if (error?.code === "FORBIDDEN") {
        setDialog(jobTitleForbiddenDialog("cadastrar"));
        return;
      }

      throw error;
    }

    // Daqui em diante o cargo existe: uma falha não volta ao formulário, que
    // tentaria criá-lo de novo.
    setIsDirty(false);
    if (fromLinks) offerItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE, handoffItem(jobTitle));
    const actions = {
      onShowJobTitle: () => router.replace(`/job-titles/${jobTitle.id}`),
      onBackToList: leaveForm,
    };

    try {
      await replaceJobTitleRoles(jobTitle.id, { roles: values.roles }, { roles });
    } catch {
      if (fromLinks) {
        // Fechar o pop-up, por "Agora não" ou fora dele, volta à seleção.
        afterDialogCloseRef.current = leaveForm;
        setDialog(
          jobTitleRolesNotSavedDialog({
            onGoToLinks: () => {
              afterDialogCloseRef.current = null;
              router.replace(`/links/job-titles/${jobTitle.id}`);
            },
          }),
        );
        return;
      }

      setDialog(
        jobTitleRolesNotSavedDialog({
          onGoToLinks: () => router.replace(`/links/job-titles/${jobTitle.id}`),
          onBackToList: leaveForm,
        }),
      );
      return;
    }

    if (fromLinks) {
      leaveForm();
      return;
    }

    setDialog(jobTitleCreatedDialog(jobTitle.name, actions));
  }

  function renderBlocked() {
    if (loadError) {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: () => {
              setLoadError(false);
              setReloadKey((key) => key + 1);
            },
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o cadastro"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (isLoading) return <SkeletonList count={2} label="Carregando" />;

    return (
      <StateCard
        action={{ label: "Voltar à lista", onPress: leaveForm }}
        description="Seu perfil não permite cadastrar cargos. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = !loadError && !isLoading && canCreate;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        {canShowForm ? (
          <ReviewStepForm
            describeReview={(values) => describeJobTitleReview(values, roleOptions)}
            initialValues={INITIAL_JOB_TITLE_FORM_VALUES}
            onCancel={handleCancel}
            onDirtyChange={setIsDirty}
            onSubmit={handleSubmit}
            readSubmitError={readJobTitleSubmitError}
            renderDataStep={(stepProps) => (
              <JobTitleDataFields {...stepProps} roleOptions={roleOptions} />
            )}
            reviewDescription="Confira os dados do cargo antes de cadastrar."
            submitLabel="Cadastrar cargo"
            title="Cadastrar novo cargo"
            validate={validateNewJobTitleForm}
          />
        ) : (
          <>
            <PageHeading onBack={leaveForm} title="Cadastrar novo cargo" />
            {renderBlocked()}
          </>
        )}
      </KeyboardAwareScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => {
          const afterClose = afterDialogCloseRef.current;
          afterDialogCloseRef.current = null;
          setDialog(null);
          afterClose?.();
        }}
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
});
