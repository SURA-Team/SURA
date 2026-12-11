import { Fragment } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import { describeGrant, groupGrants } from "@/features/files/folder-access-model";
import { colors, fontVariants } from "@/theme";

const SECTIONS = [
  { key: "roles", label: "Por perfil", empty: null },
  { key: "units", label: "Por unidade", empty: "Nenhuma unidade além da dona." },
  { key: "people", label: "Por pessoa (exceção)", empty: null },
];

function grantIcon(grant) {
  if (grant.type === "role") return "security";
  if (grant.type === "property") return "building";
  return "users";
}

/**
 * Quem acessa a pasta ou o arquivo, por perfil, por unidade e por pessoa (ARQ
 * 02.17, 02.21, 02.28 e 02.34). Com `onRemove`, cada linha tem o "x" de retirar;
 * sem ele, a lista é só leitura (ARQ 02.21 e 02.27). A concessão individual vencida
 * fica apagada, com o selo "Vencido" (ARQ 02.34, US3-c3).
 */
export default function FolderAccessList({ grants = [], onRemove, showEmptyUnits = false }) {
  const groups = groupGrants(grants);
  const showsStatus = groups.people.some((grant) => grant.expired);

  return (
    <View style={styles.list}>
      {SECTIONS.map((section) => {
        const items = groups[section.key];
        if (!items.length && !(showEmptyUnits && section.empty)) return null;
        return (
          <View key={section.key} style={styles.section}>
            <Text accessibilityRole="header" style={styles.sectionTitle}>
              {`${section.label.toUpperCase()} · ${items.length}`}
            </Text>
            {items.length ? (
              <View style={styles.card}>
                {items.map((grant, index) => {
                  const { title, subtitle } = describeGrant(grant);
                  const person = grant.type === "user";
                  return (
                    <Fragment key={grant.id ?? grant.draftId}>
                      {index > 0 ? <View style={styles.divider} /> : null}
                      <View
                        style={[styles.row, grant.expired && styles.expired]}
                        testID={`grant-${grant.id ?? grant.draftId}`}
                      >
                        {person ? (
                          <Avatar name={title} size={38} />
                        ) : (
                          <View style={styles.iconBox}>
                            <Icon color={colors.brand.primary} name={grantIcon(grant)} size={18} />
                          </View>
                        )}
                        <View style={styles.texts}>
                          <Text numberOfLines={1} style={styles.title}>
                            {title}
                          </Text>
                          {subtitle ? (
                            <Text numberOfLines={2} style={styles.subtitle}>
                              {subtitle}
                            </Text>
                          ) : null}
                        </View>
                        {person && (showsStatus || !onRemove) ? (
                          <StatusBadge
                            background={grant.expired ? colors.palette.grey[100] : colors.palette.green[50]}
                            color={grant.expired ? colors.palette.grey[600] : colors.palette.green[700]}
                            label={grant.expired ? "Vencido" : "Ativo"}
                          />
                        ) : null}
                        {onRemove && !grant.expired ? (
                          <Pressable
                            accessibilityLabel={`Retirar o acesso de ${title}`}
                            accessibilityRole="button"
                            hitSlop={10}
                            onPress={() => onRemove(grant)}
                            style={({ pressed }) => [styles.remove, pressed && styles.pressed]}
                          >
                            <Icon color={colors.icon.default} name="x" size={18} />
                          </Pressable>
                        ) : null}
                      </View>
                    </Fragment>
                  );
                })}
              </View>
            ) : (
              <Text style={styles.empty}>{section.empty}</Text>
            )}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: 16 },
  section: { gap: 10 },
  sectionTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 12,
    letterSpacing: 0.4,
    color: colors.palette.grey[700],
  },
  card: {
    paddingHorizontal: 14,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 14 },
  expired: { opacity: 0.55 },
  iconBox: {
    width: 38,
    height: 38,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 2 },
  title: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.text.primary },
  subtitle: { ...fontVariants.inter.regular, fontSize: 13, color: colors.text.subtle },
  remove: { padding: 4 },
  pressed: { opacity: 0.6 },
  empty: { ...fontVariants.inter.regular, fontSize: 14, color: colors.text.subtle },
});
