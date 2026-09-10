import { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, radii, spacing, typography } from "@/theme";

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
          name={isOpen ? "arrow-up" : "arrow-down"}
          size={20}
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
    borderRadius: radii.r16,
    backgroundColor: "transparent",
  },
  openContainer: { backgroundColor: colors.surface.tintStrong },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: spacing.md,
    minHeight: 46,
    paddingVertical: spacing.lg,
    paddingHorizontal: spacing.lg,
  },
  question: {
    ...typography.h6,
    ...fontVariants.montserrat.semiBold,
    flex: 1,
    color: colors.text.black,
  },
  answerContainer: { gap: spacing.sm, paddingHorizontal: 13, paddingBottom: 13 },
  answer: {
    ...typography.body,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
  },
  link: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
});
