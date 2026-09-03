import { Alert, ScrollView, StyleSheet, View } from "react-native";
import BrandHeader from "../components/BrandHeader";
import HeroContent from "../components/HeroContent";
import ScreenBackground from "../components/ScreenBackground";

export default function HomeScreen() {
  return (
    <ScreenBackground>
      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
      >
        <View style={styles.container}>
          <BrandHeader />
          <HeroContent onContinue={() => Alert.alert("Pressed!")} />
        </View>
      </ScrollView>
    </ScreenBackground>
  );
}

const styles = StyleSheet.create({
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    paddingTop: 55,
    paddingHorizontal: 24,
  },
  container: {
    flex: 1,
    justifyContent: "space-between",
  },
});
