import { useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import LinkAddList, { ADD_LIST_PAGE_SIZE } from "@/features/links/components/LinkAddList";
import { HANDOFF_KINDS } from "@/features/links/item-handoff";
import { canCreateJobTitle } from "@/features/links/link-permissions";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { listJobTitles } from "@/services/job-titles/job-titles-service";
import { PERMISSIONS } from "@/services/permissions/permissions-service";

/**
 * Vínculos → Setores → cargos do setor → "+ Adicionar cargo": lista completa
 * dos cargos ativos do catálogo (VINC 16 e 16.1; DEC-045; D15 da pesquisa da
 * SPEC-008). Os cargos escolhidos voltam marcados à seleção, sem gravar.
 * "+ Cadastrar novo cargo" exige as permissões do cadastro de cargo (D13).
 */
export default function LinkAddJobTitlesScreen() {
  const params = useLocalSearchParams();
  const sectorId = Array.isArray(params.sectorId) ? params.sectorId[0] : params.sectorId;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
    sessionPermissions,
    serviceContext,
  } = useLinkPermissionsState();
  const { roles } = serviceContext;

  // Sem `status`, só os cargos ativos (FR-002 da SPEC-008).
  const fetchActiveJobTitles = useCallback(
    (page, search) =>
      listJobTitles(
        { page, pageSize: ADD_LIST_PAGE_SIZE, search, sortOrder: "asc" },
        { roles },
      ),
    [roles],
  );

  return (
    <LinkAddList
      access="a edição dos cargos do setor"
      canAccess={
        permissions.includes(PERMISSIONS.JOB_TITLES_READ) &&
        permissions.includes(PERMISSIONS.SECTOR_JOB_TITLES_UPDATE)
      }
      canCreate={canCreateJobTitle(sessionPermissions)}
      createPath="/job-titles/new"
      createdKind={HANDOFF_KINDS.CREATED_JOB_TITLE}
      entity="os cargos"
      fallback={sectorId ? `/links/sectors/${sectorId}` : "/links/sectors"}
      fetchPage={fetchActiveJobTitles}
      itemLabels={["cargo", "cargos"]}
      noun="cargo"
      onReloadPermissions={reloadPermissions}
      permissionsFailed={permissionsFailed}
      permissionsLoaded={permissionsLoaded}
      pickedKind={HANDOFF_KINDS.JOB_TITLES_TO_ADD}
      sectionDescription="Os cargos que já estão no setor aparecem marcados."
      sectionTitle="Todos os cargos"
      subtitle={(context) =>
        context.name
          ? `Escolha cargos já cadastrados para vincular ao setor ${context.name}.`
          : "Escolha cargos já cadastrados para vincular ao setor."
      }
      title="Adicionar cargo"
    />
  );
}
