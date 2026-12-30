import { Linking, Pressable, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import BottomSheet from "@/components/ui/BottomSheet";
import Icon from "@/components/ui/Icon";
import {
  ATTACH_SHEET_TITLE,
  ATTACH_SOON_LABEL,
  ATTACH_SOON_NOTE,
  NOT_NOW_LABEL,
  OPEN_SETTINGS_LABEL,
  PERMISSION_TEXTS,
} from "@/features/chat/attachment-model";
import { colors, fontVariants } from "@/theme";

/**
 * Folha "Anexar" (SPEC-029, T029, T038; CHAT 29.01): câmera, galeria,
 * documento e áudio, na ordem do frame. A opção que o ambiente ainda não
 * aceita fica esmaecida, com o selo "Em breve", e não responde ao toque
 * (cenários 2.1 e 3.1); com documento e áudio nessa situação, o rodapé avisa.
 *
 * @param {{ visible: boolean, options: { id: string, title: string, description: string,
 *   icon: string, available: boolean }[], showsSoonNote?: boolean,
 *   onSelect: (id: string) => void, onClose: () => void, onDismiss?: () => void }} props
 */
export default function AttachMenu({ visible, options = [], showsSoonNote = false, onSelect, onClose, onDismiss }) {
  return (
    <BottomSheet
      footer={showsSoonNote ? <Text style={styles.note}>{ATTACH_SOON_NOTE}</Text> : null}
      onClose={onClose}
      onDismiss={onDismiss}
      title={ATTACH_SHEET_TITLE}
      titleInset={false}
      visible={visible}
    >
      <View style={styles.list}>
        {options.map((option) => (
          <Pressable
            accessibilityHint={option.available ? undefined : ATTACH_SOON_LABEL}
            accessibilityLabel={`${option.title}. ${option.description}`}
            accessibilityRole="button"
            accessibilityState={{ disabled: !option.available }}
            disabled={!option.available}
            key={option.id}
            onPress={() => onSelect?.(option.id)}
            style={({ pressed }) => [styles.option, pressed && styles.pressed]}
            testID={`attach-option-${option.id}`}
          >
            <View style={[styles.iconCircle, !option.available && styles.iconCircleDisabled]}>
              <Icon
                color={option.available ? colors.palette.primary[600] : colors.palette.grey[400]}
                name={option.icon}
                size={20}
              />
            </View>
            <View style={styles.texts}>
              <Text style={[styles.title, !option.available && styles.titleDisabled]}>{option.title}</Text>
              <Text style={styles.description}>{option.description}</Text>
            </View>
            {!option.available ? (
              <View style={styles.badge} testID={`attach-soon-${option.id}`}>
                <Text style={styles.badgeText}>{ATTACH_SOON_LABEL}</Text>
              </View>
            ) : null}
          </Pressable>
        ))}
      </View>
    </BottomSheet>
  );
}

/**
 * Pop-up da permissão negada (CHAT 29.12, câmera e galeria; CHAT 29.13,
 * microfone): o caminho nos ajustes do celular, "Abrir ajustes do celular" e
 * "Agora não".
 *
 * @param {{ kind: "camera" | "microphone" | null, onClose: () => void }} props
 */
export function AttachPermissionModal({ kind, onClose }) {
  const texts = kind ? PERMISSION_TEXTS[kind] : null;

  return (
    <AppModal
      description={texts?.description}
      iconBackgroundColor={colors.surface.tintStrong}
      iconColor={colors.palette.primary[600]}
      iconName={texts?.icon}
      iconSize={32}
      onRequestClose={onClose}
      primaryAction={{
        label: OPEN_SETTINGS_LABEL,
        onPress: () => {
          onClose?.();
          Linking.openSettings().catch(() => {});
        },
      }}
      secondaryAction={{ label: NOT_NOW_LABEL, onPress: () => onClose?.() }}
      title={texts?.title}
      variant="frame"
      visible={Boolean(texts)}
    />
  );
}

// Medidas do CHAT 29.01.
const styles = StyleSheet.create({
  list: { gap: 6 },
  option: {
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
    minHeight: 68,
    paddingVertical: 12,
    paddingHorizontal: 4,
  },
  pressed: { opacity: 0.72 },
  iconCircle: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  iconCircleDisabled: { backgroundColor: colors.palette.grey[100] },
  texts: { flex: 1, gap: 2 },
  title: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  titleDisabled: { color: colors.palette.grey[500] },
  description: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  badge: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 6,
    backgroundColor: colors.palette.grey[100],
  },
  badgeText: {
    fontSize: 11,
    lineHeight: 16,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[600],
  },
  note: {
    textAlign: "center",
    fontSize: 13,
    lineHeight: 18,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
