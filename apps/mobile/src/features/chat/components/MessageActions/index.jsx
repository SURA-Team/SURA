import { Fragment, useContext } from "react";
import { Modal, Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

const NO_INSETS = Object.freeze({ top: 0, right: 0, bottom: 0, left: 0 });
// O aviso do topo fica logo abaixo do cabeçalho do app e da conversa, no lugar
// da faixa de sem conexão da tela, que ele cobre (CHAT 30.21).
const TOP_NOTICE_OFFSET = 164;

/**
 * Ações da mensagem no toque longo (SPEC-034, T015; CHAT 34.01 e 34.02): uma
 * folha na base da tela, com a mensagem escolhida logo acima, sobre o fundo
 * escurecido.
 *
 * O menu não conhece as ações: recebe uma lista de seções, e cada spec do Chat
 * preenche a sua (plano, N15). As seções aparecem na ordem recebida, com um
 * divisor entre elas; a nota de cada seção (como a de quem pode fixar, CHAT
 * 34.02) fica no fim da folha. Seção sem itens nem nota não aparece, e o menu
 * sem nenhum item não abre.
 *
 * Ao tocar num item, a folha fecha (`onClose`) e o item recebe a mensagem. O
 * item com `disabled` aparece esmaecido e não responde ao toque (como marcar
 * sem conexão, CHAT 34.18).
 *
 * SPEC-031 (T022 e T045): o selo da seção (`badge`), como o tempo restante
 * para editar e excluir (CHAT 31.01), fica no topo da folha, abaixo do
 * puxador; o item pode ter a cor própria do rótulo (`labelColor`, como
 * "Excluir" no CHAT 31.01). Os dois são opcionais: as seções da SPEC-034 não
 * mudam. O item indisponível que já vem em cinza (`dimmed: false`, como no
 * CHAT 31.11 e 31.15) não é esmaecido; sem a propriedade, o `disabled`
 * continua esmaecido.
 *
 * @param {object} props
 * @param {object | null} props.message mensagem escolhida; `null` fecha o menu.
 * @param {{ id: string, items?: { id: string, icon: string, iconColor?: string,
 *   label: string, labelColor?: string, description?: string, disabled?: boolean,
 *   dimmed?: boolean, onPress: (message) => void }[],
 *   badge?: { icon: string, text: string },
 *   note?: string }[]} props.sections
 * @param {import("react").ReactNode} [props.preview] a mensagem como aparece na conversa.
 * @param {import("react").ReactNode} [props.header] SPEC-030 (T026; CHAT 30.01):
 *   as reações rápidas, no topo da folha, abaixo do puxador. Com o cabeçalho,
 *   o menu abre mesmo sem item.
 * @param {string} [props.topNotice] SPEC-030 (CHAT 30.21): o aviso no topo da
 *   tela, como o de sem internet.
 * @param {() => void} props.onClose
 */
export default function MessageActions({ message, sections = [], preview, header, topNotice, onClose }) {
  // Sem o provedor (testes), a folha usa só o espaço do frame.
  const insets = useContext(SafeAreaInsetsContext) ?? NO_INSETS;
  const shown = sections.filter((section) => section.items?.length || section.note);
  const withItems = shown.filter((section) => section.items?.length);
  const notes = shown.map((section) => section.note).filter(Boolean);
  const badges = withItems.map((section) => section.badge).filter(Boolean);
  const visible = Boolean(message) && (withItems.length > 0 || Boolean(header));

  function choose(item) {
    onClose?.();
    item.onPress?.(message);
  }

  return (
    <Modal animationType="fade" onRequestClose={onClose} statusBarTranslucent transparent visible={visible}>
      <Pressable accessibilityLabel="Fechar ações da mensagem" onPress={onClose} style={styles.overlay}>
        {topNotice ? (
          <View accessibilityLiveRegion="polite" style={[styles.topNotice, { top: insets.top + TOP_NOTICE_OFFSET }]}>
            <Icon color={colors.surface.default} name="wifi-off" size={18} />
            <Text style={styles.topNoticeText}>{topNotice}</Text>
          </View>
        ) : null}
        {preview ? (
          <View pointerEvents="none" style={styles.preview}>
            {preview}
          </View>
        ) : null}
        {/* O toque dentro da folha não pode fechar o menu junto com o de fora. */}
        <Pressable
          accessibilityLabel="Ações da mensagem"
          accessibilityRole="menu"
          onPress={() => {}}
          style={[styles.sheet, { paddingBottom: Math.max(insets.bottom, 32) }]}
        >
          <View style={styles.handle} />
          {header}
          {badges.map((badge) => (
            <View accessibilityLiveRegion="polite" key={badge.text} style={styles.badge}>
              <Icon color={colors.palette.yellow[900]} name={badge.icon} size={16} />
              <Text style={styles.badgeText}>{badge.text}</Text>
            </View>
          ))}
          {withItems.map((section, index) => (
            <Fragment key={section.id}>
              {index > 0 ? <View style={styles.divider} /> : null}
              {section.items.map((item) => (
                <Pressable
                  accessibilityHint={item.description}
                  accessibilityLabel={item.label}
                  accessibilityRole="menuitem"
                  accessibilityState={item.disabled ? { disabled: true } : undefined}
                  disabled={Boolean(item.disabled)}
                  key={item.id}
                  onPress={() => choose(item)}
                  style={({ pressed }) => [styles.option, item.disabled && item.dimmed !== false && styles.disabled, pressed && styles.pressed]}
                >
                  <Icon color={item.iconColor ?? colors.palette.grey[900]} name={item.icon} size={20} />
                  <View style={styles.texts}>
                    <Text style={[styles.label, item.labelColor ? { color: item.labelColor } : null]}>
                      {item.label}
                    </Text>
                    {item.description ? <Text style={styles.description}>{item.description}</Text> : null}
                  </View>
                </Pressable>
              ))}
            </Fragment>
          ))}
          {notes.map((note) => (
            <Text key={note} style={styles.note}>
              {note}
            </Text>
          ))}
        </Pressable>
      </Pressable>
    </Modal>
  );
}

// Valores do CHAT 34.01 e 34.02.
const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(19, 25, 39, 0.5)",
  },
  preview: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 12,
    marginBottom: 12,
  },
  sheet: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    alignItems: "stretch",
    gap: 6,
    paddingHorizontal: 16,
    paddingTop: 10,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.surface.default,
  },
  handle: {
    width: 40,
    height: 4,
    alignSelf: "center",
    borderRadius: 2,
    backgroundColor: colors.palette.grey[300],
  },
  option: {
    minHeight: 44,
    flexDirection: "row",
    alignItems: "center",
    gap: 14,
    paddingHorizontal: 4,
    paddingVertical: 12,
  },
  texts: { flex: 1, gap: 2 },
  label: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
  description: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  note: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
    textAlign: "center",
  },
  // Selo da seção (SPEC-031, CHAT 31.01: "Prazo").
  badge: {
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: colors.palette.yellow[50],
  },
  badgeText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.palette.yellow[900],
  },
  // Aviso no topo da tela (SPEC-030, CHAT 30.21).
  topNotice: {
    position: "absolute",
    left: 12,
    right: 12,
    maxWidth: 696,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    // A mesma faixa de sem conexão da conversa (`OfflineBanner`).
    backgroundColor: colors.palette.grey[600],
  },
  topNoticeText: {
    flex: 1,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.surface.default,
  },
  pressed: { opacity: 0.72 },
  // Sem frame do item indisponível: o esmaecido dos botões desabilitados.
  disabled: { opacity: 0.45 },
});
