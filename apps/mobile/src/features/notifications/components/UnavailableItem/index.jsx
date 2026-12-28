import { StyleSheet } from "react-native";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import { fontVariants } from "@/theme";

export const UNAVAILABLE_ITEM_TEXTS = Object.freeze({
  title: "Este item não está mais disponível",
  description:
    "Ele pode ter sido apagado, ou você não tem mais acesso a ele. O aviso continua na central.",
  action: "Voltar para as notificações",
});

/**
 * Item aberto pelo aviso que a pessoa não pode mais ver (NOTIF 40.10), genérico
 * para convite, arquivo e foto. O aviso continua na central.
 */
export default function UnavailableItem({ onBackToCenter, style }) {
  return (
    <StateCard
      action={{
        label: UNAVAILABLE_ITEM_TEXTS.action,
        onPress: onBackToCenter,
        textStyle: styles.actionText,
      }}
      description={UNAVAILABLE_ITEM_TEXTS.description}
      icon="lock"
      style={style}
      title={UNAVAILABLE_ITEM_TEXTS.title}
      titleStyle={styles.title}
      tone={STATE_CARD_TONES.BRAND}
      variant="frame"
    />
  );
}

const styles = StyleSheet.create({
  title: { ...fontVariants.inter.semiBold, lineHeight: 22 },
  actionText: { fontSize: 15 },
});
