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
import PropertyChangesView from "@/features/properties/components/PropertyChangesView";
import PropertyEditForm from "@/features/properties/components/PropertyEditForm";
import PropertyRevisionNotice from "@/features/properties/components/PropertyRevisionNotice";
import {
  forbiddenDialog,
  propertyEditConflictDialog,
  propertyEditDiscardChangesDialog,
  propertyEditDiscardDraftDialog,
} from "@/features/properties/property-dialogs";
import {
  PROPERTY_EDIT_SECTIONS,
  buildRevision,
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

/** Estado da tela para uma falha ao carregar a propriedade. */
function loadStateForError(error) {
  // Cai no cartão "Sem permissão" de `renderBlocked`.
  if (error?.code === "FORBIDDEN") return "forbidden";
  return error?.code === "PROPERTY_NOT_FOUND" ? "not-found" : "error";
}

/**
 * Subtítulo da página: o mesmo em todas as seções (PROP 05.29 a 05.33), e o
 * aviso de sem foto na seção Foto da propriedade sem foto (PROP 05.47).
 */
function describeSection(sectionKey, property) {
  if (sectionKey === "photo" && !property.photoFileId) {
    return "Esta propriedade ainda não tem foto.";
  }
  return `Atualize os dados da ${property.name}.`;
}

/**
 * Edição de propriedade por seção (PROP 05.29 a 05.48; SPEC-005, história 4).
 *
 * Salva com o `ETag` da leitura em `If-Match`; com HTTP 412, nada foi salvo, e
 * a versão atual é lida antes de nova tentativa, sem repetir o envio (ADR-017).
 * O conflito abre o PROP 05.39, e "Ver alterações", as telas dos HIST 12.22 a
 * 12.25 (SPEC-012, história 4). O que foi digitado só se perde quando a pessoa
 * descarta ou escolhe carregar a versão mais nova.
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
  // O rascunho reposto no formulário depois de "Ver alterações" (SPEC-005, D10).
  const [restoredDraft, setRestoredDraft] = useState(null);
  // Revisão sobre a versão atual (HIST 12.25): `buildRevision`, até salvar.
  const [revision, setRevision] = useState(null);
  // Tela "Ver alterações" (HIST 12.22 e 12.23): `{ draft, latest, isLoading }`.
  // `record` continua sendo a versão aberta até a pessoa escolher, e `latest` é
  // a atual, ou `null` quando ela não carregou.
  const [changesView, setChangesView] = useState(null);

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
        setLoadState(loadStateForError(error));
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

  // Voltar a editar tira o aviso de "Alterações salvas". Sem nada a salvar, a
  // revisão acaba: o seletor de seção volta, e o aviso não pede para salvar.
  const handleDirtyChange = useCallback((dirty) => {
    setIsDirty(dirty);
    if (dirty) setShowSaved(false);
    else setRevision(null);
  }, []);

  /** A versão atual, ou `null` quando a leitura falha e pode ser repetida. */
  async function readLatest() {
    try {
      return await getProperty(propertyId);
    } catch (error) {
      const nextState = loadStateForError(error);
      if (nextState !== "error") setLoadState(nextState);
      return null;
    }
  }

  // "Ver alterações": lê a versão atual e a compara com a aberta, sem mexer no
  // formulário. Sem conseguir ler, a tela mostra o erro do HIST 12.23.
  async function showChanges(draft) {
    const latest = await readLatest();
    setChangesView({ draft, latest, isLoading: false });
  }

  async function retryChanges() {
    setChangesView((current) => ({ ...current, isLoading: true }));
    const latest = await readLatest();
    // Quem voltou à edição durante a leitura continua nela.
    setChangesView((current) => current && { ...current, latest, isLoading: false });
  }

  // "Carregar a versão mais nova": o formulário recomeça a partir dela. Sem
  // conseguir ler, nada se perde: a nova tentativa fica em "Ver alterações".
  async function loadLatest(draft) {
    const latest = await readLatest();

    if (!latest) {
      setChangesView({ draft, latest, isLoading: false });
      return;
    }
    setRestoredDraft(null);
    setRevision(null);
    setRecord(latest);
  }

  // Lido aqui, e não dentro de `closeChanges`: ali, o React Compiler leria
  // `changesView.draft` sem o `?.` a cada renderização, e a tela quebraria ao abrir.
  const draftInChanges = changesView?.draft ?? null;

  // Volta à edição como ela estava: o `ETag` continua o antigo, e salvar de novo
  // mostra o conflito outra vez.
  const closeChanges = useCallback(() => {
    setRestoredDraft(draftInChanges);
    setChangesView(null);
  }, [draftInChanges]);

  // As mudanças de quem edita entram sobre a versão atual, com o `ETag` dela.
  function reviewChanges() {
    const { draft, latest } = changesView;
    const nextRevision = buildRevision(
      toPropertyFormValues(property),
      toPropertyFormValues(latest.property),
      draft,
    );

    setRecord(latest);
    setRevision(nextRevision);
    setRestoredDraft(nextRevision.values);
    setChangesView(null);
  }

  async function handleSubmit(values) {
    setShowSaved(false);

    try {
      const result = await updateProperty(propertyId, toPropertyUpdateInput(values), {
        etag: record.etag,
        roles,
      });

      setRecord(result);
      setRestoredDraft(null);
      setRevision(null);
      setShowSaved(true);
    } catch (error) {
      // 428 chega quando a leitura não trouxe `ETag` (ADR-017); recarregar
      // também resolve.
      if (error?.code === "PRECONDITION_FAILED" || error?.code === "PRECONDITION_REQUIRED") {
        // PROP 05.39. O formulário e o `ETag` ficam como estão até a escolha:
        // fechar o pop-up não perde o que foi digitado.
        setDialog(
          propertyEditConflictDialog({
            onShowChanges: () => showChanges(values),
            onLoadLatest: () => loadLatest(values),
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
    if (loadState === "loading") {
      return <SkeletonList count={3} label="Carregando a propriedade…" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{
            label: "Voltar para propriedades",
            onPress: () => router.dismissTo("/properties"),
          }}
          description="Ela pode ter sido removida ou o link está errado."
          icon="building"
          title="Propriedade não encontrada"
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          description="Confira sua internet e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar a propriedade"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <StateCard
        action={{ label: "Voltar à propriedade", onPress: leaveForm }}
        description="Você não tem permissão para editar propriedades. Fale com o administrador do SURA."
        icon="lock"
        title="Sem permissão para esta ação"
      />
    );
  }

  const canShowForm = loadState === "ready" && canUpdate;
  const heading = (
    <PageHeading
      backAccessibilityLabel="Voltar para a propriedade"
      onBack={handleCancel}
      subtitle={canShowForm ? describeSection(section, property) : undefined}
      title="Editar propriedade"
    />
  );

  function renderForm() {
    if (changesView) {
      return (
        <PropertyChangesView
          changes={
            changesView.latest
              ? describePropertyChanges(property, changesView.latest.property, {
                  states: options?.states,
                })
              : undefined
          }
          isLoading={changesView.isLoading}
          onBack={closeChanges}
          onDiscard={() => setDialog(propertyEditDiscardDraftDialog(leaveForm))}
          onRetry={retryChanges}
          onReview={reviewChanges}
        />
      );
    }

    return (
      <PropertyEditForm
        header={
          <>
            {heading}

            {/* PROP 05.38. */}
            {showSaved ? (
              <InlineNotice
                message="Alterações salvas. O histórico da propriedade foi atualizado."
                tone={NOTICE_TONES.SUCCESS}
              />
            ) : null}

            {/* Na revisão, o aviso entra no lugar do resumo (HIST 12.25). */}
            {revision ? (
              <PropertyRevisionNotice />
            ) : (
              <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
                <Text numberOfLines={2} style={styles.summaryTitle}>
                  {property.name}
                </Text>
                <Text style={styles.summaryMeta}>
                  {formatPropertyMeta(property, { withStatus: true })}
                </Text>
              </Card>
            )}
          </>
        }
        onCancel={handleCancel}
        onDirtyChange={handleDirtyChange}
        onSectionChange={setSection}
        onSubmit={handleSubmit}
        options={options}
        propertyId={property.id}
        restoredDraft={restoredDraft}
        revision={revision}
        savedValues={savedValues}
        section={section}
      />
    );
  }

  return (
    <View style={styles.screen}>
      {/* O formulário tem a própria rolagem, com a barra de ações fixa abaixo
          dela (FR-027). */}
      {canShowForm ? (
        renderForm()
      ) : (
        <KeyboardAwareScrollView
          contentContainerStyle={styles.content}
          extraBottomInset={24}
          showsVerticalScrollIndicator={false}
        >
          {heading}
          {renderBlocked()}
        </KeyboardAwareScrollView>
      )}

      <AppModal
        variant="frame"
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
