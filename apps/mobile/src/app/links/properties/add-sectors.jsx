import { useLocalSearchParams } from "expo-router";
import LinkAddList, { ADD_LIST_PAGE_SIZE } from "@/features/links/components/LinkAddList";
import { HANDOFF_KINDS } from "@/features/links/item-handoff";
import { getPropertyTypeLinkLabel } from "@/features/links/link-messages";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listSectors } from "@/services/sectors/sectors-service";

// Sem `status`, só os setores ativos (FR-002 da SPEC-008).
function fetchActiveSectors(page, search) {
  return listSectors({ page, pageSize: ADD_LIST_PAGE_SIZE, search, sortOrder: "asc" });
}

/**
 * Vínculos → Propriedades → setores do tipo → "+ Adicionar setor": lista
 * completa dos setores ativos (VINC 15; DEC-045; D15 da pesquisa da SPEC-008).
 * Os setores escolhidos voltam marcados à seleção, sem gravar.
 */
export default function LinkAddSectorsScreen() {
  const params = useLocalSearchParams();
  const type = Array.isArray(params.type) ? params.type[0] : params.type;
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const typeLabel = getPropertyTypeLinkLabel(type);

  return (
    <LinkAddList
      access="a edição dos setores do tipo"
      canAccess={
        permissions.includes(PERMISSIONS.SECTORS_READ) &&
        permissions.includes(PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE)
      }
      canCreate={permissions.includes(PERMISSIONS.SECTORS_CREATE)}
      createPath="/sectors/new"
      createdKind={HANDOFF_KINDS.CREATED_SECTOR}
      entity="os setores"
      fallback={type ? `/links/properties/${type}` : "/links/properties"}
      fetchPage={fetchActiveSectors}
      itemLabels={["setor", "setores"]}
      noun="setor"
      onReloadPermissions={reloadPermissions}
      permissionsFailed={permissionsFailed}
      permissionsLoaded={permissionsLoaded}
      pickedKind={HANDOFF_KINDS.SECTORS_TO_ADD}
      sectionDescription="Os setores que já estão no tipo aparecem marcados."
      sectionTitle="Todos os setores"
      subtitle={() => `Escolha setores já cadastrados para o tipo ${typeLabel}.`}
      title="Adicionar setor"
    />
  );
}
