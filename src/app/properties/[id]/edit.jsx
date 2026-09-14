import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import PropertyForm from "@/features/properties/components/PropertyForm";
import {
  filterStatusOptionsForEditing,
  isReactivation,
  toPropertyFormValues,
} from "@/features/properties/property-form-model";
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
import { colors, fontVariants, typography } from "@/theme";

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
  const [isDirty, setIsDirty] = useState(false);
  const [savedProperty, setSavedProperty] = useState(null);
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

  const initialValues = useMemo(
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

  function handleCancel() {
    // Só confirma o descarte quando há algo a perder.
    if (isDirty) setIsDiscardModalVisible(true);
    else leaveForm();
  }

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

  async function handleSubmit(values) {
    if (isReactivation(property?.status, values.status)) {
      const isConfirmed = await confirmReactivation(
        PROPERTY_STATUS_LABELS[values.status] ?? values.status,
      );

      // Desistir não desfaz o que está no formulário: o status escolhido
      // continua lá, só não foi salvo.
      if (!isConfirmed) return;
    }

    const updated = await updateProperty(propertyId, values, { roles });

    setIsDirty(false);
    setProperty(updated);
    setSavedProperty(updated);
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={Math.max(insets.bottom, 24)}
        showsVerticalScrollIndicator={false}
      >
        <Breadcrumb
          items={[
            {
              key: "properties",
              label: "Propriedades",
              onPress: goToProperties,
            },
            {
              key: "details",
              label: property?.name || "Propriedade",
              onPress: handleCancel,
            },
            { key: "edit", label: "Editar" },
          ]}
        />
        <Text style={styles.title}>Editar propriedade</Text>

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
          <PropertyForm
            cancelLabel="Voltar"
            cancelReturnsToPreviousStep
            initialValues={initialValues}
            isEditing
            onCancel={handleCancel}
            onDirtyChange={setIsDirty}
            onSubmit={handleSubmit}
            options={formOptions}
            submitErrorFallback="Não foi possível salvar as alterações. Tente novamente em alguns instantes."
            submitLabel="Salvar alterações"
          />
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
        description="As alterações feitas serão perdidas."
        iconName="error"
        onRequestClose={() => setIsDiscardModalVisible(false)}
        primaryAction={{ label: "Descartar", onPress: leaveForm }}
        secondaryAction={{ label: "Continuar editando" }}
        title="Descartar alterações?"
        visible={isDiscardModalVisible}
      />

      <AppModal
        description={
          savedProperty
            ? `Os dados de ${savedProperty.name} foram atualizados.`
            : ""
        }
        iconName="confirmed"
        onRequestClose={leaveForm}
        // Sem `onPress`: o `AppModal` já chama `onRequestClose` ao acionar a
        // ação, e sair daqui duas vezes desempilharia duas telas.
        primaryAction={{ label: "Ver propriedade" }}
        title="Alterações salvas"
        visible={Boolean(savedProperty)}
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
  title: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.text.input,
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
