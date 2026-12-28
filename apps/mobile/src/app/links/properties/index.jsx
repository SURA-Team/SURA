import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import PageHeading from "@/components/ui/PageHeading";
import LinkCard, { LINK_CARD_VARIANTS } from "@/features/links/components/LinkCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel, getPropertyTypeLinkLabel } from "@/features/links/link-messages";
import { LINK_TYPES, canEditLinkType } from "@/features/links/link-permissions";
import { propertyTypeEditabilityBadge } from "@/features/links/link-presentation";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getPropertyTypeSectors } from "@/services/sectors/sectors-service";
import { colors } from "@/theme";

// "Sede" e "Hotéis", na ordem do VINC 03.1.
const PROPERTY_TYPES = ["headquarters", "hotel"];

function leave() {
  if (router.canGoBack()) router.back();
  else router.replace("/links");
}

/**
 * Vínculos → Propriedades: escolha do tipo de propriedade (VINC 03.1, 03.1.1,
 * 03.1.4 e 03.1.5). Cada cartão mostra quantos setores o tipo tem.
 *
 * PENDENTE na especificação (6.2): de onde vem a quantidade de propriedades do
 * tipo; o cartão não a mostra.
 */
export default function LinkPropertyTypesScreen() {
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const canRead = permissions.includes(PERMISSIONS.SECTORS_READ);
  const canEdit = canEditLinkType(permissions, LINK_TYPES.PROPERTIES);
  const [sectorCounts, setSectorCounts] = useState(null);
  const [propertyCounts, setPropertyCounts] = useState({});
  const [loadState, setLoadState] = useState("loading");

  const load = useCallback(() => {
    if (!permissionsLoaded || !canRead) return undefined;

    let isMounted = true;
    setLoadState("loading");

    Promise.all(PROPERTY_TYPES.map((type) => getPropertyTypeSectors(type)))
      .then((results) => {
        if (!isMounted) return;
        setSectorCounts(Object.fromEntries(results.map((item) => [item.type, item.sectors.length])));
        setPropertyCounts(
          Object.fromEntries(results.map((item) => [item.type, item.propertiesCount])),
        );
        setLoadState("ready");
      })
      .catch((error) => {
        if (isMounted) setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [canRead, permissionsLoaded]);

  useFocusEffect(load);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, []),
  );

  function renderContent() {
    if (permissionsFailed || loadState === "error") {
      return (
        <LinkLoadError
          entity="os tipos de propriedade"
          onRetry={permissionsFailed ? reloadPermissions : load}
        />
      );
    }

    if ((permissionsLoaded && !canRead) || loadState === "forbidden") {
      return <LinkNoAccess />;
    }

    if (!permissionsLoaded || loadState === "loading") {
      return <LinkLoading entity="tipos de propriedade" />;
    }

    return (
      <View style={styles.list}>
        {PROPERTY_TYPES.map((type) => (
          // VINC 11.01: "N propriedades · N setores"; sem o número, só os
          // setores (SPEC-011, DEC-067 q2).
          <LinkCard
            badges={[propertyTypeEditabilityBadge(canEdit)]}
            icon="building"
            key={type}
            meta={[
              typeof propertyCounts[type] === "number"
                ? countLabel(propertyCounts[type], "propriedade", "propriedades")
                : null,
              countLabel(sectorCounts[type], "setor", "setores"),
            ]
              .filter(Boolean)
              .join(" · ")}
            onPress={() => router.push(`/links/properties/${type}`)}
            title={getPropertyTypeLinkLabel(type)}
            variant={LINK_CARD_VARIANTS.PROPERTY_TYPE}
          />
        ))}
      </View>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar"
          onBack={leave}
          subtitle="Escolha o tipo para ver os setores vinculados."
          title="Propriedades"
          variant="frame"
        />
        {renderContent()}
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
    // VINC 11.01: 24 até o "Voltar", contando os 13 da área de toque dele.
    paddingTop: 11,
    gap: 16,
  },
  list: { gap: 16 },
});
