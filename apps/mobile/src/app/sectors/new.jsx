import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_DISABLED_APPEARANCES, BUTTON_STYLES } from "@/components/ui/Button";
import PageHeading from "@/components/ui/PageHeading";
import ReviewStepForm, { REVIEW_STEP_FORM_APPEARANCES } from "@/components/ui/ReviewStepForm";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { STEPPER_VARIANTS } from "@/components/ui/Stepper";
import {
  HANDOFF_KINDS,
  LINKS_ORIGIN,
  handoffItem,
  offerItemHandoff,
} from "@/features/links/item-handoff";
import SectorCreatedCard from "@/features/sectors/components/SectorCreatedCard";
import SectorDataFields from "@/features/sectors/components/SectorDataFields";
import SectorReview from "@/features/sectors/components/SectorReview";
import { sectorForbiddenDialog } from "@/features/sectors/sector-dialogs";
import {
  INITIAL_SECTOR_FORM_VALUES,
  readSectorSubmitError,
  toSectorInput,
  validateSectorForm,
} from "@/features/sectors/sector-form-model";
import useAuth from "@/hooks/useAuth";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import { createSector, getSectorFormOptions } from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

/** "Etapa X de 2", acima das barras, com "cerca de 1 min" à direita (SET 06.22). */
function formatSectorStepProgress(stepIndex, totalSteps) {
  return `Etapa ${stepIndex + 1} de ${totalSteps}`;
}

const STEP_PROGRESS_HINT = "cerca de 1 min";
const SUBTITLE = "Informe o nome e o tipo. Cargos e presença são definidos depois, em Vínculos.";

/**
 * Cadastro de setor (TASK-ORG-013; SET 06.22, 06.24 e 06.25). A conclusão é um
 * cartão na própria página, no lugar do formulário.
 *
 * Nome e tipo obrigatórios (RN-ORG-200); o código interno é gerado pelo
 * servidor e não aparece (RN-ORG-66). O cadastro não pede cargos: a etapa
 * "Cargos" do SET 02.2 sai com o menu Vínculos (TASK-DOC-043).
 *
 * Aberto pela seleção dos setores do tipo, em Vínculos (`origin=links`,
 * DEC-045), ao concluir oferece o setor à seleção e volta para ela, sem a
 * confirmação de cadastro concluído (FR-018 e D6 da SPEC-008). Sem o parâmetro, nada muda.
 */
export default function NewSectorScreen() {
  const params = useLocalSearchParams();
  const origin = Array.isArray(params?.origin) ? params.origin[0] : params?.origin;
  const fromLinks = origin === LINKS_ORIGIN;
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [dialog, setDialog] = useState(null);
  // Setor recém-cadastrado: com ele, a conclusão entra no lugar do formulário.
  // "Cadastrar outro setor" o tira, e o formulário volta vazio.
  const [createdSector, setCreatedSector] = useState(null);

  useEffect(() => {
    let isMounted = true;

    Promise.all([getUserPermissions({ roles }), getSectorFormOptions()])
      .then(([nextPermissions, nextOptions]) => {
        if (!isMounted) return;
        setPermissions(nextPermissions);
        setOptions(nextOptions);
      })
      .catch(() => {
        if (isMounted) setLoadError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [reloadKey, roles]);

  const isLoading = !loadError && (permissions === null || options === null);
  const canCreate = Boolean(permissions?.includes(PERMISSIONS.SECTORS_CREATE));

  function leaveForm() {
    if (router.canGoBack()) router.back();
    else router.replace("/sectors");
  }

  // DEC-099 q2: Cancelar sai sem pop-up de descarte e sem guardar rascunho,
  // com ou sem campos preenchidos.
  function handleCancel() {
    leaveForm();
  }

  async function handleSubmit(values) {
    let sector;

    try {
      sector = await createSector(toSectorInput(values), { roles });
    } catch (error) {
      // SET 07.1: a recusa por permissão é um pop-up, não erro de campo.
      if (error?.code === "FORBIDDEN") {
        setDialog(sectorForbiddenDialog("cadastrar"));
        return;
      }

      throw error;
    }

    if (fromLinks) {
      offerItemHandoff(HANDOFF_KINDS.CREATED_SECTOR, handoffItem(sector));
      leaveForm();
      return;
    }

    setCreatedSector(sector);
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
        description="Seu perfil não permite cadastrar setores. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = !createdSector && !loadError && !isLoading && canCreate;

  return (
    <View style={styles.screen}>
      {canShowForm ? (
        // O formulário rola sozinho, com a barra de ação fixa (SPEC-006, D12).
        <ReviewStepForm
          appearance={REVIEW_STEP_FORM_APPEARANCES.FRAME}
          backIconColor={colors.brand.deep}
          cancelButtonStyle={BUTTON_STYLES.CLEAR}
          disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
          fixedActionBar
          formatProgress={formatSectorStepProgress}
          initialValues={INITIAL_SECTOR_FORM_VALUES}
          nextLabel="Continuar: Revisão"
          onCancel={handleCancel}
          onSubmit={handleSubmit}
          progressHint={STEP_PROGRESS_HINT}
          readSubmitError={readSectorSubmitError}
          renderDataStep={(stepProps) => (
            <SectorDataFields {...stepProps} typeOptions={options.types} />
          )}
          renderReview={(values, reviewProps) => <SectorReview {...reviewProps} values={values} />}
          stepperVariant={STEPPER_VARIANTS.BARS}
          submitLabel="Cadastrar setor"
          subtitle={SUBTITLE}
          title="Cadastrar novo setor"
          validate={validateSectorForm}
        />
      ) : createdSector ? (
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <SectorCreatedCard
            onCreateAnother={() => setCreatedSector(null)}
            // Vínculos → Propriedades, onde se escolhe o tipo (SPEC-006, D12).
            onLinkProperties={() => router.replace("/links/properties")}
            onShowSector={(sectorId) => router.replace(`/sectors/${sectorId}`)}
            sector={createdSector}
          />
        </KeyboardAwareScrollView>
      ) : (
        <KeyboardAwareScrollView
          contentContainerStyle={[styles.content, styles.contentWithBack]}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <PageHeading onBack={leaveForm} title="Cadastrar novo setor" variant="frame" />
          {renderBlocked()}
        </KeyboardAwareScrollView>
      )}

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
  // Com o "Voltar", 11 acima da linha dele, que tem 44 (SET 06.22).
  contentWithBack: { paddingTop: 11 },
});
