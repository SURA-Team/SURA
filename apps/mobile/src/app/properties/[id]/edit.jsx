import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import PropertyEditForm from "@/features/properties/components/PropertyEditForm";
import {
  changesDialog,
  conflictDialog,
  propertyEditDiscardChangesDialog,
  forbiddenDialog,
} from "@/features/properties/property-dialogs";
import {
  PROPERTY_EDIT_SECTIONS,
  reviseOverCurrent,
  toPropertyFormValues,
  toPropertyUpdateInput,
} from "@/features/properties/property-form-model";
import {
  describePropertyChanges,
  formatPropertyMeta,
} from "@/features/properties/property-presentation";
import useAuth from "@/hooks/useAuth";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  getProperty,
  getPropertyFormOptions,
  updateProperty,
} from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

/** Subtítulo de cada seção, como nos frames PROP 04.1 a 04.4 e 04.9. */
function describeSection(sectionKey, property) {
  switch (sectionKey) {
    case "address":
      return `Atualize a localização da ${property.name}.`;
    case "contact":
      return "Atualize o responsável e as informações de contato.";
    case "photo":
      return property.photoFileId
        ? "Atualize a imagem de identificação da propriedade."
        : "Esta propriedade ainda não tem foto.";
    default:
      return `Atualize as informações cadastrais da ${property.name}.`;
  }
}

/**
 * Edição de propriedade por seção (TASK-ORG-012; PROP 04.1 a 04.9).
 *
 * Salva com o `ETag` da leitura em `If-Match`; com HTTP 412, nada foi salvo e
 * a tela recarrega antes de nova tentativa, sem repetir o envio (ADR-017).
 */
export default function EditPropertyScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [section, setSection] = useState(PROPERTY_EDIT_SECTIONS[0].key);
  const [isDirty, setIsDirty] = useState(false);
  const [showSaved, setShowSaved] = useState(false);
  const [dialog, setDialog] = useState(null);
  // "Revisar sobre a versão atual": o rascunho reaplicado depois do 412 (D10).
  const [restoredDraft, setRestoredDraft] = useState(null);

  useEffect(() => {
    let isMounted = true;

    Promise.all([
      getUserPermissions({ roles }),
      getPropertyFormOptions(),
      getProperty(propertyId),
    ])
      .then(([nextPermissions, nextOptions, nextRecord]) => {
        if (!isMounted) return;
        setPermissions(nextPermissions);
        setOptions(nextOptions);
        setRecord(nextRecord);
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "FORBIDDEN") {
          // Cai no cartão "Sem permissão" de `renderBlocked`.
          setLoadState("forbidden");
          return;
        }
        setLoadState(error?.code === "PROPERTY_NOT_FOUND" ? "not-found" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [propertyId, reloadKey, roles]);

  const property = record?.property;
  const canUpdate = Boolean(permissions?.includes(PERMISSIONS.PROPERTIES_UPDATE));
  // O `addressLine` lido fica em `savedAddressLine`: salvar outra seção, ou a
  // seção Endereço sem mudar Logradouro, Número, Complemento e Bairro, o reenvia
  // como veio; só a seção Endereço alterada envia o texto composto, e só ela
  // valida Logradouro (SPEC-005, D7; `toPropertyUpdateInput`).
  const savedValues = useMemo(
    () => (property ? toPropertyFormValues(property) : null),
    [property],
  );

  function retryLoad() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  const leaveForm = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}`);
  }, [propertyId]);

  const handleCancel = useCallback(() => {
    if (isDirty) setDialog(propertyEditDiscardChangesDialog(leaveForm));
    else leaveForm();
  }, [isDirty, leaveForm]);

  // Voltar a editar tira o aviso de "Alterações salvas".
  const handleDirtyChange = useCallback((dirty) => {
    setIsDirty(dirty);
    if (dirty) setShowSaved(false);
  }, []);

  // Recarrega a versão atual: o formulário recomeça a partir dela. Devolve a
  // propriedade recarregada, ou `null` quando a leitura falha.
  async function reloadProperty() {
    try {
      const latest = await getProperty(propertyId);
      setRecord(latest);
      return latest.property;
    } catch {
      retryLoad();
      return null;
    }
  }

  async function handleSubmit(values) {
    setShowSaved(false);

    try {
      const result = await updateProperty(propertyId, toPropertyUpdateInput(values), {
        etag: record.etag,
        roles,
      });

      setRecord(result);
      setShowSaved(true);
    } catch (error) {
      // 428 chega quando a leitura não trouxe `ETag` (ADR-017); recarregar
      // também resolve.
      if (error?.code === "PRECONDITION_FAILED" || error?.code === "PRECONDITION_REQUIRED") {
        // PROP 04.6. Recarrega antes do pop-up, como na inativação: fechar o
        // pop-up não deixa o `ETag` antigo para a próxima tentativa. Guarda as
        // três versões: a aberta, a atual e o rascunho (SPEC-005, D10).
        const opened = record.property;
        const latest = await reloadProperty();
        const changes = describePropertyChanges(opened, latest, { states: options?.states });
        const choices = latest
          ? {
              // O formulário já recomeçou da versão atual, com o `ETag` novo.
              onDiscard: () => setRestoredDraft(null),
              onReview: () =>
                setRestoredDraft(
                  reviseOverCurrent(
                    toPropertyFormValues(opened),
                    toPropertyFormValues(latest),
                    values,
                  ),
                ),
            }
          : {};
        setDialog(
          conflictDialog({
            onShowChanges: () => setDialog(changesDialog(changes, choices)),
          }),
        );
        return;
      }

      if (error?.code === "FORBIDDEN") {
        setDialog(forbiddenDialog("editar"));
        return;
      }

      throw error;
    }
  }

  function renderBlocked() {
    if (loadState === "loading") return <SkeletonList count={3} label="Carregando" />;

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.dismissTo("/properties") }}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="building"
          title="Propriedade não encontrada"
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar a propriedade"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <StateCard
        action={{ label: "Voltar à propriedade", onPress: leaveForm }}
        description="Seu perfil não permite editar propriedades. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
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
          backAccessibilityLabel="Voltar para a propriedade"
          onBack={handleCancel}
          subtitle={canShowForm ? describeSection(section, property) : undefined}
          title="Editar propriedade"
        />

        {canShowForm ? (
          <>
            {showSaved ? (
              <InlineNotice
                message="O histórico da propriedade foi atualizado."
                title="Alterações salvas"
                tone={NOTICE_TONES.SUCCESS}
              />
            ) : null}

            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text numberOfLines={2} style={styles.summaryTitle}>
                {property.name}
              </Text>
              <Text style={styles.summaryMeta}>
                {formatPropertyMeta(property, { withStatus: true })}
              </Text>
            </Card>

            <PropertyEditForm
              onCancel={handleCancel}
              onDirtyChange={handleDirtyChange}
              onSectionChange={setSection}
              onSubmit={handleSubmit}
              options={options}
              propertyId={property.id}
              restoredDraft={restoredDraft}
              savedValues={savedValues}
              section={section}
            />
          </>
        ) : (
          renderBlocked()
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
  summary: { gap: 6 },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  summaryMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
});
