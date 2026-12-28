import { router } from "expo-router";
import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import PropertyForm from "@/features/properties/components/PropertyForm";
import {
  createdDialog,
  discardChangesDialog,
  forbiddenDialog,
} from "@/features/properties/property-dialogs";
import { toPropertyInput } from "@/features/properties/property-form-model";
import useAuth from "@/hooks/useAuth";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  createProperty,
  getPropertyFormOptions,
} from "@/services/properties/properties-service";
import { colors } from "@/theme";

/**
 * Cadastro de propriedade em quatro etapas (TASK-ORG-012; PROP 02.1 a 02.8).
 *
 * A propriedade entra como Ativa, sem escolher a situação (ADR-037); o código
 * interno é gerado pelo servidor e não aparece (RN-ORG-02).
 */
export default function NewPropertyScreen() {
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [isDirty, setIsDirty] = useState(false);
  const [dialog, setDialog] = useState(null);
  // Trocar a chave remonta o formulário vazio, para "Cadastrar outra
  // propriedade" (PROP 02.8).
  const [formKey, setFormKey] = useState(0);

  useEffect(() => {
    let isMounted = true;

    Promise.all([getUserPermissions({ roles }), getPropertyFormOptions()])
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
  const canCreate = Boolean(permissions?.includes(PERMISSIONS.PROPERTIES_CREATE));

  function leaveForm() {
    if (router.canGoBack()) router.back();
    else router.replace("/properties");
  }

  /**
   * Com rascunho, "Cancelar" sai sem perguntar e mantém o rascunho (SPEC-014,
   * FR-008); só pergunta quando há campos fora do rascunho preenchidos, que se
   * perderiam (DEC-129; SPEC-041). Sem rascunho, segue como antes.
   */
  function handleCancel({ hasDraft = false, hasFieldsOutsideDraft = false } = {}) {
    const shouldConfirm = hasDraft ? hasFieldsOutsideDraft : isDirty;

    if (shouldConfirm) setDialog(discardChangesDialog(leaveForm));
    else leaveForm();
  }

  async function handleSubmit(values) {
    let property;

    try {
      property = await createProperty(toPropertyInput(values), { roles });
    } catch (error) {
      // PROP 07.1: a recusa por permissão é um pop-up, não erro de campo.
      if (error?.code === "FORBIDDEN") {
        setDialog(forbiddenDialog("cadastrar"));
        return;
      }

      throw error;
    }

    setIsDirty(false);
    setDialog(
      createdDialog(property.name, {
        // Os setores são do tipo de propriedade, e não de cada uma (ADR-017):
        // a tela é a dos setores do tipo, em Vínculos → Propriedades.
        onLinkSectors: () => router.replace(`/links/properties/${property.type}`),
        onShowProperty: () => router.replace(`/properties/${property.id}`),
        onCreateAnother: () => setFormKey((key) => key + 1),
      }),
    );

    // Confirmado pelo servidor: o formulário apaga o rascunho (SPEC-014, FR-010).
    return true;
  }

  function renderBlocked() {
    if (loadError) {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: () => {
            setLoadError(false);
            setReloadKey((key) => key + 1);
          } }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o cadastro"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (isLoading) return <SkeletonList count={3} label="Carregando" />;

    return (
      <StateCard
        action={{ label: "Voltar à lista", onPress: leaveForm }}
        description="Você não tem permissão para cadastrar propriedades. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = !loadError && !isLoading && canCreate;

  return (
    <View style={styles.screen}>
      {/* O formulário tem a própria rolagem, com a barra de ação fixa abaixo
          dela (TASK-ORG-030). */}
      {canShowForm ? (
        <PropertyForm
          key={formKey}
          draftUserId={user?.id ?? null}
          onCancel={handleCancel}
          onDirtyChange={setIsDirty}
          onSubmit={handleSubmit}
          options={options}
        />
      ) : (
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          <PageHeading onBack={leaveForm} title="Cadastrar nova propriedade" variant="frame" />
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
    paddingTop: 11,
    gap: 16,
  },
});
