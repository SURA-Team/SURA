import { useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { getProperty } from "@/services/properties/properties-service";
import { getPropertySector } from "@/services/property-sectors/property-sectors-service";

/** Colaboradores mostrados no detalhe; o resto fica em "Ver todos" (FR-012). */
export const SECTOR_DETAIL_COLLABORATORS = 5;

// Aviso que a edição deixa para o detalhe mostrar ao voltar (PROP 09.23).
let pendingNotice = null;

/** Guarda o aviso do detalhe do setor `sectorId` na propriedade `propertyId`. */
export function setPropertySectorNotice(propertyId, sectorId, message) {
  pendingNotice = { key: `${propertyId}/${sectorId}`, message };
}

/** Devolve, uma vez só, o aviso guardado para este setor na propriedade. */
export function takePropertySectorNotice(propertyId, sectorId) {
  if (pendingNotice?.key !== `${propertyId}/${sectorId}`) return null;
  const { message } = pendingNotice;
  pendingNotice = null;
  return message;
}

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
 * Nome e cidade da propriedade para o título e o cartão do setor (PROP 09.03):
 * o detalhe da propriedade os passa na rota (`propertyName` e `propertyCity`);
 * quem chega direto, sem eles, lê a propriedade. Sem resposta, a tela segue sem
 * eles.
 */
async function loadPropertyLabel(propertyId, fromRoute) {
  if (fromRoute.name) return fromRoute;

  try {
    const { property } = await getProperty(propertyId);
    return { name: property?.name ?? null, city: property?.city ?? null };
  } catch {
    return { name: null, city: null };
  }
}

/**
 * Setor da propriedade da rota (`/properties/[id]/sectors/[sectorId]`), relido
 * a cada foco: ao voltar da edição, o detalhe mostra o que foi salvo.
 *
 * Devolve `{ propertyId, sectorId, propertyName, propertyCity, data, setData,
 * loadState, isOffline, reload }`, com `loadState` em "loading", "ready", "not-found",
 * "forbidden", "unavailable", "offline" ou "error". `data` é o
 * `PropertySectorDetail` do contrato, com o `etag` da lista de responsáveis.
 *
 * Sem conexão depois de já ter carregado, os dados ficam e `isOffline` liga a
 * faixa do PROP 09.13 ("você está vendo os últimos dados carregados").
 */
export default function usePropertySector() {
  const params = useLocalSearchParams();
  const propertyId = firstParam(params.id);
  const sectorId = firstParam(params.sectorId);
  const routePropertyName = firstParam(params.propertyName);
  const routePropertyCity = firstParam(params.propertyCity);
  const [data, setData] = useState(null);
  const [propertyName, setPropertyName] = useState(routePropertyName ?? null);
  const [propertyCity, setPropertyCity] = useState(routePropertyCity ?? null);
  const [loadState, setLoadState] = useState("loading");
  const [reloadKey, setReloadKey] = useState(0);
  const [isOffline, setIsOffline] = useState(false);
  const loadedRef = useRef(false);

  useFocusEffect(
    useCallback(() => {
      let isMounted = true;
      // Nova tentativa depois de uma falha: volta ao carregando, salvo com
      // dados já na tela.
      if (reloadKey > 0 && !loadedRef.current) setLoadState("loading");

      Promise.all([
        getPropertySector(propertyId, sectorId),
        loadPropertyLabel(propertyId, { name: routePropertyName, city: routePropertyCity }),
      ])
        .then(([nextData, label]) => {
          if (!isMounted) return;
          loadedRef.current = true;
          setData(nextData);
          setPropertyName(label.name ?? null);
          setPropertyCity(label.city ?? null);
          setIsOffline(false);
          setLoadState("ready");
        })
        .catch((error) => {
          if (!isMounted) return;
          const nextState = loadStateForSectorError(error);
          if (nextState === "offline" && loadedRef.current) {
            setIsOffline(true);
            return;
          }
          setLoadState(nextState);
        });

      return () => {
        isMounted = false;
      };
    }, [propertyId, reloadKey, routePropertyCity, routePropertyName, sectorId]),
  );

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return {
    propertyId,
    sectorId,
    propertyName,
    propertyCity,
    data,
    setData,
    loadState,
    isOffline,
    reload,
  };
}

/**
 * Rota do setor na propriedade, com o nome da propriedade para o título (e a
 * cidade, quando `property` é `{ name, city }`, PROP 09.03) e, no "Ver todos",
 * o do setor ("Colaboradores do setor <nome>", PROP 09.05).
 */
export function propertySectorRoute(propertyId, sectorId, property, screen = "", sectorName = null) {
  const propertyName = typeof property === "string" ? property : property?.name;
  const propertyCity = typeof property === "object" ? property?.city : null;
  const path = `/properties/${propertyId}/sectors/${sectorId}${screen ? `/${screen}` : ""}`;
  const query = [
    propertyName ? `propertyName=${encodeURIComponent(propertyName)}` : null,
    propertyCity ? `propertyCity=${encodeURIComponent(propertyCity)}` : null,
    sectorName ? `sectorName=${encodeURIComponent(sectorName)}` : null,
  ].filter(Boolean);
  return query.length ? `${path}?${query.join("&")}` : path;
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
