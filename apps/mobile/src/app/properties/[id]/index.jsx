import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AutocompleteField from "@/components/ui/AutocompleteField";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import InactivationImpacts from "@/features/properties/components/InactivationImpacts";
import PropertyDetails from "@/features/properties/components/PropertyDetails";
import {
  ALREADY_INACTIVE_DIALOG,
  INVALID_ACTIVATION_MANAGER_MESSAGE,
  NOT_INACTIVE_DIALOG,
  activationConfirmDialog,
  changesDialog,
  conflictDialog,
  forbiddenDialog,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
  inactivatedDialog,
} from "@/features/properties/property-dialogs";
import {
  describeInactivationBlock,
  describePropertyChanges,
} from "@/features/properties/property-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  activateProperty,
  getProperty,
  inactivateProperty,
  listPropertyManagers,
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
  const { user } = useAuth();
  // A ação é conferida com a propriedade do detalhe como alvo (SPEC-020, D11).
  const { can } = useUserPermissionsState();
  const canUpdate = can(PERMISSIONS.PROPERTIES_UPDATE, { propertyId });
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [dialog, setDialog] = useState(null);
  const [notice, setNotice] = useState(null);
  // Pop-up da reativação, com o campo "Responsável" (seção 5.8): `null` quando
  // fechado.
  const [activation, setActivation] = useState(null);
  // Na reativação, os candidatos são os desta propriedade (SPEC-020, D7).
  const searchManagers = useCallback(
    (query) => listPropertyManagers({ query, propertyId }).then((result) => result.items),
    [propertyId],
  );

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
      // Conclusão do PROP 03.3 no lugar do aviso curto.
      setDialog(
        inactivatedDialog(result.property?.name ?? record.property.name, {
          onShowProperties: () => router.replace("/properties"),
        }),
      );
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        case "PROPERTY_HAS_LINKED_USERS":
          setDialog(
            inactivationBlockedDialog(describeInactivationBlock(error.details), {
              // A lista de usuários abre já filtrada pela propriedade (D9).
              onShowCollaborators: () =>
                router.push({ pathname: "/users", params: { propertyId } }),
            }),
          );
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

  function openActivation() {
    setActivation({ query: "", manager: null, fieldError: null, failure: null });
  }

  // Troca o pop-up da reativação pelo de uma recusa.
  function replaceActivation(nextDialog) {
    setActivation(null);
    setDialog(nextDialog);
  }

  // Seção 5.8: o responsável escolhido vai em `managerId`, com o `ETag` da
  // leitura em `If-Match`. A propriedade volta sempre a `active`.
  async function confirmActivation() {
    try {
      const result = await activateProperty(
        propertyId,
        { managerId: activation.manager.id },
        { etag: record.etag, roles: user?.roles },
      );

      setRecord(result);
      setActivation(null);
      setNotice("Propriedade reativada.");
    } catch (error) {
      switch (error?.code) {
        // O pop-up continua aberto, com o campo em destaque.
        case "VALIDATION_ERROR": {
          const isManager = error.details?.field === "managerId";
          setActivation((current) => ({
            ...current,
            fieldError: isManager ? INVALID_ACTIVATION_MANAGER_MESSAGE : null,
            failure: isManager ? null : "Não foi possível salvar. Tente novamente.",
          }));
          return;
        }
        case "PROPERTY_NOT_INACTIVE":
          await loadProperty().catch(() => {});
          replaceActivation(NOT_INACTIVE_DIALOG);
          return;
        case "PROPERTY_NOT_FOUND":
          setActivation(null);
          setLoadState("not-found");
          return;
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED": {
          const before = record.property;
          const latest = await loadProperty().catch(() => null);
          replaceActivation(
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
          replaceActivation(forbiddenDialog("reativar"));
          return;
        default:
          // `SERVICE_UNAVAILABLE` ou falha de conexão: nada foi gravado, e o
          // pop-up continua aberto para nova tentativa.
          setActivation((current) => ({
            ...current,
            failure: "Não foi possível salvar. Tente novamente.",
          }));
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
        onEdit={() => router.push(`/properties/${propertyId}/edit`)}
        onActivate={openActivation}
        onInactivate={() =>
          setDialog(
            inactivationConfirmDialog(record.property.name, confirmInactivation, {
              collaboratorsCount: record.property.collaboratorsCount,
            }),
          )
        }
        onOpenSector={
          isPropertySectorDetailAvailable()
            ? (sector) => router.push(`/properties/${propertyId}/sectors/${sector.id}`)
            : undefined
        }
        property={record.property}
      />
    );
  }

  // `impacts` é a caixa do PROP 03.1; o resto vai para o `AppModal`.
  const { impacts, ...dialogProps } = dialog ?? {};

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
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

      {/* Um só pop-up: a recusa da reativação troca o conteúdo sem fechar e
          reabrir um Modal nativo, o que no iOS pode engolir o segundo. */}
      <AppModal
        {...(activation
          ? activationConfirmDialog({
              onConfirm: confirmActivation,
              canConfirm: Boolean(activation.manager),
            })
          : dialogProps)}
        onRequestClose={() => (activation ? setActivation(null) : setDialog(null))}
        visible={Boolean(activation || dialog)}
      >
        {activation ? (
          <>
            {activation.failure ? <InlineNotice message={activation.failure} /> : null}
            <AutocompleteField
              error={activation.fieldError ?? undefined}
              label="Responsável"
              onQueryChange={(query) =>
                setActivation((current) => ({ ...current, query, fieldError: null }))
              }
              onSearch={searchManagers}
              onSelect={(manager) =>
                setActivation((current) => ({ ...current, manager, fieldError: null }))
              }
              placeholder="Selecione o responsável"
              query={activation.query}
              selected={activation.manager}
            />
          </>
        ) : impacts ? (
          <InactivationImpacts items={impacts} />
        ) : null}
      </AppModal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
});
