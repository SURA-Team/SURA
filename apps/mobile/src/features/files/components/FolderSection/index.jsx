import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import FolderList from "@/features/files/components/FolderList";
import { groupFoldersByOwner } from "@/features/files/folder-model";
import { colors, fontVariants } from "@/theme";

/**
 * Seção "Pastas · N" do início de Arquivos e do conteúdo da pasta (ARQ 02.01 e
 * 02.02). Na visão da Diretoria (`groupByOwner`), as pastas vêm agrupadas pela
 * unidade dona (ARQ 02.08). A falha da lista de pastas não esconde os arquivos: a
 * seção mostra o próprio erro, com "Tentar novamente".
 */
export default function FolderSection({
  folders,
  totalItems,
  state,
  groupByOwner = false,
  showOwner = true,
  hasMore = false,
  loadingMore = false,
  onLoadMore,
  onOpen,
  onRetry,
}) {
  if (state === "error") {
    return (
      <StateCard
        action={{ label: "Tentar novamente", onPress: onRetry }}
        description="Confira sua internet e tente novamente."
        icon="alert-circle"
        title="Não foi possível carregar as pastas"
        tone={STATE_CARD_TONES.WARNING}
      />
    );
  }
  if (state !== "ready" || !folders.length) return null;

  const more = hasMore ? (
    <Button
      buttonStyle={BUTTON_STYLES.OUTLINE}
      label="Mostrar mais pastas"
      loading={loadingMore}
      onPress={onLoadMore}
      size={BUTTON_SIZES.LARGE}
    />
  ) : null;

  if (groupByOwner) {
    return (
      <View style={styles.section}>
        {groupFoldersByOwner(folders).map((group) => (
          <View key={group.key} style={styles.section}>
            <Text accessibilityRole="header" style={styles.groupTitle}>
              {`${group.label} · ${group.folders.length}`}
            </Text>
            <FolderList folders={group.folders} onOpen={onOpen} showOwner={false} />
          </View>
        ))}
        {more}
      </View>
    );
  }

  return (
    <View style={styles.section}>
      <Text accessibilityRole="header" style={styles.title}>{`Pastas · ${totalItems}`}</Text>
      <FolderList folders={folders} onOpen={onOpen} showOwner={showOwner} />
      {more}
    </View>
  );
}

const styles = StyleSheet.create({
  section: { gap: 16 },
  title: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20, color: colors.palette.grey[900] },
  groupTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    letterSpacing: 0.4,
    color: colors.palette.grey[600],
  },
});
