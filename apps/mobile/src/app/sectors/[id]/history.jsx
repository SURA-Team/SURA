import { useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import HistoryScreen from "@/features/history/components/HistoryScreen";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useAuth from "@/hooks/useAuth";
import { listSectorHistory } from "@/services/history/history-service";
import { getSector } from "@/services/sectors/sectors-service";

/**
 * Histórico completo do setor (HIST 12.09; SPEC-012, história 2). O setor vale para
 * todas as propriedades do tipo: a permissão com escopo não basta (pesquisa D12).
 */
export default function SectorHistoryScreen() {
  const { id: sectorId, name } = useLocalSearchParams();
  const roles = useAuth().user?.roles;

  const load = useCallback(
    (query) => listSectorHistory(sectorId, query, { roles }),
    [roles, sectorId],
  );
  const loadHeading = useCallback(async () => {
    const { sector } = await getSector(sectorId);
    return sector?.name ? `de ${sector.name}` : null;
  }, [sectorId]);

  return (
    <HistoryScreen
      backPath={`/sectors/${sectorId}`}
      heading={name ? `de ${name}` : null}
      load={load}
      loadHeading={loadHeading}
      notFoundPath="/sectors"
      permissionTarget={{}}
      subject={HISTORY_SUBJECTS.SECTOR}
    />
  );
}
