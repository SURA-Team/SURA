import { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import Icon from "../Icon";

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
          color="#4A45C0"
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
    borderColor: "#DEDAFF",
    borderRadius: 16,
    backgroundColor: "transparent",
  },
  openContainer: { backgroundColor: "#F1F0FF" },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 10,
    minHeight: 46,
    paddingVertical: 16,
    paddingHorizontal: 16,
  },
  question: {
    flex: 1,
    color: "#000",
    fontFamily: "Montserrat_600SemiBold",
    fontSize: 15,
    lineHeight: 22,
  },
  answerContainer: { gap: 8, paddingHorizontal: 13, paddingBottom: 13 },
  answer: {
    color: "#4D5461",
    fontFamily: "Montserrat_400Regular",
    fontSize: 14,
    lineHeight: 20,
  },
  link: {
    color: "#4A45C0",
    fontFamily: "Montserrat_500Medium",
    fontSize: 14,
    textDecorationLine: "underline",
  },
});
