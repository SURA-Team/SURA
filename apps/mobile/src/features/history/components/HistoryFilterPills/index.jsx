import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";
import {
  HISTORY_PERIODS,
  describePeriod,
  formatFiltersLabel,
  getDefaultHistoryFilters,
  getHistoryActionOptions,
  isSameFilters,
  toggleAction,
} from "../../history-filters";
import { HISTORY_SUBJECTS } from "../../history-presentation";

/**
 * Pílula de filtro: abre a folha e, com `onRemove`, tem o "×" que retira a
 * escolha. `active` a deixa roxa, com o texto branco.
 */
function Pill({ icon, label, active = false, hasChevron = false, onPress, onRemove }) {
  const color = active ? colors.text.onBrand : colors.palette.grey[600];

  return (
    <View style={[styles.pill, active && styles.pillActive]}>
      <Pressable
        accessibilityHint="Abre os filtros do histórico"
        accessibilityLabel={label}
        accessibilityRole="button"
        onPress={onPress}
        style={({ pressed }) => [
          styles.pillBody,
          onRemove && styles.pillBodyWithRemove,
          pressed && styles.pressed,
        ]}
      >
        <Icon color={color} name={icon} size={16} />
        <Text style={[styles.pillText, { color }]}>{label}</Text>
        {hasChevron ? <Icon color={color} name="chevron-down" size={16} /> : null}
      </Pressable>
      {onRemove ? (
        <Pressable
          accessibilityLabel={`Retirar ${label}`}
          accessibilityRole="button"
          hitSlop={6}
          onPress={onRemove}
          style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
        >
          <Icon color={color} name="x" size={20} />
        </Pressable>
      ) : null}
    </View>
  );
}

/**
 * Filtros aplicados, acima da linha do tempo. A propriedade, o setor e o cargo
 * têm o período e "Filtros (N)" (HIST 12.08 e 12.13); o setor na propriedade, o
 * período e cada ação escolhida, com "Limpar filtros" (PROP 09.30 e 09.32).
 *
 * @param {() => void} onOpen abre a folha de filtros.
 * @param {(filters: object) => void} onChange aplica os filtros.
 */
export default function HistoryFilterPills({ filters, subject, onOpen, onChange }) {
  const defaults = getDefaultHistoryFilters(subject);
  const isPropertySector = subject === HISTORY_SUBJECTS.PROPERTY_SECTOR;
  const isDefaultPeriod = filters.period === defaults.period;
  const hasPeriod = filters.period !== HISTORY_PERIODS.ALL;
  // "Últimos 30 dias" é o período com que o PROP 09.30 abre, sem destaque.
  const periodLabel =
    isPropertySector && isDefaultPeriod
      ? `Últimos ${describePeriod(filters)}`
      : describePeriod(filters);
  const isPeriodActive = hasPeriod && !isDefaultPeriod;
  const actionOptions = getHistoryActionOptions(subject).filter(({ action }) =>
    filters.actions.includes(action),
  );

  return (
    <View style={styles.container}>
      <View style={styles.pills}>
        <Pill
          active={isPeriodActive}
          hasChevron={!isPeriodActive}
          icon="calendar"
          label={periodLabel}
          onPress={onOpen}
          onRemove={
            isPeriodActive
              ? () =>
                  onChange({
                    ...filters,
                    period: defaults.period,
                    from: defaults.from,
                    to: defaults.to,
                  })
              : undefined
          }
        />
        {!isPropertySector ? (
          <Pill
            active={filters.actions.length > 0}
            icon="filter"
            label={formatFiltersLabel(filters)}
            onPress={onOpen}
          />
        ) : actionOptions.length === 0 ? (
          <Pill hasChevron icon="filter" label="Todas as ações" onPress={onOpen} />
        ) : (
          actionOptions.map(({ action, label }) => (
            <Pill
              active
              icon="filter"
              key={action}
              label={label}
              onPress={onOpen}
              onRemove={() => onChange(toggleAction(filters, action))}
            />
          ))
        )}
      </View>
      {isPropertySector && !isSameFilters(filters, defaults) ? (
        <Pressable
          accessibilityRole="button"
          hitSlop={{ top: 12, bottom: 12, left: 4, right: 12 }}
          onPress={() => onChange(defaults)}
          style={({ pressed }) => [styles.clear, pressed && styles.pressed]}
        >
          <Text style={styles.clearText}>Limpar filtros</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  pills: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  pill: {
    minHeight: 43,
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 999,
    backgroundColor: colors.surface.default,
  },
  pillActive: { borderColor: colors.brand.primary, backgroundColor: colors.brand.primary },
  pillBody: {
    minHeight: 41,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 12,
  },
  pillBodyWithRemove: { paddingRight: 4 },
  pillText: { ...fontVariants.inter.medium, fontSize: 13, lineHeight: 19 },
  remove: {
    width: 32,
    height: 32,
    marginRight: 6,
    alignItems: "center",
    justifyContent: "center",
  },
  clear: { alignSelf: "flex-start" },
  clearText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
});
