import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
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

/** "Mostrando X de Y colaboradores", ou "colaborador" quando o total é 1. */
function formatCollaboratorsSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} ${totalItems === 1 ? "colaborador" : "colaboradores"}`;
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
  const [items, setItems] = useState([]);
  const [pagination, setPagination] = useState({ page: 0, totalItems: 0, totalPages: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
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
    } catch {
      setLoadMoreFailed(true);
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
        <PageHeading onBack={leave} title="Colaboradores do setor" />

        {loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={retry} />
        ) : (
          <Card elevated style={styles.gap10} variant={CARD_VARIANTS.WARM}>
            {items.length === 0 ? (
              <Text style={styles.caption}>Nenhum colaborador neste setor.</Text>
            ) : (
              <>
                <Text style={styles.caption}>
                  {formatCollaboratorsSummary(items.length, pagination.totalItems)}
                </Text>
                {items.map((person) => (
                  <PersonRow key={person.id} name={person.name} subtitle={person.jobTitle?.name} />
                ))}
              </>
            )}

            {loadMoreFailed ? (
              <InlineNotice
                message="Não foi possível carregar mais colaboradores. Tente novamente."
                tone={NOTICE_TONES.ERROR}
              />
            ) : null}

            {hasMoreProperties(pagination.page, pagination.totalPages) ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label={formatLoadMoreLabel(pagination.page, pagination.totalItems)}
                loading={isLoadingMore}
                onPress={loadMore}
                size={BUTTON_SIZES.MEDIUM}
                style={styles.loadMore}
                textStyle={styles.actionText}
              />
            ) : null}
          </Card>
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
    paddingTop: 24,
    gap: 16,
  },
  gap10: { gap: 10 },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  loadMore: { borderRadius: 8 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
