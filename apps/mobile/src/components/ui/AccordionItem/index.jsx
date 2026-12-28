import { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export default function AccordionItem({
  question,
  answer,
  linkLabel,
  onLinkPress,
  initiallyOpen = false,
}) {
  const [isOpen, setIsOpen] = useState(initiallyOpen);

  return (
    <View style={[styles.container, isOpen && styles.openContainer]}>
      <TouchableOpacity
        activeOpacity={0.7}
        accessibilityRole="button"
        accessibilityState={{ expanded: isOpen }}
        onPress={() => setIsOpen((current) => !current)}
        style={styles.header}
      >
        <Text style={styles.question}>{question}</Text>
        <Icon
          name={isOpen ? "chevron-up" : "chevron-down"}
          size={16}
          color={colors.brand.primary}
        />
      </TouchableOpacity>
      {isOpen ? (
        <View style={styles.answerContainer}>
          <Text style={styles.answer}>{answer}</Text>
          {linkLabel ? (
            <TouchableOpacity activeOpacity={0.7} onPress={onLinkPress}>
              <Text style={styles.link}>{linkLabel}</Text>
            </TouchableOpacity>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    overflow: "hidden",
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    borderRadius: 16,
    backgroundColor: "transparent",
  },
  openContainer: { backgroundColor: colors.surface.tintStrong },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
    minHeight: 46,
    paddingVertical: 16,
    paddingHorizontal: 16,
  },
  question: {
    ...fontVariants.inter.semiBold,
    fontSize: 15,
    lineHeight: 22,
    flex: 1,
    color: colors.text.black,
  },
  answerContainer: { gap: 12, marginTop: -4, paddingHorizontal: 16, paddingBottom: 16 },
  answer: {
    ...typography.body,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  link: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
});
