import { StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import ToggleSwitch from "@/components/ui/ToggleSwitch";
import { colors, fontVariants } from "@/theme";

/**
 * "Usar o mesmo acesso da pasta" (ARQ 02.27 e 02.28; FR-014). Ligado, o arquivo
 * segue a pasta; desligado, tem acesso próprio. Quem não gere o acesso vê a chave
 * sem poder trocá-la; o servidor decide de novo (US2-c3).
 */
export default function FileAccessToggle({ folderName, followsFolder, disabled = false, onChange }) {
  return (
    <View style={styles.card}>
      <Icon color={colors.wireframe.stateWarningIcon} name="archive" size={20} />
      <View style={styles.texts}>
        <Text style={styles.title}>{`Usar o mesmo acesso da pasta ${folderName}`}</Text>
        <Text style={styles.subtitle}>
          {followsFolder ? "Quem acessa a pasta acessa este arquivo." : "Este arquivo tem acesso próprio."}
        </Text>
      </View>
      <ToggleSwitch
        accessibilityLabel={`Usar o mesmo acesso da pasta ${folderName}`}
        disabled={disabled}
        onChange={onChange}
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
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  texts: { flex: 1, gap: 2 },
  title: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 23, color: colors.palette.grey[900] },
  subtitle: { ...fontVariants.inter.regular, fontSize: 13, lineHeight: 19, color: colors.palette.grey[500] },
});
