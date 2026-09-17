import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PropertyEditForm from "@/features/properties/components/PropertyEditForm";
import {
  filterStatusOptionsForEditing,
  isReactivation,
  PROPERTY_EDIT_SECTIONS,
  toPropertyFormValues,
} from "@/features/properties/property-form-model";
import { getPropertyTypeLabel } from "@/features/properties/property-presentation";
import useAuth from "@/hooks/useAuth";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  PROPERTY_STATUS_LABELS,
  getPropertyById,
  getPropertyFormOptions,
  updateProperty,
} from "@/services/properties/properties-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

/**
 * O que a tela diz que dá para fazer em cada seção. "de" e não "da": o nome
 * pode ser de um hotel, e o artigo não acompanharia.
 */
function describeSection(sectionKey, propertyName) {
  switch (sectionKey) {
    case "address":
      return `Atualize a localização de ${propertyName}.`;
    case "contact":
      return "Atualize o responsável e as informações de contato.";
    case "photo":
      return "Atualize a imagem de identificação da propriedade.";
    default:
      return `Atualize as informações cadastrais de ${propertyName}.`;
  }
}

export default function EditPropertyScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const roles = user?.roles;
  const insets = useSafeAreaInsets();
  // `null` enquanto carrega: sem isso a tela mostraria "sem permissão" ou "não
  // encontrada" por um instante antes de as respostas chegarem.
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [property, setProperty] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [section, setSection] = useState(PROPERTY_EDIT_SECTIONS[0].key);
  const [isDirty, setIsDirty] = useState(false);
  // Enquanto a gravação está em curso, a tela inteira fica coberta: o que fosse
  // digitado depois do envio seria apagado pela resposta, e sair da tela não
  // impediria a alteração de ser gravada.
  const [isSaving, setIsSaving] = useState(false);
  // O rótulo da seção vai junto com o resultado, para a mensagem sempre falar
  // da seção que foi de fato salva.
  const [saveResult, setSaveResult] = useState(null);
  const [isDiscardModalVisible, setIsDiscardModalVisible] = useState(false);
  // Guarda a decisão pendente sobre reativar: `resolve` devolve a resposta a
  // quem está esperando em `handleSubmit`.
  const [reactivation, setReactivation] = useState(null);

  useEffect(() => {
    let isMounted = true;

    Promise.all([
      getUserPermissions({ roles }),
      getPropertyFormOptions(),
      getPropertyById(propertyId),
    ])
      .then(([nextPermissions, nextOptions, nextProperty]) => {
        if (!isMounted) return;

        setPermissions(nextPermissions);
        setOptions(nextOptions);
        setProperty(nextProperty);
      })
      .catch(() => {
        if (isMounted) setLoadError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [propertyId, roles]);

  // As três respostas chegam juntas, então basta uma delas para saber se ainda
  // está carregando.
  const isLoading = !loadError && permissions === null;
  const isMissing = !loadError && !isLoading && !property;
  // A rota é alcançável por link direto, então repete a verificação que já
  // esconde o lápis na listagem e nos detalhes. A decisão final continua sendo
  // do serviço, que confere a permissão de novo.
  const canUpdateProperty = Boolean(
    permissions?.includes(PERMISSIONS.PROPERTIES_UPDATE),
  );

  // Inativar é a ação da tela de detalhes, não uma escolha do formulário — nem
  // para o administrador. O serviço recusa a transição de qualquer forma;
  // esconder a opção evita oferecer o que vai ser negado. Uma propriedade que já
  // está inativa mantém a opção, que é o seu valor atual.
  const formOptions = useMemo(
    () =>
      options && {
        ...options,
        statuses: filterStatusOptionsForEditing(
          options.statuses,
          property?.status,
        ),
      },
    [options, property?.status],
  );

  const savedValues = useMemo(
    () => (property ? toPropertyFormValues(property) : null),
    [property],
  );

  const leaveForm = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}`);
  }, [propertyId]);

  function goToProperties() {
    router.dismissTo("/properties");
  }

  const handleCancel = useCallback(() => {
    // Só confirma o descarte quando há algo a perder.
    if (isDirty) setIsDiscardModalVisible(true);
    else leaveForm();
  }, [isDirty, leaveForm]);

  /**
   * Pergunta antes de devolver a propriedade ao ar e espera a resposta.
   *
   * A promessa fica pendente enquanto o modal está aberto; o botão "Salvar
   * alterações" segue em carregamento até a decisão, o que também impede um
   * segundo envio por baixo do modal.
   */
  function confirmReactivation(statusLabel) {
    return new Promise((resolve) => setReactivation({ resolve, statusLabel }));
  }

  function settleReactivation(isConfirmed) {
    // O `AppModal` chama `onRequestClose` depois da ação, então este caminho
    // roda duas vezes ao confirmar. Resolver de novo não muda a resposta.
    reactivation?.resolve(isConfirmed);
    setReactivation(null);
  }

  // Cada seção é salva sozinha, assim que o usuário confirma; a tela continua
  // aberta para quem quiser editar outra.
  async function handleSubmit(values) {
    if (isReactivation(property?.status, values.status)) {
      const isConfirmed = await confirmReactivation(
        PROPERTY_STATUS_LABELS[values.status] ?? values.status,
      );

      // Desistir não desfaz o que está no formulário: o status escolhido
      // continua lá, só não foi salvo.
      if (!isConfirmed) return;
    }

    // O overlay só aparece aqui, depois da confirmação: antes disso cobriria o
    // modal de reativação.
    setIsSaving(true);
    let updated;
    try {
      updated = await updateProperty(propertyId, values, { roles });
    } finally {
      setIsSaving(false);
    }

    setProperty(updated);
    setSaveResult({ name: updated.name, sectionLabel });
  }

  const sectionLabel =
    PROPERTY_EDIT_SECTIONS.find((item) => item.key === section)?.label ?? "";
  const canShowForm = !loadError && !isLoading && property && canUpdateProperty;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={Math.max(insets.bottom, 24)}
        showsVerticalScrollIndicator={false}
      >
        <BackButton
          accessibilityLabel="Voltar para a propriedade"
          onPress={handleCancel}
        />
        <View style={styles.header}>
          <Text style={styles.title}>Editar propriedade</Text>
          {canShowForm ? (
            <Text style={styles.subtitle}>
              {describeSection(section, property.name)}
            </Text>
          ) : null}
        </View>

        {loadError ? (
          <Text style={styles.errorText}>
            Não foi possível carregar a propriedade. Tente novamente em alguns
            instantes.
          </Text>
        ) : isMissing ? (
          <View style={styles.feedbackContainer}>
            <Text style={styles.feedbackText}>
              Propriedade não encontrada. O registro pode ter sido removido ou o
              endereço acessado não existe.
            </Text>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Voltar para propriedades"
              onPress={goToProperties}
              size={BUTTON_SIZES.LARGE}
              style={styles.feedbackButton}
            />
          </View>
        ) : isLoading ? (
          <View style={styles.feedbackContainer}>
            <Loading accessibilityLabel="Carregando o formulário" />
          </View>
        ) : canUpdateProperty ? (
          <>
            <View style={styles.summary}>
              <Text numberOfLines={2} style={styles.summaryTitle}>
                {property.name}
              </Text>
              <Text style={styles.summaryDescription}>
                {[
                  getPropertyTypeLabel(property.type),
                  [property.city, property.state].filter(Boolean).join(", "),
                  PROPERTY_STATUS_LABELS[property.status],
                ]
                  .filter(Boolean)
                  .join(" • ")}
              </Text>
            </View>

            <PropertyEditForm
              onCancel={handleCancel}
              onDirtyChange={setIsDirty}
              onSectionChange={setSection}
              onSubmit={handleSubmit}
              options={formOptions}
              savedValues={savedValues}
              section={section}
            />
          </>
        ) : (
          <View style={styles.feedbackContainer}>
            <Text style={styles.feedbackText}>
              Seu perfil não tem permissão para editar propriedades. Fale com um
              administrador se precisar desse acesso.
            </Text>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Voltar para a propriedade"
              onPress={leaveForm}
              size={BUTTON_SIZES.LARGE}
              style={styles.feedbackButton}
            />
          </View>
        )}
      </KeyboardAwareScrollView>

      <AppModal
        description={
          reactivation
            ? `${property?.name} volta a constar como ${reactivation.statusLabel} na listagem e para todos os setores vinculados.`
            : ""
        }
        iconName="alert"
        onRequestClose={() => settleReactivation(false)}
        primaryAction={{
          label: "Reativar",
          onPress: () => settleReactivation(true),
        }}
        secondaryAction={{ label: "Cancelar" }}
        title="Reativar a propriedade?"
        visible={Boolean(reactivation)}
      />

      <AppModal
        description="As alterações feitas nesta seção serão perdidas."
        iconName="error"
        onRequestClose={() => setIsDiscardModalVisible(false)}
        primaryAction={{ label: "Descartar", onPress: leaveForm }}
        secondaryAction={{ label: "Continuar editando" }}
        title="Descartar alterações?"
        visible={isDiscardModalVisible}
      />

      <AppModal
        description={
          saveResult
            ? `A seção ${saveResult.sectionLabel} de ${saveResult.name} foi atualizada. Você pode continuar editando as demais.`
            : ""
        }
        iconName="confirmed"
        onRequestClose={() => setSaveResult(null)}
        primaryAction={{ label: "Continuar editando" }}
        secondaryAction={{ label: "Ver propriedade", onPress: leaveForm }}
        title="Alterações salvas"
        visible={Boolean(saveResult)}
      />

      <LoadingOverlay
        accessibilityLabel="Salvando alterações"
        visible={isSaving}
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
  header: { gap: 4 },
  title: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  summary: {
    padding: 16,
    gap: 6,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  summaryDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  feedbackContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
    gap: 16,
  },
  feedbackText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  feedbackButton: { borderRadius: 8 },
  errorText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
});
