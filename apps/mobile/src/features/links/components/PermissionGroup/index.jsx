import { Pressable, StyleSheet, Text, View } from "react-native";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Icon from "@/components/ui/Icon";
import SelectField from "@/components/ui/SelectField";
import { scopeOptionsOf } from "@/features/links/link-messages";
import { colors, fontVariants, typography } from "@/theme";

function PermissionRow({ permission, scope, checked, disabled, onToggle, onScopeChange }) {
  const scopeOptions = scopeOptionsOf(permission);

  return (
    <View style={styles.row}>
      <Pressable
        accessibilityLabel={permission.description}
        accessibilityRole="checkbox"
        accessibilityState={{ checked, disabled }}
        disabled={disabled}
        onPress={() => onToggle(permission.code)}
        style={({ pressed }) => [styles.option, pressed && !disabled && styles.pressed]}
      >
        <View style={[styles.box, checked && styles.boxChecked, disabled && styles.boxDisabled]}>
          {checked ? <Icon color={colors.text.onBrand} name="check" size={14} /> : null}
        </View>
        <Text style={styles.optionText}>{permission.description}</Text>
      </Pressable>

      {/* Sem escopos aceitos, a permissão é sempre sem restrição e não tem seletor. */}
      {checked && scopeOptions.length > 1 ? (
        <View style={styles.scope}>
          {disabled ? (
            <Text style={styles.scopeText}>
              Alcance: {scopeOptions.find((option) => option.value === scope)?.label}
            </Text>
          ) : (
            <SelectField
              label="Alcance"
              onChange={(value) => onScopeChange(permission.code, value)}
              options={scopeOptions}
              value={scope}
            />
          )}
        </View>
      ) : null}
    </View>
  );
}

/**
 * Permissões de um módulo em Vínculos → Perfis (VINC 06.2; seção 6.5 da
 * especificação): cada permissão pela descrição, nunca pelo código, e, quando
 * marcada, o "Alcance" com "Sem restrição" e os escopos que ela aceita.
 *
 * @param {{ [code: string]: string }} selection permissões marcadas e o escopo
 *   de cada uma ("" é sem restrição).
 */
export default function PermissionGroup({
  label,
  permissions,
  selection,
  disabled = false,
  onToggle,
  onScopeChange,
}) {
  return (
    <Card title={label} variant={CARD_VARIANTS.WARM}>
      <View accessibilityLabel={label} accessibilityRole="list" style={styles.list}>
        {permissions.map((permission) => (
          <PermissionRow
            checked={permission.code in selection}
            disabled={disabled}
            key={permission.code}
            onScopeChange={onScopeChange}
            onToggle={onToggle}
            permission={permission}
            scope={selection[permission.code]}
          />
        ))}
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  list: { gap: 4 },
  row: { gap: 6 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 44,
    paddingVertical: 6,
  },
  pressed: { opacity: 0.7 },
  box: {
    width: 22,
    height: 22,
    borderRadius: 6,
    borderWidth: 2,
    borderColor: colors.brand.primary,
    alignItems: "center",
    justifyContent: "center",
  },
  boxChecked: { backgroundColor: colors.brand.primary },
  boxDisabled: { opacity: 0.5 },
  optionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    flex: 1,
    color: colors.text.primary,
  },
  scope: { paddingLeft: 34, paddingBottom: 6 },
  scopeText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
});
