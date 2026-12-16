import { router, useLocalSearchParams } from "expo-router";
import { Fragment, useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import {
  PROPERTY_LIST_PAGE_SIZE,
  formatLoadMoreLabel,
  hasMoreProperties,
  mergePropertyPages,
} from "@/features/properties/property-list-pages";
import { loadStateForSectorError } from "@/features/properties/use-property-sector";
import useHardwareBack from "@/hooks/useHardwareBack";
import { listPropertySectorCollaborators } from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

function collaboratorsLabel(count) {
  return `${count} ${count === 1 ? "colaborador" : "colaboradores"}`;
}

/** "Mostrando X de Y colaboradores", ou "colaborador" quando o total é 1. */
function formatCollaboratorsSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${collaboratorsLabel(totalItems)}`;
}

/**
 * "Ver todos" do PROP 05 (SPEC-009, história 1, cenário 3): os colaboradores do
 * setor na propriedade, de 10 em 10 com "Mostrar mais", como as outras listas
 * do aplicativo (FR-012), por `listPropertyLinkedUsers` com `sectorId`. Sem
 * frame próprio: segue a lista do detalhe e o padrão da lista de propriedades.
 */
export default function PropertySectorCollaboratorsScreen() {
  const params = useLocalSearchParams();
  const propertyId = firstParam(params.id);
  const sectorId = firstParam(params.sectorId);
  const propertyName = firstParam(params.propertyName);
  const propertyCity = firstParam(params.propertyCity);
  const sectorName = firstParam(params.sectorName);
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 0, totalItems: 0, totalPages: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  // Sem conexão ao carregar mais: a lista fica, com a faixa do PROP 09.47.
  const [isOffline, setIsOffline] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let isMounted = true;

    listPropertySectorCollaborators(propertyId, sectorId, {
      page: 1,
      pageSize: PROPERTY_LIST_PAGE_SIZE,
    })
      .then((result) => {
        if (!isMounted) return;
        setItems(result.items);
        setPagination({
          page: 1,
          totalItems: result.pagination.totalItems,
          totalPages: result.pagination.totalPages,
        });
        setLoadState("ready");
      })
      .catch((error) => {
        if (isMounted) setLoadState(loadStateForSectorError(error));
      });

    return () => {
      isMounted = false;
    };
  }, [propertyId, reloadKey, sectorId]);

  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}/sectors/${sectorId}`);
  }, [propertyId, sectorId]);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, [leave]),
  );

  function retry() {
    setLoadState("loading");
    setReloadKey((key) => key + 1);
  }

  async function loadMore() {
    setIsLoadingMore(true);
    setLoadMoreFailed(false);
    setIsOffline(false);

    try {
      const nextPage = pagination.page + 1;
      const result = await listPropertySectorCollaborators(propertyId, sectorId, {
        page: nextPage,
        pageSize: PROPERTY_LIST_PAGE_SIZE,
      });

      setItems((current) => mergePropertyPages(current, result.items));
      setPagination({
        page: nextPage,
        totalItems: result.pagination.totalItems,
        totalPages: result.pagination.totalPages,
      });
    } catch (error) {
      if (error?.status === 0) setIsOffline(true);
      else setLoadMoreFailed(true);
    } finally {
      setIsLoadingMore(false);
    }
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={leave}
          subtitle={[propertyName, propertyCity].filter(Boolean).join(" — ") || undefined}
          title={sectorName ? `Colaboradores do setor ${sectorName}` : "Colaboradores do setor"}
          variant="frame"
        />

        {loadState !== "ready" ? (
          <PropertySectorStates
            loadState={loadState}
            onBack={() => router.replace(`/properties/${propertyId}`)}
            onHome={() => router.replace("/home")}
            onRetry={retry}
            subject="collaborators"
          />
        ) : items.length === 0 ? (
          <Text style={styles.caption}>Nenhum colaborador neste setor.</Text>
        ) : (
          <>
            {isOffline ? (
              <OfflineBanner
                action={{ label: "Tentar novamente", onPress: loadMore }}
                message="Sem internet. Você está vendo os últimos dados carregados."
              />
            ) : null}
            <Text style={styles.count}>{collaboratorsLabel(pagination.totalItems)}</Text>
            <Card style={styles.list}>
              {items.map((person, index) => (
                <Fragment key={person.id}>
                  {index > 0 ? <View style={styles.divider} /> : null}
                  <PersonRow
                    name={person.name}
                    subtitle={[person.jobTitle?.name, propertyName].filter(Boolean).join(" · ")}
                  />
                </Fragment>
              ))}
            </Card>

            {loadMoreFailed ? (
              <InlineNotice
                message="Não foi possível carregar mais colaboradores. Tente novamente."
                tone={NOTICE_TONES.ERROR}
              />
            ) : null}

            {/* PROP 09.05: a contagem e "Mostrar mais 10" num bloco com 10 entre eles. */}
            <View style={styles.more}>
              <Text style={styles.footer}>
                {formatCollaboratorsSummary(items.length, pagination.totalItems)}
              </Text>
              {hasMoreProperties(pagination.page, pagination.totalPages) ? (
                <Button
                  buttonStyle={BUTTON_STYLES.OUTLINE}
                  label={formatLoadMoreLabel(pagination.page, pagination.totalItems)}
                  loading={isLoadingMore}
                  onPress={loadMore}
                  size={BUTTON_SIZES.LARGE}
                  style={styles.loadMore}
                  textStyle={styles.actionText}
                />
              ) : null}
            </View>
          </>
        )}
      </ScrollView>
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
    paddingTop: 11,
    gap: 16,
  },
  // PROP 09.05: uma moldura com as pessoas separadas por divisórias.
  list: { gap: 0, paddingVertical: 4 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  count: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  footer: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  more: { gap: 10 },
  loadMore: { borderRadius: 12, borderWidth: 1.5 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
});
