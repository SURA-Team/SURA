import { router } from "expo-router";
import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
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
} from "@/features/job-titles/job-title-dialogs";
import {
  INITIAL_JOB_TITLE_FORM_VALUES,
  describeJobTitleReview,
  readJobTitleSubmitError,
  toJobTitleInput,
  validateJobTitleForm,
} from "@/features/job-titles/job-title-form-model";
import { discardChangesDialog } from "@/features/properties/property-dialogs";
import useAuth from "@/hooks/useAuth";
import { createJobTitle } from "@/services/job-titles/job-titles-service";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import { colors } from "@/theme";

/**
 * Cadastro de cargo em duas etapas (TASK-ORG-013; CARG 02.1, 02.2 e 02.5 a
 * 02.8). O cargo nasce ativo (RN-ORG-106); o código é gerado pelo servidor e
 * não aparece (RN-ORG-109 e RN-ORG-110).
 */
export default function NewJobTitleScreen() {
  const { user } = useAuth();
  const roles = user?.roles;
  const insets = useSafeAreaInsets();
  const [permissions, setPermissions] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [isDirty, setIsDirty] = useState(false);
  const [dialog, setDialog] = useState(null);

  useEffect(() => {
    let isMounted = true;

    getUserPermissions({ roles })
      .then((nextPermissions) => {
        if (isMounted) setPermissions(nextPermissions);
      })
      .catch(() => {
        if (isMounted) setLoadError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, roles]);

  const isLoading = !loadError && permissions === null;
  const canCreate = Boolean(permissions?.includes(PERMISSIONS.JOB_TITLES_CREATE));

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

    setIsDirty(false);
    setDialog(
      jobTitleCreatedDialog(jobTitle.name, {
        onShowJobTitle: () => router.replace(`/job-titles/${jobTitle.id}`),
        onBackToList: leaveForm,
      }),
    );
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
        extraBottomInset={Math.max(insets.bottom, 24)}
        showsVerticalScrollIndicator={false}
      >
        {canShowForm ? (
          <ReviewStepForm
            describeReview={describeJobTitleReview}
            initialValues={INITIAL_JOB_TITLE_FORM_VALUES}
            onCancel={handleCancel}
            onDirtyChange={setIsDirty}
            onSubmit={handleSubmit}
            readSubmitError={readJobTitleSubmitError}
            renderDataStep={(stepProps) => <JobTitleDataFields {...stepProps} />}
            reviewDescription="Confira os dados do cargo antes de cadastrar."
            submitLabel="Cadastrar cargo"
            title="Cadastrar novo cargo"
            validate={validateJobTitleForm}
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
});
