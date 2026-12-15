import { StyleSheet, Text, View } from "react-native";
import Loading from "@/components/ui/Loading";
import { colors, fontVariants } from "@/theme";

/**
 * Área do PDF e a contagem "Página X de N" abaixo dela (ARQ 01.24). Enquanto o
 * documento não abre, mostra o carregamento sobre a área.
 */
export default function PdfFrame({ position, children }) {
  return (
    <View style={styles.container}>
      <View style={styles.area}>
        {children}
        {position ? null : (
          <View style={styles.loading}>
            <Loading accessibilityLabel="Carregando arquivo" size={28} variant="spinner" />
          </View>
        )}
      </View>
      {position ? (
        <Text accessibilityLiveRegion="polite" style={styles.position}>
          {`Página ${position.page} de ${position.pages}`}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  area: {
    height: 360,
    borderRadius: 12,
    overflow: "hidden",
    backgroundColor: colors.palette.primary[50],
  },
  loading: {
    ...StyleSheet.absoluteFill,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.primary[50],
  },
  position: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
});
