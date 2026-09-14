import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Loading from "@/components/ui/Loading";
import ScreenHeader from "@/components/ui/ScreenHeader";
import PropertyDetails from "@/features/properties/components/PropertyDetails";
import useHardwareBack from "@/hooks/useHardwareBack";
import useUserPermissions from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getPropertyById } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

export default function PropertyDetailsScreen() {
  const { id } = useLocalSearchParams();
  const insets = useSafeAreaInsets();
  const permissions = useUserPermissions();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const canUpdateProperty = permissions.includes(PERMISSIONS.PROPERTIES_UPDATE);
  const [property, setProperty] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);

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
