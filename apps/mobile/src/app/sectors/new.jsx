import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import PageHeading from "@/components/ui/PageHeading";
import ReviewStepForm from "@/components/ui/ReviewStepForm";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import {
  HANDOFF_KINDS,
  LINKS_ORIGIN,
  handoffItem,
  offerItemHandoff,
} from "@/features/links/item-handoff";
import SectorDataFields from "@/features/sectors/components/SectorDataFields";
import {
  sectorCreatedDialog,
  sectorForbiddenDialog,
} from "@/features/sectors/sector-dialogs";
import {
  INITIAL_SECTOR_FORM_VALUES,
  describeSectorReview,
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

/** "Etapa X de 2 · cerca de 2 min", acima do indicador (seção 4.5). */
function formatSectorStepProgress(stepIndex, totalSteps) {
  return `Etapa ${stepIndex + 1} de ${totalSteps} · cerca de 2 min`;
}

/**
 * Cadastro de setor (TASK-ORG-013; SET 02.1, 02.3 e 02.5 a 02.8).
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
  // Trocar a chave remonta o formulário vazio, para "Cadastrar outro setor"
  // (SET 02.8), como no cadastro de propriedade.
  const [formKey, setFormKey] = useState(0);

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

    setDialog(
      sectorCreatedDialog(sector.name, {
        // Vínculos → Propriedades, onde se escolhe o tipo (SPEC-006, D12).
        onLinkProperties: () => router.replace("/links/properties"),
        onShowSector: () => router.replace(`/sectors/${sector.id}`),
        onCreateAnother: () => setFormKey((key) => key + 1),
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
        description="Seu perfil não permite cadastrar setores. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = !loadError && !isLoading && canCreate;

  return (
    <View style={styles.screen}>
      {canShowForm ? (
        // O formulário rola sozinho, com a barra de ação fixa (SPEC-006, D12).
        <ReviewStepForm
          key={formKey}
          describeReview={describeSectorReview}
          fixedActionBar
          formatProgress={formatSectorStepProgress}
          initialValues={INITIAL_SECTOR_FORM_VALUES}
          onCancel={handleCancel}
          onSubmit={handleSubmit}
          readSubmitError={readSectorSubmitError}
          renderDataStep={(stepProps) => (
            <SectorDataFields {...stepProps} typeOptions={options.types} />
          )}
          reviewDescription="Confira os dados do setor antes de cadastrar."
          submitLabel="Cadastrar setor"
          title="Cadastrar novo setor"
          validate={validateSectorForm}
        />
      ) : (
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <PageHeading onBack={leaveForm} title="Cadastrar novo setor" />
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
});
