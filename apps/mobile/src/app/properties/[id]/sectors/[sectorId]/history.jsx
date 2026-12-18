import { useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import HistoryScreen from "@/features/history/components/HistoryScreen";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useAuth from "@/hooks/useAuth";
import {
  exportPropertySectorHistory,
  listPropertySectorHistory,
} from "@/services/history/history-service";
import { getProperty } from "@/services/properties/properties-service";
import { getPropertySector } from "@/services/property-sectors/property-sectors-service";

/**
 * "do setor Recepção na propriedade Hotel Batel — Curitiba": os nomes vêm depois de
 * "setor" e de "propriedade", como no detalhe, porque o artigo do frame muda com o
 * nome.
 */
function headingOf(sectorName, propertyName, propertyCity) {
  if (!sectorName || !propertyName) return null;
  return `do setor ${sectorName} na propriedade ${[propertyName, propertyCity].filter(Boolean).join(" — ")}`;
}

/**
 * Histórico do setor na propriedade (PROP 09.30 a 09.41; SPEC-012, história 2,
 * cenário 2.6): os itens do setor e as trocas de responsáveis daquela propriedade,
 * com a exportação em CSV pelos mesmos filtros.
 */
export default function PropertySectorHistoryScreen() {
  const {
    id: propertyId,
    sectorId,
    propertyName,
    propertyCity,
    sectorName,
  } = useLocalSearchParams();
  const roles = useAuth().user?.roles;

  const load = useCallback(
    (query) => listPropertySectorHistory(propertyId, sectorId, query, { roles }),
    [propertyId, roles, sectorId],
  );
  const exportFile = useCallback(
    (filters) => exportPropertySectorHistory(propertyId, sectorId, filters, { roles }),
    [propertyId, roles, sectorId],
  );
  const loadHeading = useCallback(async () => {
    const [{ property }, { sector }] = await Promise.all([
      getProperty(propertyId),
      getPropertySector(propertyId, sectorId),
    ]);
    return headingOf(sector?.name, property?.name, property?.city);
  }, [propertyId, sectorId]);

  return (
    <HistoryScreen
      backPath={`/properties/${propertyId}/sectors/${sectorId}`}
      exportFile={exportFile}
      heading={headingOf(sectorName, propertyName, propertyCity)}
      load={load}
      loadHeading={loadHeading}
      notFoundPath={`/properties/${propertyId}`}
      permissionTarget={{ propertyId }}
      subject={HISTORY_SUBJECTS.PROPERTY_SECTOR}
    />
  );
}
