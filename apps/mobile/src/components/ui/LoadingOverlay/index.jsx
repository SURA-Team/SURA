import { Modal, StyleSheet, View } from "react-native";
import Loading from "@/components/ui/Loading";
import { colors } from "@/theme";

export default function LoadingOverlay({
  visible,
  accessibilityLabel = "Carregando",
}) {
  return (
    <Modal
      animationType="fade"
      navigationBarTranslucent
      onRequestClose={() => {}}
      statusBarTranslucent
      transparent
      visible={visible}
    >
      <View style={styles.overlay}>
        <Loading accessibilityLabel={accessibilityLabel} />
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.overlay.loading,
  },
});
