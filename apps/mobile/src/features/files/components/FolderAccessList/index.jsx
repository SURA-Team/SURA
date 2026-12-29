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
  if (grant.type === "role") return "shield";
  if (grant.type === "property") return "building";
  return "users";
}

/**
 * Quem acessa a pasta ou o arquivo, por perfil, por unidade e por pessoa (ARQ
 * 02.17, 02.21, 02.28 e 02.34). Com `onRemove`, cada linha tem o "x" de retirar;
 * sem ele, a lista é só leitura (ARQ 02.21 e 02.27). A concessão individual vencida
 * fica apagada, com o selo "Vencido" (ARQ 02.34, US3-c3).
 *
 * @param {object[]} [properties] propriedades de `getFolderGrantOptions`, quando já
 *   carregadas, para dizer qual setor é da sede.
 */
export default function FolderAccessList({ grants = [], properties, onRemove, showEmptyUnits = false }) {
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
                  const { title, subtitle } = describeGrant(grant, properties);
                  const person = grant.type === "user";
                  return (
                    <Fragment key={grant.id ?? grant.draftId}>
                      {index > 0 ? <View style={styles.divider} /> : null}
                      <View
                        style={[styles.row, grant.expired && styles.expired]}
                        testID={`grant-${grant.id ?? grant.draftId}`}
                      >
                        {person ? (
                          <Avatar colored name={title} size={40} />
                        ) : (
                          <View style={styles.iconBox}>
                            <Icon color={colors.brand.primary} name={grantIcon(grant)} size={20} />
                          </View>
                        )}
                        <View style={[styles.texts, person && styles.personTexts]}>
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
                            <Icon color={colors.palette.grey[500]} name="x" size={20} />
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
  section: { gap: 16, paddingTop: 4 },
  sectionTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  card: {
    paddingHorizontal: 16,
    paddingVertical: 4,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 },
  expired: { opacity: 0.55 },
  iconBox: {
    width: 40,
    height: 40,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  texts: { flex: 1, gap: 4 },
  personTexts: { gap: 2 },
  title: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  subtitle: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  // Caixa de 32, como no frame; o `hitSlop` leva a área de toque a mais de 44.
  remove: { width: 32, height: 32, alignItems: "center", justifyContent: "center" },
  pressed: { opacity: 0.6 },
  empty: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
});
