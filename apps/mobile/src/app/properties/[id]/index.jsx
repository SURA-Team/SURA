import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ImpactSections from "@/components/ui/ImpactSections";
import InlineNotice from "@/components/ui/InlineNotice";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import RecentHistory from "@/features/history/components/RecentHistory";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import PropertyDetails from "@/features/properties/components/PropertyDetails";
import PropertyManagersField from "@/features/properties/components/PropertyManagersField";
import {
  ACTIVATION_MANAGERS_EMPTY,
  ACTIVATION_MANAGERS_HINT,
  ALREADY_INACTIVE_NOTICE,
  INACTIVATION_CONFLICT_DIALOG,
  NOT_INACTIVE_DIALOG,
  activationConfirmDialog,
  changesDialog,
  conflictDialog,
  forbiddenDialog,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
  inactivationUnavailableDialog,
  inactivatedDialog,
} from "@/features/properties/property-dialogs";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
import { cancelledInvitationsNotice, toCount } from "@/features/impact/impact-messages";
import {
  getManagersFieldMessage,
  toPropertyManagersInput,
} from "@/features/properties/property-form-model";
import { describePropertyChanges } from "@/features/properties/property-presentation";
import { propertySectorRoute } from "@/features/properties/use-property-sector";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  activateProperty,
  getProperty,
  getPropertyInactivationImpact,
  inactivateProperty,
  listPropertyManagers,
} from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

/** Estado da tela para uma falha ao carregar a propriedade. */
function loadStateForError(error) {
  if (error?.code === "PROPERTY_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
  return "error";
}

/**
 * Detalhe da propriedade e inativação (PROP 05.12 a 05.28; SPEC-005, história
 * 3). "Editar propriedade" fica na barra fixa do rodapé (PROP 05.12). O bloco
 * "Histórico recente" usa o campo `history` do próprio detalhe (HIST 12.01;
 * SPEC-012, história 3).
 */
export default function PropertyDetailsScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  // A ação é conferida com a propriedade do detalhe como alvo (SPEC-020, D11).
  const { can } = useUserPermissionsState();
  const canUpdate = can(PERMISSIONS.PROPERTIES_UPDATE, { propertyId });
  const canReadHistory = can(PERMISSIONS.HISTORY_READ, { propertyId });
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [isHistoryLoading, setIsHistoryLoading] = useState(false);
  const [dialog, setDialog] = useState(null);
  // Consulta prévia da inativação em andamento (PROP 10.01 a 10.03).
  const [checkingInactivation, setCheckingInactivation] = useState(false);
  const [notice, setNotice] = useState(null);
  // Aviso flutuante da reativação concluída (PROP 13.22).
  const [floatingNotice, setFloatingNotice] = useState(null);
  const hideFloatingNotice = useCallback(() => setFloatingNotice(null), []);
  // Pop-up da reativação, com os responsáveis (seção 5.8 e SPEC-013): `null`
  // quando fechado.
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

  // PROP 10.03; a lista de usuários abre já filtrada pela propriedade (D9).
  function blockedDialogFor(details) {
    return inactivationBlockedDialog(record.property.name, details, {
      // Os colaboradores vinculados, para transferi-los (SPEC-018, D10; DEC-075 q6).
      onShowCollaborators: () => router.push(`/properties/${propertyId}/collaborators`),
    });
  }

  // Consulta prévia ao tocar em inativar (SPEC-010, D16): bloqueada, abre o
  // bloqueio sem a confirmação; livre, a confirmação com os convites a
  // cancelar. Falha da consulta: o padrão do PROP 10.05, e "Tentar novamente"
  // repete a consulta (cenário 4.9; DEC-083 q1).
  async function openInactivation() {
    setCheckingInactivation(true);

    try {
      const impact = await getPropertyInactivationImpact(propertyId, { roles: user?.roles });

      if (impact.blocked) {
        setDialog(blockedDialogFor(impact.details));
        return;
      }

      setDialog(
        inactivationConfirmDialog(record.property.name, confirmInactivation, {
          pendingInvitationsCount: toCount(impact.details?.effects?.pendingInvitationsCount),
        }),
      );
    } catch (error) {
      switch (error?.code) {
        case "PROPERTY_ALREADY_INACTIVE":
          await loadProperty().catch(() => {});
          setNotice({ message: ALREADY_INACTIVE_NOTICE, tone: ALERT_TONES.INFO });
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("inativar"));
          return;
        default:
          setDialog(inactivationUnavailableDialog(openInactivationAgain));
      }
    } finally {
      setCheckingInactivation(false);
    }
  }

  // "Tentar novamente" da consulta prévia: fecha o aviso e consulta de novo.
  function openInactivationAgain() {
    setDialog(null);
    return openInactivation();
  }

  // Só `getProperty` traz `history` (SPEC-012, pesquisa D10): a nova tentativa do
  // bloco e o fim de uma alteração recarregam o detalhe. Sem a permissão, nada é
  // consultado.
  async function reloadHistory() {
    if (!canReadHistory) return;

    setIsHistoryLoading(true);
    // Na falha, o bloco mostra o erro do HIST 12.06.
    await loadProperty().catch(() => {});
    setIsHistoryLoading(false);
  }

  async function confirmInactivation() {
    try {
      const result = await inactivateProperty(propertyId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      reloadHistory();
      // Com convites cancelados, o aviso flutuante do PROP 10.04 e o aviso da
      // tela; sem eles, a conclusão do PROP 05.24 (SPEC-010, D19).
      const cancelledNotice = cancelledInvitationsNotice(
        "Propriedade inativada.",
        result.effects?.cancelledInvitationsCount,
      );

      if (cancelledNotice) {
        setDialog(null);
        setNotice({
          message: "Os detalhes já mostram a nova situação.",
          tone: ALERT_TONES.INFO,
        });
        setFloatingNotice(cancelledNotice);
        return;
      }
      // Conclusão do PROP 05.24 no lugar do aviso curto.
      setDialog(
        inactivatedDialog(result.property?.name ?? record.property.name, {
          onShowProperties: () => router.replace("/properties"),
        }),
      );
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        case "PROPERTY_HAS_LINKED_USERS":
          setDialog(blockedDialogFor(error.details));
          return;
        // PROP 05.25: a situação é recarregada e o aviso fica no detalhe.
        case "PROPERTY_ALREADY_INACTIVE":
          await loadProperty().catch(() => {});
          setDialog(null);
          setNotice({ message: ALREADY_INACTIVE_NOTICE, tone: ALERT_TONES.INFO });
          return;
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        // PROP 05.26: a versão mais nova já foi carregada antes do pop-up.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          await loadProperty().catch(() => {});
          setDialog(INACTIVATION_CONFLICT_DIALOG);
          return;
        case "FORBIDDEN":
          setDialog(forbiddenDialog("inativar"));
          return;
        // PROP 05.28: nada foi alterado; "Tentar novamente" repete o envio.
        default:
          setDialog(inactivationUnavailableDialog(confirmInactivation));
      }
    }
  }

  function openActivation() {
    setActivation({ managers: [], fieldError: null, failure: null });
  }

  // Troca o pop-up da reativação pelo de uma recusa.
  function replaceActivation(nextDialog) {
    setActivation(null);
    setDialog(nextDialog);
  }

  // Seção 5.8 e SPEC-013 (história 3): os responsáveis escolhidos vão em
  // `managers`, com o `ETag` da leitura em `If-Match`. A propriedade volta
  // sempre a `active`.
  async function confirmActivation() {
    // Sem ninguém escolhido, o erro do PROP 13.20, sem enviar.
    if (activation.managers.length === 0) {
      setActivation((current) => ({ ...current, fieldError: ACTIVATION_MANAGERS_EMPTY }));
      return;
    }

    try {
      const result = await activateProperty(
        propertyId,
        { managers: toPropertyManagersInput(activation.managers) },
        { etag: record.etag, roles: user?.roles },
      );

      setRecord(result);
      reloadHistory();
      setActivation(null);
      setFloatingNotice("Propriedade reativada.");
    } catch (error) {
      switch (error?.code) {
        // O pop-up continua aberto, com a lista em destaque.
        case "VALIDATION_ERROR": {
          const managersMessage = getManagersFieldMessage(error.details?.field);
          setActivation((current) => ({
            ...current,
            fieldError: managersMessage,
            failure: managersMessage ? null : "Não foi possível salvar. Tente novamente.",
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
    // PROP 05.13.
    if (loadState === "loading") {
      return <SkeletonList count={3} label="Carregando a propriedade…" />;
    }

    // PROP 05.17.
    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar para propriedades", onPress: () => router.replace("/properties") }}
          description="Ela pode ter sido removida ou o link está errado."
          icon="building"
          title="Propriedade não encontrada"
        />
      );
    }

    // PROP 05.18: propriedade fora do alcance de quem abre.
    if (loadState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
          description="Você não tem acesso a esta propriedade. Se precisar, peça a um administrador."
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
          description="Confira sua internet e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar a propriedade"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <PropertyDetails
        canManage={canUpdate}
        onActivate={openActivation}
        onInactivate={openInactivation}
        onOpenSector={(sector) =>
          router.push(
            propertySectorRoute(propertyId, sector.id, {
              name: record.property.name,
              city: record.property.city,
            }),
          )
        }
        property={record.property}
      />
    );
  }

  // `sections` são as caixas dos PROP 10.01 a 10.03; o resto vai para o `AppModal`.
  const { sections, ...dialogProps } = dialog ?? {};
  const showsEditBar = loadState === "ready" && canUpdate;

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para propriedades"
          onBack={leaveDetails}
          subtitle={
            loadState === "ready" ? "Veja os dados e a equipe desta propriedade." : undefined
          }
          title="Detalhes da propriedade"
          variant="frame"
        />
        {/* A edição do setor volta aqui quando o setor deixou a propriedade
            durante a edição (SPEC-009, casos de borda). */}
        {notice?.tone === ALERT_TONES.INFO ? (
          <InlineAlert title={notice.message} tone={ALERT_TONES.INFO} />
        ) : notice ? (
          <InlineNotice message={notice.message} tone={notice.tone} />
        ) : null}
        {renderContent()}
        {loadState === "ready" && canReadHistory ? (
          <RecentHistory
            entries={record.property.history}
            isLoading={isHistoryLoading}
            onRetry={reloadHistory}
            onShowAll={() =>
              router.push({
                pathname: "/properties/[id]/history",
                params: { id: propertyId, name: record.property.name },
              })
            }
            subject={HISTORY_SUBJECTS.PROPERTY}
          />
        ) : null}
      </ScrollView>

      {/* PROP 05.12: "Editar propriedade" na barra fixa do rodapé. */}
      {showsEditBar ? (
        <View style={styles.actionBar}>
          <Button
            label="Editar propriedade"
            onPress={() => router.push(`/properties/${propertyId}/edit`)}
            size={BUTTON_SIZES.LARGE}
            style={styles.editButton}
            textStyle={styles.editText}
          />
        </View>
      ) : null}

      {/* Um só pop-up: a recusa da reativação troca o conteúdo sem fechar e
          reabrir um Modal nativo, o que no iOS pode engolir o segundo. */}
      <AppModal
        variant="frame"
        {...(activation
          ? activationConfirmDialog({
              onConfirm: confirmActivation,
              propertyName: record?.property?.name,
            })
          : dialogProps)}
        onRequestClose={() => (activation ? setActivation(null) : setDialog(null))}
        visible={Boolean(activation || dialog)}
      >
        {activation ? (
          <>
            {activation.failure ? <InlineNotice message={activation.failure} /> : null}
            {/* Um ou mais responsáveis, com o principal (PROP 13.18 a 13.23). */}
            <PropertyManagersField
              emptyHint={ACTIVATION_MANAGERS_HINT}
              showPrimaryHint={false}
              error={activation.fieldError ?? undefined}
              managers={activation.managers}
              onChange={(managers) =>
                setActivation((current) => ({ ...current, managers, fieldError: null }))
              }
              onSearch={searchManagers}
              variant="frame"
            />
          </>
        ) : sections ? (
          <ImpactSections sections={sections} />
        ) : null}
      </AppModal>
      <LoadingOverlay accessibilityLabel="Verificando a inativação" visible={checkingInactivation} />
      <FloatingNotice message={floatingNotice} onHide={hideFloatingNotice} />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // PROP 05.12: barra branca com borda e sombra para cima. A área segura de
  // baixo fica com o layout de Propriedades.
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  editButton: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    borderRadius: 12,
  },
  editText: { ...typography.h6, ...fontVariants.inter.semiBold },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    gap: 16,
  },
});
