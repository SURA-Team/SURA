import { StyleSheet, Switch, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants } from "@/theme";

/**
 * "Usar o mesmo acesso da pasta" (ARQ 02.27 e 02.28; FR-014). Ligado, o arquivo
 * segue a pasta; desligado, tem acesso próprio. Quem não gere o acesso vê a chave
 * sem poder trocá-la; o servidor decide de novo (US2-c3).
 */
export default function FileAccessToggle({ folderName, followsFolder, disabled = false, onChange }) {
  return (
    <View style={styles.card}>
      <Icon color={colors.palette.yellow[700]} name="archive" size={20} />
      <View style={styles.texts}>
        <Text style={styles.title}>{`Usar o mesmo acesso da pasta ${folderName}`}</Text>
        <Text style={styles.subtitle}>
          {followsFolder ? "Quem acessa a pasta acessa este arquivo." : "Este arquivo tem acesso próprio."}
        </Text>
      </View>
      <Switch
        accessibilityLabel={`Usar o mesmo acesso da pasta ${folderName}`}
        disabled={disabled}
        onValueChange={onChange}
        thumbColor={colors.surface.default}
        trackColor={{ false: colors.palette.grey[300], true: colors.brand.primary }}
        value={followsFolder}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    padding: 16,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
  },
  texts: { flex: 1, gap: 2 },
  title: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.text.primary },
  subtitle: { ...fontVariants.inter.regular, fontSize: 13, color: colors.text.subtle },
});
