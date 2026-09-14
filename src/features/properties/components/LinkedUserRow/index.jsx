import { memo } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

function initialsOf(name = "") {
  const parts = name.trim().split(/\s+/);

  return `${parts[0]?.[0] ?? ""}${parts.length > 1 ? parts.at(-1)[0] : ""}`.toUpperCase();
}

function avatarColorOf(id = "") {
  const sum = [...id].reduce((total, char) => total + char.charCodeAt(0), 0);

  return colors.avatarPalette[sum % colors.avatarPalette.length];
}

/**
 * Usuário vinculado, selecionável para mover ou inativar.
 *
 * A linha inteira é o alvo do toque: uma caixinha de 20 px sozinha seria difícil
 * de acertar numa lista longa.
 */
function LinkedUserRow({ user, selected, onToggle }) {
  return (
    <Pressable
      accessibilityLabel={`${user.name}, ${user.sector}`}
      accessibilityRole="checkbox"
      accessibilityState={{ checked: selected }}
      onPress={() => onToggle(user.id)}
      style={({ pressed }) => [
        styles.row,
        selected && styles.rowSelected,
        pressed && styles.pressed,
      ]}
    >
      <View style={[styles.checkbox, selected && styles.checkboxSelected]}>
        {selected ? (
          <Icon color={colors.text.onBrand} name="check" size={12} />
        ) : null}
      </View>

      <View style={[styles.avatar, { backgroundColor: avatarColorOf(user.id) }]}>
        <Text style={styles.avatarText}>{initialsOf(user.name)}</Text>
      </View>

      <View style={styles.info}>
        <Text numberOfLines={1} style={styles.name}>
          {user.name}
        </Text>
        {/* CPF e e-mail só chegam para quem pode vê-los (RH e administrador);
            para os demais o serviço nem manda os campos. */}
        {user.cpf ? (
          <Text numberOfLines={1} style={styles.email}>
            CPF {user.cpf}
          </Text>
        ) : null}
        {user.email ? (
          <Text numberOfLines={1} style={styles.email}>
            {user.email}
          </Text>
        ) : null}
      </View>

      <View style={styles.sectorChip}>
        <Text numberOfLines={1} style={styles.sectorText}>
          {user.sector}
        </Text>
      </View>
    </Pressable>
  );
}

// A lista pode ter mais de cem linhas e a seleção muda uma por vez.
export default memo(LinkedUserRow);

const styles = StyleSheet.create({
  row: {
    minHeight: 64,
    paddingHorizontal: 12,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  rowSelected: {
    borderColor: colors.border.violet,
    backgroundColor: colors.surface.tintStrong,
  },
  pressed: { opacity: 0.8 },
  checkbox: {
    width: 20,
    height: 20,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 1.5,
    borderColor: colors.icon.faint,
    borderRadius: 5,
  },
  checkboxSelected: {
    borderColor: colors.brand.primary,
    backgroundColor: colors.brand.primary,
  },
  avatar: {
    width: 36,
    height: 36,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 18,
  },
  avatarText: {
    ...typography.small,
    ...fontVariants.inter.bold,
    color: colors.text.onBrand,
  },
  info: { flex: 1, minWidth: 0, gap: 2 },
  name: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  email: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  sectorChip: {
    maxWidth: 120,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    backgroundColor: colors.surface.tint,
  },
  sectorText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
