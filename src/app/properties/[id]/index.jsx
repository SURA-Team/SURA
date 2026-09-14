import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import ScreenHeader from "@/components/ui/ScreenHeader";
import InactivatePropertyModal from "@/features/properties/components/InactivatePropertyModal";
import PropertyDetails from "@/features/properties/components/PropertyDetails";
import {
  LINKED_USERS_ORIGIN,
  countLinkedUsers,
  describeLinkedUsers,
  linkedUsersHref,
} from "@/features/properties/property-inactivation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import useUserPermissions from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getPropertyById,
  inactivateProperty,
} from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

// Etapas do fluxo de inativação. Só uma fica aberta por vez.
const INACTIVATION_DIALOG = Object.freeze({
  LINKED_USERS: "linked-users",
  CONFIRM: "confirm",
  DONE: "done",
});

export default function PropertyDetailsScreen() {
  const { id } = useLocalSearchParams();
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const permissions = useUserPermissions();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const canUpdateProperty = permissions.includes(PERMISSIONS.PROPERTIES_UPDATE);
  const [property, setProperty] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [inactivationDialog, setInactivationDialog] = useState(null);
  // Guardada à parte da propriedade: a recusa do serviço pode trazer uma
  // contagem mais nova que a da cópia carregada na tela.
  const [linkedUsersCount, setLinkedUsersCount] = useState(0);

  const leaveDetails = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/properties");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leaveDetails();
      return true;
    }, [leaveDetails]),
  );

  // Recarrega a cada foco, e não só na montagem: ao voltar da edição a tela
  // precisa mostrar o que acabou de ser salvo.
  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      setLoadError(false);

      getPropertyById(propertyId)
        .then((nextProperty) => {
          if (isMounted) setProperty(nextProperty);
        })
        .catch(() => {
          if (isMounted) setLoadError(true);
        })
        .finally(() => {
          if (isMounted) setIsLoading(false);
        });

      return () => {
        isMounted = false;
      };
    }, [propertyId]),
  );

  function closeInactivationDialog() {
    setInactivationDialog(null);
  }

  function askToUnlinkUsers(count) {
    setLinkedUsersCount(count);
    setInactivationDialog(INACTIVATION_DIALOG.LINKED_USERS);
  }

  /**
   * Com usuários vinculados, nem chega a pedir o nome: a inativação seria
   * recusada, então o usuário é levado primeiro a desvinculá-los.
   */
  function handleInactivatePress() {
    const count = countLinkedUsers(property);

    if (count > 0) askToUnlinkUsers(count);
    else setInactivationDialog(INACTIVATION_DIALOG.CONFIRM);
  }

  async function handleConfirmInactivation() {
    try {
      const updated = await inactivateProperty(propertyId, {
        roles: user?.roles,
      });

      setProperty(updated);
      setInactivationDialog(INACTIVATION_DIALOG.DONE);
    } catch (error) {
      // Alguém vinculou usuários depois que a tela carregou. Não é falha a
      // mostrar no modal, é o mesmo caminho de quem já tinha usuários.
      if (error?.code === "PROPERTY_HAS_LINKED_USERS") {
        askToUnlinkUsers(error.details?.linkedUsersCount ?? 0);
        return;
      }

      throw error;
    }
  }

  // Vinda do aviso de inativação, a tela lembra por que os usuários precisam
  // sair; pelo botão do resumo, é só o controle deles.
  function goToLinkedUsersToInactivate() {
    router.push(
      linkedUsersHref(propertyId, LINKED_USERS_ORIGIN.INACTIVATION),
    );
  }

  function goToLinkedUsers() {
    router.push(linkedUsersHref(propertyId));
  }

  const unavailableTitle = loadError
    ? "Não foi possível carregar a propriedade"
    : "Propriedade não encontrada";
  const unavailableDescription = loadError
    ? "Tente novamente em alguns instantes."
    : "O registro pode ter sido removido ou o endereço acessado não existe.";

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[
          styles.content,
          { paddingBottom: Math.max(24, insets.bottom + 24) },
        ]}
        showsVerticalScrollIndicator={false}
      >
        <Breadcrumb
          items={[
            { key: "properties", label: "Propriedades", onPress: leaveDetails },
            {
              key: "details",
              label: property?.name || "Detalhes da propriedade",
            },
          ]}
        />
        <ScreenHeader
          subtitle="Consulte as informações cadastrais e organizacionais desta propriedade."
          title="Detalhes da propriedade"
        />

        {isLoading ? (
          <View style={styles.feedback}>
            <Loading accessibilityLabel="Carregando detalhes da propriedade" />
          </View>
        ) : property ? (
          <PropertyDetails
            canManage={canUpdateProperty}
            onEdit={() => router.push(`/properties/${propertyId}/edit`)}
            onInactivate={handleInactivatePress}
            onOpenLinkedUsers={goToLinkedUsers}
            property={property}
          />
        ) : (
          <View accessibilityRole="alert" style={styles.feedback}>
            <Text style={styles.feedbackTitle}>{unavailableTitle}</Text>
            <Text style={styles.feedbackDescription}>
              {unavailableDescription}
            </Text>
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Voltar para propriedades"
              onPress={leaveDetails}
              size={BUTTON_SIZES.LARGE}
              style={styles.backButton}
            />
          </View>
        )}
      </ScrollView>

      <AppModal
        description={
          property
            ? `${property.name} tem ${describeLinkedUsers(linkedUsersCount)}. Para inativá-la, é necessário desvinculá-los antes: inative esses colaboradores ou mova-os para outra propriedade.`
            : ""
        }
        iconName="alert"
        onRequestClose={closeInactivationDialog}
        // O `AppModal` fecha sozinho depois da ação, via `onRequestClose`.
        primaryAction={{
          label: "Continuar",
          onPress: goToLinkedUsersToInactivate,
        }}
        secondaryAction={{ label: "Cancelar" }}
        title="Existem colaboradores vinculados"
        visible={inactivationDialog === INACTIVATION_DIALOG.LINKED_USERS}
      />

      <InactivatePropertyModal
        onConfirm={handleConfirmInactivation}
        onRequestClose={closeInactivationDialog}
        propertyName={property?.name}
        visible={inactivationDialog === INACTIVATION_DIALOG.CONFIRM}
      />

      <AppModal
        description={
          property ? `${property.name} agora consta como inativa.` : ""
        }
        iconName="confirmed"
        onRequestClose={closeInactivationDialog}
        primaryAction={{ label: "Entendi" }}
        title="Propriedade inativada"
        visible={inactivationDialog === INACTIVATION_DIALOG.DONE}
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
  feedback: {
    minHeight: 280,
    padding: 24,
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
  },
  feedbackTitle: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
    textAlign: "center",
  },
  feedbackDescription: {
    ...typography.p,
    ...fontVariants.inter.regular,
    maxWidth: 420,
    color: colors.text.secondary,
    textAlign: "center",
  },
  backButton: { marginTop: 8, borderRadius: 8 },
});
