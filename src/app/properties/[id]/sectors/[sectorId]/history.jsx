import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import PageHeading from "@/components/ui/PageHeading";
import SelectField from "@/components/ui/SelectField";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import { formatRelativeDateTime } from "@/features/properties/property-presentation";
import usePropertySector, {
  exportFailedDialog,
  exportedDialog,
} from "@/features/properties/use-property-sector";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  SECTOR_HISTORY_CHANGE_TYPES,
  SECTOR_HISTORY_PERIODS,
  exportPropertySectorHistory,
  listPropertySectorHistory,
} from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

const DEFAULT_FILTERS = Object.freeze({ periodDays: "30", changeType: "", actorName: "" });

/**
 * Histórico do setor na propriedade (PROP 05.2 · Versão A). Só mock: o
 * histórico está fora do recorte do MVP e o contrato não tem a operação.
 */
export default function PropertySectorHistoryScreen() {
  const insets = useSafeAreaInsets();
  const { propertyId, sectorId, data, loadState, reload } = usePropertySector();
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [history, setHistory] = useState(null);
  const [dialog, setDialog] = useState(null);

  useEffect(() => {
    let isMounted = true;

    listPropertySectorHistory(propertyId, sectorId, filters)
      .then((result) => {
        if (isMounted) setHistory(result);
      })
      .catch(() => {
        if (isMounted) setHistory({ items: [], actors: [] });
      });

    return () => {
      isMounted = false;
    };
  }, [filters, propertyId, sectorId]);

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

  async function handleExport() {
    try {
      const report = await exportPropertySectorHistory(propertyId, sectorId, filters);
      setDialog(exportedDialog(report));
    } catch {
      setDialog(exportFailedDialog());
    }
  }

  const periodLabel =
    SECTOR_HISTORY_PERIODS.find((option) => option.value === filters.periodDays)?.label ?? "";
  const actorOptions = [
    { label: "Todos os usuários", value: "" },
    ...(history?.actors ?? []).map((name) => ({ label: name, value: name })),
  ];
  const items = history?.items ?? [];

  function setFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={leave}
          subtitle={data ? `Consulte o histórico de alterações do ${data.sector.name}.` : undefined}
          title="Histórico"
        />

        {loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={reload} />
        ) : (
          <>
            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text style={styles.summaryTitle}>{data.sector.name}</Text>
              <Text style={styles.caption}>{`${data.property.name} • histórico auditável`}</Text>
            </Card>

            <Card style={styles.gap10} title="Filtrar histórico" variant={CARD_VARIANTS.WARM}>
              <SelectField
                label="Período"
                onChange={(value) => setFilter("periodDays", value)}
                options={SECTOR_HISTORY_PERIODS}
                value={filters.periodDays}
              />
              <SelectField
                label="Tipo de alteração"
                onChange={(value) => setFilter("changeType", value)}
                options={SECTOR_HISTORY_CHANGE_TYPES}
                value={filters.changeType}
              />
              <SelectField
                label="Responsável"
                onChange={(value) => setFilter("actorName", value)}
                options={actorOptions}
                value={filters.actorName}
              />
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Limpar filtros"
                onPress={() => setFilters(DEFAULT_FILTERS)}
                size={BUTTON_SIZES.LARGE}
                style={styles.button}
                textStyle={styles.buttonText}
              />
            </Card>

            <Card style={styles.gap12} title="Histórico de alterações" variant={CARD_VARIANTS.WARM}>
              {items.length === 0 ? (
                <Text style={styles.caption}>Nenhuma alteração no período.</Text>
              ) : (
                items.map((entry) => (
                  <View key={`${entry.occurredAt}-${entry.title}`} style={styles.event}>
                    <Text style={styles.eventTitle}>{entry.title}</Text>
                    <Text style={styles.caption}>
                      {`${formatRelativeDateTime(entry.occurredAt)} • ${entry.description}`}
                    </Text>
                    <View style={styles.divider} />
                  </View>
                ))
              )}
            </Card>

            <Button
              disabled={items.length === 0}
              label="Exportar"
              onPress={handleExport}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
            <Text style={styles.caption}>
              {`${items.length} ${items.length === 1 ? "evento exibido" : "eventos exibidos"} • período: ${periodLabel.toLowerCase()}`}
            </Text>
          </>
        )}
      </ScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  summary: { gap: 6 },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  gap10: { gap: 10 },
  gap12: { gap: 12 },
  event: { gap: 2 },
  eventTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.historyText,
  },
  divider: { height: 1, marginTop: 8, backgroundColor: colors.wireframe.divider },
  button: { borderRadius: 8 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
});
