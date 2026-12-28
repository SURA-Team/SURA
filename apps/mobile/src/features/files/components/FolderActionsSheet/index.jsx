import { Fragment } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Ações da pasta (ARQ 02.09): renomear, quem pode acessar e excluir. A folha só
 * mostra as ações; quem decide se a pessoa pode é o servidor, e a tela trata a
 * recusa (ARQ 02.15).
 *
 * @param {{ key: string, label: string, description?: string, icon: string,
 *   danger?: boolean, onPress: () => void }[]} actions
 */
export default function FolderActionsSheet({ visible, title, subtitle, actions = [], onClose }) {
  const insets = useSafeAreaInsets();

  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent transparent visible={visible}>
      <Pressable accessibilityLabel="Fechar ações da pasta" onPress={onClose} style={styles.overlay}>
        <Pressable
          accessibilityRole="menu"
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 16) }]}
        >
          <View style={styles.handle} />
          <Text style={styles.title}>{title}</Text>
          {subtitle ? <Text style={styles.subtitle}>{subtitle}</Text> : null}

          <View style={styles.card}>
            {actions.map((action, index) => (
              <Fragment key={action.key}>
                {index > 0 ? <View style={styles.divider} /> : null}
                <Pressable
                  accessibilityHint={action.description}
                  accessibilityLabel={action.label}
                  accessibilityRole="menuitem"
                  onPress={action.onPress}
                  style={({ pressed }) => [styles.row, pressed && styles.pressed]}
                >
                  <Icon
                    color={action.danger ? colors.palette.red[700] : colors.text.primary}
                    name={action.icon}
                    size={20}
                  />
                  <View style={styles.texts}>
                    <Text style={[styles.label, action.danger && styles.danger]}>{action.label}</Text>
                    {action.description ? (
                      <Text style={styles.description}>{action.description}</Text>
                    ) : null}
                  </View>
                </Pressable>
              </Fragment>
            ))}
          </View>

          <Pressable accessibilityRole="button" onPress={onClose} style={styles.close}>
            <Text style={styles.closeText}>Fechar</Text>
          </Pressable>
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: { flex: 1, justifyContent: "flex-end", backgroundColor: colors.overlay.modal },
  sheet: {
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    marginBottom: 12,
    borderRadius: 2,
    alignSelf: "center",
    backgroundColor: colors.border.default,
  },
  title: { ...typography.h6, ...fontVariants.inter.bold, color: colors.text.primary },
  subtitle: {
    ...typography.p,
    ...fontVariants.inter.regular,
    marginTop: 4,
    color: colors.text.subtle,
  },
  card: {
    marginTop: 12,
    paddingHorizontal: 15,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 14, paddingVertical: 14 },
  pressed: { opacity: 0.7 },
  texts: { flex: 1 },
  label: { ...fontVariants.inter.medium, fontSize: 16, color: colors.text.primary },
  danger: { color: colors.palette.red[700] },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    marginTop: 2,
    color: colors.text.subtle,
  },
  close: { alignItems: "center", paddingVertical: 16 },
  closeText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
});
