import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
import { cancelledInvitationsNotice, toCount } from "@/features/impact/impact-messages";
import RecentHistory from "@/features/history/components/RecentHistory";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useRecentHistory from "@/features/history/use-recent-history";
import SectorDetails from "@/features/sectors/components/SectorDetails";
import SectorUnitsCard from "@/features/sectors/components/SectorUnitsCard";
import SectorInactivationContent from "@/features/sectors/components/SectorInactivationContent";
import {
  SECTOR_ALREADY_ACTIVE_DIALOG,
  SECTOR_ALREADY_INACTIVE_DIALOG,
  SECTOR_INACTIVATION_CONFLICT_DIALOG,
  SECTOR_INACTIVATION_FORBIDDEN_DIALOG,
  sectorActivationConfirmDialog,
  sectorChangesDialog,
  sectorConflictDialog,
  sectorForbiddenDialog,
  sectorInactivationBlockedDialog,
  sectorInactivationConfirmDialog,
  sectorInactivationUnavailableDialog,
} from "@/features/sectors/sector-dialogs";
import {
  describeSectorVersionChanges,
  propertyTypesOfPresence,
} from "@/features/sectors/sector-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { listSectorHistory } from "@/services/history/history-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listProperties } from "@/services/properties/properties-service";
import {
  activateSector,
  getSector,
  getSectorInactivationImpact,
  getSectorJobTitles,
  inactivateSector,
} from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// SET 06.41: sem internet, a tela continua com os últimos dados carregados.
export const SECTOR_OFFLINE_BANNER =
  "Sem internet. Você está vendo os últimos dados carregados. Editar e inativar voltam quando a internet voltar.";

// O máximo de `pageSize` no contrato.
const PROPERTIES_PAGE_SIZE = 100;

/** Estado da tela para uma falha ao carregar o setor. */
function loadStateForError(error) {
  if (error?.code === "SECTOR_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
  if (error?.code === "NETWORK_ERROR") return "offline";
  return "error";
}

/** Todas as páginas de um tipo, para a lista não parar nas primeiras 100. */
async function listAllPropertiesOfType(type) {
  const first = await listProperties({ pageSize: PROPERTIES_PAGE_SIZE, filters: { type } });
  const totalPages = first.pagination?.totalPages ?? 1;
  const rest = await Promise.all(
    Array.from({ length: totalPages - 1 }, (_, index) =>
      listProperties({ page: index + 2, pageSize: PROPERTIES_PAGE_SIZE, filters: { type } }),
    ),
  );

  return [first, ...rest].flatMap((page) => page.items);
}

/**
 * Propriedades ativas dos tipos da presença: o contrato manda obtê-las por
 * `listProperties` com o filtro `type` (`getSector`, ADR-017).
 */
async function listPropertiesOfPresence(presence) {
  const lists = await Promise.all(propertyTypesOfPresence(presence).map(listAllPropertiesOfType));

  return lists
    .flat()
    .sort((a, b) => a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }));
}

/**
 * Detalhe do setor, inativação e reativação (SET 06.32 a 06.48; SPEC-006,
 * história 3). "Editar setor" fica na barra fixa do rodapé (SET 06.32).
 */
export default function SectorDetailsScreen() {
  const { id } = useLocalSearchParams();
  const sectorId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const { permissions, can, isLoaded: permissionsLoaded } = useUserPermissionsState();
  const canUpdate = permissions.includes(PERMISSIONS.SECTORS_UPDATE);
  const canReadProperties = permissions.includes(PERMISSIONS.PROPERTIES_READ);
  // O setor vale para todas as propriedades do tipo: a permissão com escopo não
  // basta (SPEC-012, pesquisa D12). Sem ela, o bloco não aparece (HIST 12.07).
  const canReadHistory = can(PERMISSIONS.HISTORY_READ, {});
  const roles = user?.roles;
  const listHistory = useCallback(
    (query) => listSectorHistory(sectorId, query, { roles }),
    [roles, sectorId],
  );
  const recentHistory = useRecentHistory(listHistory, canReadHistory);
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [properties, setProperties] = useState({ state: "loading", items: [] });
  const [jobTitles, setJobTitles] = useState({ state: "loading", items: [] });
  const [dialog, setDialog] = useState(null);
  // Consulta prévia da inativação em andamento (SET 10.01 a 10.03).
  const [checkingInactivation, setCheckingInactivation] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  // Id do setor já carregado: sem internet, ele continua à vista (SET 06.41).
  const loadedSectorIdRef = useRef(null);
  const [floatingNotice, setFloatingNotice] = useState(null);
  const hideFloatingNotice = useCallback(() => setFloatingNotice(null), []);

  // Outro setor na mesma tela: nada do anterior continua à vista.
  const [shownSectorId, setShownSectorId] = useState(sectorId);
  if (shownSectorId !== sectorId) {
    setShownSectorId(sectorId);
    setRecord(null);
    setIsOffline(false);
    setLoadState("loading");
  }

  const leaveDetails = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/sectors");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leaveDetails();
      return true;
    }, [leaveDetails]),
  );

  // Recarrega a cada foco: ao voltar da edição, mostra o que foi salvo.
  // "Tentar novamente" chama o mesmo carregamento.
  const loadDetails = useCallback(() => {
    let isMounted = true;

    getSector(sectorId)
      .then((nextRecord) => {
        if (!isMounted) return;
        loadedSectorIdRef.current = sectorId;
        setRecord(nextRecord);
        setIsOffline(false);
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted) return;
        if (error?.code === "NETWORK_ERROR" && loadedSectorIdRef.current === sectorId) {
          setIsOffline(true);
          setLoadState("ready");
          return;
        }
        setLoadState(loadStateForError(error));
      });

    return () => {
      isMounted = false;
    };
  }, [sectorId]);

  useFocusEffect(loadDetails);

  // Cargos da lista do setor (D14). Vêm de outra consulta: a falha dela não
  // derruba a tela.
  const loadJobTitles = useCallback(() => {
    let isMounted = true;

    getSectorJobTitles(sectorId)
      .then((result) => {
        if (isMounted) setJobTitles({ state: "ready", items: result.jobTitles });
      })
      .catch(() => {
        if (isMounted) setJobTitles({ state: "unavailable", items: [] });
      });

    return () => {
      isMounted = false;
    };
  }, [sectorId]);

  useFocusEffect(loadJobTitles);

  // As propriedades vêm de outra consulta: a falha dela não derruba a tela.
  const sector = record?.sector;
  const hasSector = Boolean(sector);
  // Só a presença muda as propriedades do setor.
  const presenceKey = (sector?.presence ?? []).join(",");

  useFocusEffect(
    useCallback(() => {
      if (!hasSector || !permissionsLoaded) return undefined;

      if (!canReadProperties) {
        setProperties({ state: "forbidden", items: [] });
        return undefined;
      }

      let isMounted = true;
      setProperties((current) => ({ ...current, state: "loading" }));

      listPropertiesOfPresence(presenceKey ? presenceKey.split(",") : [])
        .then((items) => {
          if (isMounted) setProperties({ state: "ready", items });
        })
        .catch((error) => {
          if (!isMounted) return;
          setProperties({
            state: error?.code === "FORBIDDEN" ? "forbidden" : "unavailable",
            items: [],
          });
        });

      return () => {
        isMounted = false;
      };
    }, [canReadProperties, hasSector, permissionsLoaded, presenceKey]),
  );

  const reloadSector = useCallback(
    () =>
      getSector(sectorId).then((nextRecord) => {
        setRecord(nextRecord);
        return nextRecord;
      }),
    [sectorId],
  );

  // SET 10.03: "Ver colaboradores" abre a lista de usuários filtrada pelo setor
  // (D15), e "Abrir Vínculos → Propriedades" leva ao que desfaz o bloqueio.
  function blockedDialogFor(details) {
    return sectorInactivationBlockedDialog(sector.name, details, {
      onShowCollaborators: () => router.push({ pathname: "/users", params: { sectorId } }),
      onOpenLinks: () => router.push("/links/properties"),
    });
  }

  // Consulta prévia ao tocar em inativar (SPEC-010, D16): bloqueado, abre o
  // bloqueio sem a confirmação; livre, a confirmação com os convites a
  // cancelar. Falha da consulta: o padrão do SET 10.05, e "Tentar novamente"
  // repete a consulta (cenário 4.9; DEC-083 q1).
  async function openInactivation() {
    setCheckingInactivation(true);

    try {
      const impact = await getSectorInactivationImpact(sectorId, { roles: user?.roles });

      if (impact.blocked) {
        setDialog(blockedDialogFor(impact.details));
        return;
      }

      setDialog(
        sectorInactivationConfirmDialog(sector.name, confirmInactivation, {
          pendingInvitationsCount: toCount(impact.details?.effects?.pendingInvitationsCount),
        }),
      );
    } catch (error) {
      switch (error?.code) {
        case "SECTOR_ALREADY_INACTIVE":
          await reloadSector().catch(() => {});
          setDialog(SECTOR_ALREADY_INACTIVE_DIALOG);
          return;
        case "FORBIDDEN":
          setDialog(SECTOR_INACTIVATION_FORBIDDEN_DIALOG);
          return;
        // Sem conexão: nada mudou e a tela não recarrega (D11; SET 06.41).
        case "NETWORK_ERROR":
          setIsOffline(true);
          return;
        default:
          setDialog(sectorInactivationUnavailableDialog(openInactivationAgain));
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

  async function confirmInactivation() {
    // SET 06.43: o pop-up fica à vista durante o envio, com "Inativando…" no botão.
    setDialog((current) =>
      current
        ? {
            ...current,
            title: `Inativando ${sector.name}…`,
            description: "Aguarde. Não feche esta tela.",
          }
        : current,
    );

    try {
      const result = await inactivateSector(sectorId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      setDialog(null);
      // SET 06.48 e 10.04: os cargos saíram da lista do setor; o aviso traz a
      // quantidade de convites cancelados, quando houve (SPEC-010, D19).
      loadJobTitles();
      setFloatingNotice(
        cancelledInvitationsNotice("Setor inativado.", result.effects?.cancelledInvitationsCount) ??
          "Setor inativado.",
      );
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        // SET 06.44: bloqueado pelo vínculo com tipo de propriedade (D15).
        case "SECTOR_HAS_LINKED_USERS":
          setDialog(blockedDialogFor(error.details));
          return;
        case "SECTOR_ALREADY_INACTIVE":
          await reloadSector().catch(() => {});
          setDialog(SECTOR_ALREADY_INACTIVE_DIALOG);
          return;
        // SET 06.46: a versão atual já foi carregada antes do pop-up. 428
        // chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          await reloadSector().catch(() => {});
          setDialog(SECTOR_INACTIVATION_CONFLICT_DIALOG);
          return;
        case "FORBIDDEN":
          setDialog(SECTOR_INACTIVATION_FORBIDDEN_DIALOG);
          return;
        // Sem conexão: nada mudou e a tela não recarrega (D11; SET 06.41).
        case "NETWORK_ERROR":
          setDialog(null);
          setIsOffline(true);
          return;
        // SET 06.45: 503 ou outra falha; nada foi alterado, e a tela recarrega
        // a situação (D15). "Tentar novamente" repete o envio.
        default:
          await reloadSector().catch(() => {});
          setDialog(sectorInactivationUnavailableDialog(confirmInactivation));
      }
    }
  }

  // Seção 6.7: com o `ETag` da leitura em `If-Match`, como a inativação.
  async function confirmActivation() {
    try {
      const result = await activateSector(sectorId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      setDialog(null);
      setFloatingNotice("Setor reativado.");
    } catch (error) {
      switch (error?.code) {
        case "SECTOR_ALREADY_ACTIVE":
          await reloadSector().catch(() => {});
          setDialog(SECTOR_ALREADY_ACTIVE_DIALOG);
          return;
        case "SECTOR_NOT_FOUND":
          setDialog(null);
          setLoadState("not-found");
          return;
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED": {
          const before = record.sector;
          const latest = await reloadSector().catch(() => null);
          setDialog(
            sectorConflictDialog({
              onShowChanges: () =>
                setDialog(sectorChangesDialog(describeSectorVersionChanges(before, latest?.sector))),
            }),
          );
          return;
        }
        case "FORBIDDEN":
          setDialog(sectorForbiddenDialog("reativar"));
          return;
        case "NETWORK_ERROR":
          setDialog(null);
          setIsOffline(true);
          return;
        default:
          setDialog({
            iconName: "x-circle",
            title: "Não foi possível reativar",
            description: "Não foi possível salvar. Tente novamente.",
            primaryAction: { label: "Entendi" },
          });
      }
    }
  }

  function retryLoad() {
    if (loadedSectorIdRef.current !== sectorId) setLoadState("loading");
    loadDetails();
    loadJobTitles();
  }

  function renderContent() {
    if (loadState === "loading") {
      return <SkeletonList count={3} label="Carregando o setor…" />;
    }

    if (loadState === "not-found") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.replace("/sectors") }}
          description="Ele pode ter sido removido ou o link está errado."
          icon="search"
          title="Setor não encontrado"
        />
      );
    }

    if (loadState === "forbidden") {
      return (
        <StateCard
          action={{ label: "Voltar à lista", onPress: () => router.replace("/sectors") }}
          description="Fale com um administrador para liberar a visualização de setores."
          icon="lock"
          title="Você não tem acesso a esta área"
        />
      );
    }

    if (loadState === "offline") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          description="Verifique a internet e tente novamente."
          icon="wifi-off"
          title="Sem conexão"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    if (loadState === "error") {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: retryLoad }}
          description="Confira sua internet e tente novamente."
          icon="alert-triangle"
          title="Não foi possível carregar o setor"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <SectorDetails
        actionsDisabled={isOffline}
        canManage={canUpdate}
        jobTitles={jobTitles}
        onActivate={() => {
          setDialog(sectorActivationConfirmDialog(confirmActivation));
        }}
        onInactivate={openInactivation}
        onOpenJobTitle={(jobTitle) => router.push(`/job-titles/${jobTitle.id}`)}
        onOpenProperty={(property) => router.push(`/properties/${property.id}`)}
        properties={properties}
        sector={sector}
        units={<SectorUnitsCard roles={roles} sectorId={sectorId} sectorName={sector.name} />}
      />
    );
  }

  // `sections` e `blockingTypes` são o conteúdo dos SET 10.01 a 10.03; o resto
  // vai para o `AppModal`.
  const { sections, blockingTypes, ...dialogProps } = dialog ?? {};
  const showsEditBar = loadState === "ready" && canUpdate;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para setores"
          onBack={leaveDetails}
          title="Detalhes do setor"
          variant="frame"
        />
        {isOffline && loadState === "ready" ? (
          <View accessibilityLiveRegion="polite" style={styles.offlineBanner}>
            <Icon color={colors.text.onBrand} name="wifi-off" size={18} />
            <View style={styles.offlineContent}>
              <Text style={styles.offlineText}>{SECTOR_OFFLINE_BANNER}</Text>
              <Pressable accessibilityRole="button" hitSlop={8} onPress={retryLoad}>
                <Text style={styles.offlineAction}>Tentar novamente</Text>
              </Pressable>
            </View>
          </View>
        ) : null}
        {renderContent()}
        {loadState === "ready" && canReadHistory ? (
          <RecentHistory
            entries={recentHistory.entries}
            isLoading={recentHistory.isLoading}
            onRetry={recentHistory.retry}
            onShowAll={() =>
              router.push({
                pathname: "/sectors/[id]/history",
                params: { id: sectorId, name: sector?.name },
              })
            }
            subject={HISTORY_SUBJECTS.SECTOR}
          />
        ) : null}
      </KeyboardAwareScrollView>

      {/* SET 06.32: "Editar setor" na barra fixa do rodapé. Sem internet, desabilitado,
          como diz a faixa do SET 06.41 (DEC-116 q1). */}
      {showsEditBar ? (
        <View style={styles.actionBar}>
          <Button
            disabled={isOffline}
            label="Editar setor"
            onPress={() => router.push(`/sectors/${sectorId}/edit`)}
            size={BUTTON_SIZES.LARGE}
            style={styles.editButton}
            textStyle={styles.editText}
          />
        </View>
      ) : null}

      <AppModal
        variant="frame"
        {...dialogProps}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      >
        {sections?.length ? <SectorInactivationContent sections={sections} /> : null}
        {blockingTypes?.length ? <SectorInactivationContent blockingTypes={blockingTypes} /> : null}
      </AppModal>
      <LoadingOverlay accessibilityLabel="Verificando a inativação" visible={checkingInactivation} />
      {/* SET 06.48: o aviso fica acima da barra de ação fixa. */}
      <FloatingNotice
        message={floatingNotice}
        onHide={hideFloatingNotice}
        style={showsEditBar ? styles.floatingAboveBar : undefined}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  // SET 06.32: barra branca com borda e sombra para cima, como no detalhe da
  // propriedade (PROP 05.12).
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
  // Barra de 73 (12 + 48 + 12 + borda) mais 12 de folga.
  floatingAboveBar: { bottom: 85 },
  // SET 06.41: faixa escura com o ícone, o texto e "Tentar novamente".
  offlineBanner: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.grey[600],
  },
  offlineContent: { flex: 1, gap: 6 },
  offlineText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  offlineAction: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.text.onBrand,
  },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 11,
    gap: 16,
  },
});
