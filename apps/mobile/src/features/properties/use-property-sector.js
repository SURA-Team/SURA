import { useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { getPropertySector } from "@/services/property-sectors/property-sectors-service";

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Setor da propriedade da rota (`/properties/[id]/sectors/[sectorId]`), relido
 * a cada foco: ao voltar da edição, o detalhe mostra o que foi salvo.
 *
 * Devolve `{ propertyId, sectorId, data, setData, loadState, reload }`, com
 * `loadState` em "loading", "ready", "not-found" ou "error".
 */
export default function usePropertySector() {
  const params = useLocalSearchParams();
  const propertyId = firstParam(params.id);
  const sectorId = firstParam(params.sectorId);
  const [data, setData] = useState(null);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);

  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      // Nova tentativa depois de uma falha: volta ao carregando.
      if (reloadKey > 0) setLoadState("loading");

      getPropertySector(propertyId, sectorId)
        .then((nextData) => {
          if (!isMounted) return;
          setData(nextData);
          setLoadState("ready");
        })
        .catch((error) => {
          if (!isMounted) return;
          setLoadState(error?.status === 404 ? "not-found" : "error");
        });

      return () => {
        isMounted = false;
      };
    }, [propertyId, reloadKey, sectorId]),
  );

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { propertyId, sectorId, data, setData, loadState, reload };
}

/** Pop-up do arquivo gerado, como o relatório da lista de setores. */
export function exportedDialog(report) {
  return {
    iconName: "confirmed",
    title: "Arquivo gerado",
    description: `${report.fileName} foi gerado com ${report.totalItems} ${report.totalItems === 1 ? "linha" : "linhas"}.`,
    primaryAction: { label: "Entendi" },
  };
}

/** Falha ao gerar o arquivo da exportação. */
export function exportFailedDialog() {
  return {
    iconName: "error",
    title: "Não foi possível exportar",
    description: "Não foi possível gerar o arquivo. Tente novamente.",
    primaryAction: { label: "Entendi" },
  };
}
