import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import PageHeading from "@/components/ui/PageHeading";
import { colors, fontVariants, typography } from "@/theme";

function ChangeRow({ label, value, strong }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={[styles.rowValue, strong && styles.rowValueStrong]}>{value}</Text>
    </View>
  );
}

/**
 * "Ver alterações" do conflito de edição (PROP 05.40; SPEC-005, FR-021 e D10):
 * os campos que a outra pessoa mudou, com "Antes" e "Agora"
 * (`describePropertyChanges`), e as escolhas de revisar as próprias mudanças
 * sobre a versão mais nova ou descartá-las. A tela não mostra quem alterou nem
 * quando (FR-021).
 *
 * @param {{ field: string, label: string, before?: string, after?: string,
 *   summary?: string }[]} changes campos alterados.
 */
export default function PropertyChangesView({ changes, onBack, onReview, onDiscard }) {
  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={styles.content}
        extraBottomInset={24}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          backAccessibilityLabel="Voltar para a edição"
          onBack={onBack}
          subtitle="Campos que outra pessoa mudou depois que você abriu a edição."
          title="Ver alterações"
        />

        {changes.length > 0 ? (
          <Card>
            <View style={styles.changes}>
              {changes.map((change) => (
                <View key={change.field} style={styles.change}>
                  <Text style={styles.fieldLabel}>{change.label}</Text>
                  <View style={styles.values}>
                    {change.summary ? (
                      <Text style={styles.rowValueStrong}>{change.summary}</Text>
                    ) : (
                      <>
                        <ChangeRow label="Antes" value={change.before} />
                        <ChangeRow label="Agora" strong value={change.after} />
                      </>
                    )}
                  </View>
                </View>
              ))}
            </View>
          </Card>
        ) : null}

        <Text style={styles.footnote}>
          Escolha como continuar. Suas mudanças ainda não foram salvas.
        </Text>
      </KeyboardAwareScrollView>

      <View style={styles.actionBar}>
        <View style={styles.actions}>
          <Button
            label="Revisar com a versão mais nova"
            onPress={onReview}
            size={BUTTON_SIZES.LARGE}
            style={styles.action}
          />
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Descartar minhas alterações"
            onPress={onDiscard}
            size={BUTTON_SIZES.LARGE}
            style={[styles.action, styles.discard]}
            textStyle={styles.discardText}
          />
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    paddingBottom: 20,
    gap: 16,
  },
  changes: { gap: 16 },
  change: { gap: 8 },
  fieldLabel: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
    textTransform: "uppercase",
  },
  values: {
    gap: 6,
    padding: 12,
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  row: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  rowLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  rowValue: {
    ...typography.small,
    ...fontVariants.inter.regular,
    flexShrink: 1,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
  rowValueStrong: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  actions: { width: "100%", maxWidth: 720, alignSelf: "center", gap: 8 },
  action: { borderRadius: 12 },
  discard: { borderColor: colors.palette.red[700] },
  discardText: { color: colors.palette.red[900] },
});
