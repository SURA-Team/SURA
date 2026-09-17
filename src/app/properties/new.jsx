import { router } from "expo-router";
import { useEffect, useMemo, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PropertyForm from "@/features/properties/components/PropertyForm";
import { filterStatusOptionsForRoles } from "@/features/properties/property-form-model";
import useAuth from "@/hooks/useAuth";
import {
  PERMISSIONS,
  getUserPermissions,
} from "@/services/permissions/permissions-service";
import {
  createProperty,
  getPropertyFormOptions,
} from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

export default function NewPropertyScreen() {
  const { user } = useAuth();
  const roles = user?.roles;
  const insets = useSafeAreaInsets();
  // `null` enquanto carrega: sem isso a tela mostraria "sem permissão" por um
  // instante antes de a resposta chegar.
  const [permissions, setPermissions] = useState(null);
  const [options, setOptions] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [isDirty, setIsDirty] = useState(false);
  const [createdProperty, setCreatedProperty] = useState(null);
  const [isDiscardModalVisible, setIsDiscardModalVisible] = useState(false);
  // Enquanto o cadastro é gravado, a tela inteira fica coberta: o que fosse
  // mudado depois do envio não entraria no cadastro, e sair da tela não
  // impediria a propriedade de ser criada.
  const [isSaving, setIsSaving] = useState(false);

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
  }, [roles]);

  const isLoading = !loadError && (permissions === null || options === null);
  // A rota é alcançável por link direto, então repete a verificação que já
  // esconde o botão na listagem. A decisão final continua sendo do backend.
  const canCreateProperty = Boolean(
    permissions?.includes(PERMISSIONS.PROPERTIES_CREATE),
  );

  // Cadastrar como inativa é só de administrador. O serviço recusa de qualquer
  // forma; esconder a opção evita oferecer o que vai ser negado.
  const formOptions = useMemo(
    () =>
      options && {
        ...options,
        statuses: filterStatusOptionsForRoles(options.statuses, roles),
      },
    [options, roles],
  );

  function leaveForm() {
    if (router.canGoBack()) router.back();
    else router.replace("/properties");
  }

  function handleCancel() {
    // Só confirma o descarte quando há algo a perder.
    if (isDirty) setIsDiscardModalVisible(true);
    else leaveForm();
  }

  async function handleSubmit(values) {
    setIsSaving(true);
    let property;
    try {
      property = await createProperty(values, { roles });
    } finally {
      setIsSaving(false);
    }

    setIsDirty(false);
    setCreatedProperty(property);
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={Math.max(insets.bottom, 24)}
        showsVerticalScrollIndicator={false}
      >
        <BackButton
          accessibilityLabel="Voltar para propriedades"
          onPress={handleCancel}
        />
        <Text style={styles.title}>Cadastrar nova propriedade</Text>

        {loadError ? (
          <Text style={styles.errorText}>
            Não foi possível carregar as opções do cadastro. Tente novamente em
            alguns instantes.
          </Text>
        ) : isLoading ? (
          <View style={styles.loadingContainer}>
            <Loading accessibilityLabel="Carregando o formulário" />
          </View>
        ) : canCreateProperty ? (
          <PropertyForm
            onCancel={handleCancel}
            onDirtyChange={setIsDirty}
            onSubmit={handleSubmit}
            options={formOptions}
          />
        ) : (
          <View style={styles.deniedContainer}>
            <Text style={styles.deniedText}>
              Seu perfil não tem permissão para cadastrar propriedades. Fale com
              um administrador se precisar desse acesso.
            </Text>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Voltar para propriedades"
              onPress={leaveForm}
              size={BUTTON_SIZES.LARGE}
              style={styles.deniedButton}
            />
          </View>
        )}
      </KeyboardAwareScrollView>

      <AppModal
        description="Os dados preenchidos serão perdidos."
        iconName="error"
        onRequestClose={() => setIsDiscardModalVisible(false)}
        primaryAction={{ label: "Descartar", onPress: leaveForm }}
        secondaryAction={{ label: "Continuar preenchendo" }}
        title="Descartar cadastro?"
        visible={isDiscardModalVisible}
      />

      <AppModal
        description={
          createdProperty
            ? `${createdProperty.name} já aparece na lista de propriedades.`
            : ""
        }
        iconName="confirmed"
        onRequestClose={leaveForm}
        // Sem `onPress`: o `AppModal` já chama `onRequestClose` ao acionar a
        // ação, e sair daqui duas vezes desempilharia duas telas.
        primaryAction={{ label: "Ver propriedades" }}
        title="Propriedade cadastrada"
        visible={Boolean(createdProperty)}
      />

      <LoadingOverlay
        accessibilityLabel="Cadastrando propriedade"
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
  title: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  loadingContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
  },
  deniedContainer: {
    minHeight: 260,
    alignItems: "center",
    justifyContent: "center",
    gap: 16,
  },
  deniedText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
    textAlign: "center",
  },
  deniedButton: { borderRadius: 8 },
  errorText: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.status.dangerText,
    textAlign: "center",
  },
});
