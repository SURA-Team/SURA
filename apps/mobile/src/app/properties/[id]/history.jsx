import { useLocalSearchParams } from "expo-router";
import { useCallback } from "react";
import HistoryScreen from "@/features/history/components/HistoryScreen";
import { HISTORY_SUBJECTS } from "@/features/history/history-presentation";
import useAuth from "@/hooks/useAuth";
import { listPropertyHistory } from "@/services/history/history-service";
import { getProperty } from "@/services/properties/properties-service";

/** Histórico completo da propriedade (HIST 12.08; SPEC-012, história 2). */
export default function PropertyHistoryScreen() {
  const { id: propertyId, name } = useLocalSearchParams();
  const roles = useAuth().user?.roles;

  const load = useCallback(
    (query) => listPropertyHistory(propertyId, query, { roles }),
    [propertyId, roles],
  );
  const loadHeading = useCallback(async () => {
    const { property } = await getProperty(propertyId);
    return property?.name ? `de ${property.name}` : null;
  }, [propertyId]);

  return (
    <HistoryScreen
      backPath={`/properties/${propertyId}`}
      heading={name ? `de ${name}` : null}
      load={load}
      loadHeading={loadHeading}
      notFoundPath="/properties"
      permissionTarget={{ propertyId }}
      subject={HISTORY_SUBJECTS.PROPERTY}
    />
  );
}
