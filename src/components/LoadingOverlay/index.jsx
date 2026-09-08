import { Modal, StyleSheet, View } from "react-native";
import Loading from "../Loading";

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
    backgroundColor: "rgba(14, 13, 32, 0.68)",
  },
});
