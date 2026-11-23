import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import SectorDetails from "@/features/sectors/components/SectorDetails";
import {
  SECTOR_ALREADY_ACTIVE_DIALOG,
  SECTOR_ALREADY_INACTIVE_DIALOG,
  SECTOR_INACTIVATION_BLOCKED_DIALOG,
  sectorChangesDialog,
  sectorConflictDialog,
  sectorActivationConfirmDialog,
  sectorForbiddenDialog,
  sectorInactivationConfirmDialog,
} from "@/features/sectors/sector-dialogs";
import { describeSectorChanges } from "@/features/sectors/sector-form-model";
import { propertyTypesOfPresence } from "@/features/sectors/sector-presentation";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listProperties } from "@/services/properties/properties-service";
import {
  activateSector,
  getSector,
  getSectorJobTitles,
  inactivateSector,
} from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

// O máximo de `pageSize` no contrato.
const PROPERTIES_PAGE_SIZE = 100;

/** Estado da tela para uma falha ao carregar o setor. */
function loadStateForError(error) {
  if (error?.code === "SECTOR_NOT_FOUND") return "not-found";
  if (error?.code === "FORBIDDEN") return "forbidden";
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
 * Detalhe do setor e inativação (TASK-ORG-013; SET 03, 03.1, 03.2 e 03.3).
 */
export default function SectorDetailsScreen() {
  const { id } = useLocalSearchParams();
  const sectorId = Array.isArray(id) ? id[0] : id;
  const { user } = useAuth();
  const { permissions, isLoaded: permissionsLoaded } = useUserPermissionsState();
  const canUpdate = permissions.includes(PERMISSIONS.SECTORS_UPDATE);
  const canReadProperties = permissions.includes(PERMISSIONS.PROPERTIES_READ);
  const [record, setRecord] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [properties, setProperties] = useState({ state: "loading", items: [] });
  const [jobTitles, setJobTitles] = useState({ state: "loading", items: [] });
  const [dialog, setDialog] = useState(null);
  const [notice, setNotice] = useState(null);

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
  }, [sectorId]);

  useFocusEffect(loadDetails);

  // Cargos do setor, só para leitura (SET 03.3). Vêm de outra consulta: a
  // falha dela não derruba a tela.
  useFocusEffect(
    useCallback(() => {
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
    }, [sectorId]),
  );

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

  async function confirmInactivation() {
    try {
      const result = await inactivateSector(sectorId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      setDialog(null);
      setNotice("Setor inativado.");
    } catch (error) {
      // Cada recusa vira o seu pop-up; o `AppModal` fecha o de confirmação.
      switch (error?.code) {
        case "SECTOR_HAS_LINKED_USERS":
          setDialog(SECTOR_INACTIVATION_BLOCKED_DIALOG);
          return;
        case "SECTOR_ALREADY_INACTIVE":
          await reloadSector().catch(() => {});
          setDialog(SECTOR_ALREADY_INACTIVE_DIALOG);
          return;
        // 428 chega quando a leitura não trouxe `ETag` (ADR-017): recarregar
        // também resolve.
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED": {
          const before = record.sector;
          const latest = await reloadSector().catch(() => null);
          setDialog(
            sectorConflictDialog({
              onShowChanges: () =>
                setDialog(sectorChangesDialog(describeSectorChanges(before, latest?.sector))),
            }),
          );
          return;
        }
        case "FORBIDDEN":
          setDialog(sectorForbiddenDialog("inativar"));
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

  // Seção 6.7: com o `ETag` da leitura em `If-Match`, como a inativação.
  async function confirmActivation() {
    try {
      const result = await activateSector(sectorId, {
        etag: record.etag,
        roles: user?.roles,
      });

      setRecord(result);
      setDialog(null);
      setNotice("Setor reativado.");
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
                setDialog(sectorChangesDialog(describeSectorChanges(before, latest?.sector))),
            }),
          );
          return;
        }
        case "FORBIDDEN":
          setDialog(sectorForbiddenDialog("reativar"));
          return;
        default:
          setDialog({
            iconName: "error",
            title: "Não foi possível reativar",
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
          action={{ label: "Voltar à lista", onPress: () => router.replace("/sectors") }}
          description="Não encontramos este registro. Volte à lista e tente de novo."
          icon="sector"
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

    if (loadState === "error") {
      return (
        <StateCard
          action={{
            label: "Tentar novamente",
            onPress: () => {
              setLoadState("loading");
              loadDetails();
            },
          }}
          description="Verifique sua conexão e tente novamente."
          icon="alert-circle"
          title="Não foi possível carregar o setor"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }

    return (
      <SectorDetails
        canManage={canUpdate}
        jobTitles={jobTitles}
        onEdit={() => router.push(`/sectors/${sectorId}/edit`)}
        onActivate={() => setDialog(sectorActivationConfirmDialog(confirmActivation))}
        onInactivate={() => setDialog(sectorInactivationConfirmDialog(confirmInactivation))}
        onOpenProperty={(property) => router.push(`/properties/${property.id}`)}
        properties={properties}
        sector={sector}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para setores"
          onBack={leaveDetails}
          subtitle="Consulte as informações do setor e onde ele está ativo."
          title="Detalhes do setor"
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
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
});
