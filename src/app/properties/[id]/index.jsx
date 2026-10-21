import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import PropertyDetails from "@/features/properties/components/PropertyDetails";
import {
  ALREADY_INACTIVE_DIALOG,
  changesDialog,
  conflictDialog,
  forbiddenDialog,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
} from "@/features/properties/property-dialogs";
import {
  describeInactivationBlock,
  describePropertyChanges,
} from "@/features/properties/property-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import useUserPermissions from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  getProperty,
  inactivateProperty,
} from "@/services/properties/properties-service";
import { isPropertySectorDetailAvailable } from "@/services/property-sectors/property-sectors-service";
import { colors } from "@/theme";

/** Estado da tela para uma falha ao carregar a propriedade. */
function loadStateForError(error) {
  if (error?.code === "PROPERTY_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
  return "error";
}

/**
 * Detalhe da propriedade e inativação (TASK-ORG-012; PROP 03, 03.1, 03.2 e 07).
 */
export default function PropertyDetailsScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const permissions = useUserPermissions();
  const canUpdate = permissions.includes(PERMISSIONS.PROPERTIES_UPDATE);
  const canChangeTypeSectors = permissions.includes(
    PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE,
  );
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [dialog, setDialog] = useState(null);
  const [notice, setNotice] = useState(null);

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

  const loadProperty = useCallback(
    () =>
      getProperty(propertyId).then((nextRecord) => {
        setRecord(nextRecord);
        setLoadState("ready");
        return nextRecord;
      }),
    [propertyId],
  );

  // Recarrega a cada foco: ao voltar da edição, mostra o que foi salvo.
  // "Tentar novamente" chama o mesmo carregamento.
  const loadDetails = useCallback(() => {
      let isMounted = true;

      getProperty(propertyId)
        .then((nextRecord) => {
          if (!isMounted) return;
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
  }, [propertyId]);

  useFocusEffect(loadDetails);

  async function confirmInactivation() {
    try {
      const result = await inactivateProperty(propertyId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      setDialog(null);
      setNotice("Propriedade inativada.");
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        case "PROPERTY_HAS_LINKED_USERS":
          setDialog(inactivationBlockedDialog(describeInactivationBlock(error.details)));
          return;
        case "PROPERTY_ALREADY_INACTIVE":
          await loadProperty().catch(() => {});
          setDialog(ALREADY_INACTIVE_DIALOG);
          return;
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED": {
          const before = record.property;
          const latest = await loadProperty().catch(() => null);
          setDialog(
            conflictDialog({
              onShowChanges: () =>
                setDialog(
                  changesDialog(describePropertyChanges(before, latest?.property)),
                ),
            }),
          );
          return;
        }
        case "FORBIDDEN":
          setDialog(forbiddenDialog("inativar"));
          return;
        default:
          setDialog({
            iconName: "error",
            title: "Não foi possível inativar",
            description: "Não foi possível salvar. Tente novamente.",
            primaryAction: { label: "Entendi" },
          });
      }
    }
  }

  function renderContent() {
    if (loadState === "loading") {
      return <SkeletonList count={3} label="Carregando" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.replace("/properties") }}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="building"
          title="Propriedade não encontrada"
        />
      );
    }

    if (loadState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.replace("/properties") }}
          description="Fale com um administrador para liberar a visualização de propriedades."
          icon="lock"
          title="Você não tem acesso a esta área"
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: () => {
            setLoadState("loading");
            loadDetails();
          } }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar a propriedade"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <PropertyDetails
        canManage={canUpdate}
        onChangeTypeSectors={
          canChangeTypeSectors
            ? () =>
                router.push(
                  `/properties/types/${record.property.type}/sectors?from=${encodeURIComponent(propertyId)}`,
                )
            : undefined
        }
        onEdit={() => router.push(`/properties/${propertyId}/edit`)}
        onInactivate={() => setDialog(inactivationConfirmDialog(confirmInactivation))}
        onOpenSector={
          isPropertySectorDetailAvailable()
            ? (sector) => router.push(`/properties/${propertyId}/sectors/${sector.id}`)
            : undefined
        }
        property={record.property}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para propriedades"
          onBack={leaveDetails}
          subtitle="Consulte as informações cadastrais e organizacionais desta propriedade."
          title="Detalhes da propriedade"
        />
        {notice ? <InlineNotice message={notice} tone={NOTICE_TONES.SUCCESS} /> : null}
        {renderContent()}
      </ScrollView>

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
