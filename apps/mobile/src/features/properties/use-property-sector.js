import { useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { getProperty } from "@/services/properties/properties-service";
import { getPropertySector } from "@/services/property-sectors/property-sectors-service";

/** Colaboradores mostrados no detalhe; o resto fica em "Ver todos" (FR-012). */
export const SECTOR_DETAIL_COLLABORATORS = 5;

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Estado da tela para uma falha ao carregar o setor na propriedade (SPEC-009,
 * pesquisa D9): 404 de setor ou de propriedade, 403 (ADR-019), 503, sem
 * conexão (`status` 0) e os demais erros.
 */
export function loadStateForSectorError(error) {
  if (error?.status === 404) return "not-found";
  if (error?.code === "FORBIDDEN" || error?.status === 403) return "forbidden";
  if (error?.status === 0) return "offline";
  if (error?.code === "SERVICE_UNAVAILABLE" || error?.status === 503) return "unavailable";
  return "error";
}

/**
 * Nome da propriedade para o título: o detalhe da propriedade o passa na rota
 * (`propertyName`); quem chega direto, sem ele, lê a propriedade. Sem resposta,
 * a tela segue sem o nome.
 */
async function loadPropertyName(propertyId, fromRoute) {
  if (fromRoute) return fromRoute;

  try {
    const { property } = await getProperty(propertyId);
    return property?.name ?? null;
  } catch {
    return null;
  }
}

/**
 * Setor da propriedade da rota (`/properties/[id]/sectors/[sectorId]`), relido
 * a cada foco: ao voltar da edição, o detalhe mostra o que foi salvo.
 *
 * Devolve `{ propertyId, sectorId, propertyName, data, setData, loadState,
 * reload }`, com `loadState` em "loading", "ready", "not-found", "forbidden",
 * "unavailable", "offline" ou "error". `data` é o `PropertySectorDetail` do
 * contrato, com o `etag` da lista de responsáveis.
 */
export default function usePropertySector() {
  const params = useLocalSearchParams();
  const propertyId = firstParam(params.id);
  const sectorId = firstParam(params.sectorId);
  const routePropertyName = firstParam(params.propertyName);
  const [data, setData] = useState(null);
  const [propertyName, setPropertyName] = useState(routePropertyName ?? null);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);

  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      // Nova tentativa depois de uma falha: volta ao carregando.
      if (reloadKey > 0) setLoadState("loading");

      Promise.all([
        getPropertySector(propertyId, sectorId),
        loadPropertyName(propertyId, routePropertyName),
      ])
        .then(([nextData, nextPropertyName]) => {
          if (!isMounted) return;
          setData(nextData);
          setPropertyName(nextPropertyName);
          setLoadState("ready");
        })
        .catch((error) => {
          if (!isMounted) return;
          setLoadState(loadStateForSectorError(error));
        });

      return () => {
        isMounted = false;
      };
    }, [propertyId, reloadKey, routePropertyName, sectorId]),
  );

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { propertyId, sectorId, propertyName, data, setData, loadState, reload };
}

/** Rota do setor na propriedade, com o nome da propriedade para o título. */
export function propertySectorRoute(propertyId, sectorId, propertyName, screen = "") {
  const path = `/properties/${propertyId}/sectors/${sectorId}${screen ? `/${screen}` : ""}`;
  return propertyName ? `${path}?propertyName=${encodeURIComponent(propertyName)}` : path;
}

/**
 * Pop-up do arquivo gerado na exportação do histórico, como o relatório da
 * lista de setores (só mock, até a SPEC-012; DEC-020).
 */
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
