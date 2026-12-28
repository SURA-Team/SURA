import { useCallback } from "react";
import { StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import PageHeading from "@/components/ui/PageHeading";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants } from "@/theme";

function ChangeRow({ label, value, strong }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text style={[styles.rowValue, strong && styles.rowValueStrong]}>{value}</Text>
    </View>
  );
}

/**
 * "Ver alterações" do conflito de edição (HIST 12.22 e 12.23; SPEC-012, história
 * 4): os campos que a outra pessoa mudou, com o valor de quando a edição foi
 * aberta e o da versão atual (`describePropertyChanges`), e as escolhas de
 * revisar as próprias mudanças sobre a versão mais nova ou descartá-las. A tela
 * não mostra quem alterou nem quando (FR-015).
 *
 * @param {{ field: string, label: string, before?: string, after?: string,
 *   summary?: string }[]} [changes] campos alterados. Ausente, sem `isLoading`,
 *   a versão atual não carregou (HIST 12.23).
 * @param {boolean} [isLoading] a nova tentativa está em andamento.
 * @param {() => void} onBack volta à edição, com o que foi digitado.
 * @param {() => void} onRetry lê a versão atual de novo.
 */
export default function PropertyChangesView({
  changes,
  isLoading = false,
  onBack,
  onRetry,
  onReview,
  onDiscard,
}) {
  useHardwareBack(
    useCallback(() => {
      onBack();
      return true;
    }, [onBack]),
  );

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
          variant="frame"
        />

        {/* Sem frame: o carregamento da propriedade (PROP 05.13). */}
        {isLoading ? <SkeletonList count={1} label="Carregando a propriedade…" /> : null}

        {!changes && !isLoading ? (
          <StateCard
            action={{ label: "Tentar novamente", onPress: onRetry }}
            description="Confira sua internet e tente novamente."
            icon="alert-triangle"
            title="Não foi possível carregar a versão atual"
            tone={STATE_CARD_TONES.WARNING}
            variant="frame"
          />
        ) : null}

        {changes?.length > 0 ? (
          <Card>
            <View style={styles.changes}>
              {changes.map((change) => (
                <View key={change.field} style={styles.change}>
                  <Text style={styles.fieldLabel}>{change.label}</Text>
                  <View style={styles.values}>
                    {change.summary ? (
                      <Text style={styles.summary}>{change.summary}</Text>
                    ) : (
                      <>
                        <ChangeRow label="Quando você abriu" value={change.before} />
                        <ChangeRow label="Versão atual" strong value={change.after} />
                      </>
                    )}
                  </View>
                </View>
              ))}
            </View>
          </Card>
        ) : null}

        {changes ? (
          <Text style={styles.footnote}>
            Escolha como continuar. Suas mudanças ainda não foram salvas.
          </Text>
        ) : null}
      </KeyboardAwareScrollView>

      <View style={styles.actionBar}>
        <View style={styles.actions}>
          {changes ? (
            <Button
              label="Revisar com a versão mais nova"
              onPress={onReview}
              size={BUTTON_SIZES.LARGE}
              style={styles.action}
            />
          ) : null}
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
  changes: { gap: 12 },
  change: { gap: 12 },
  fieldLabel: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
    textTransform: "uppercase",
  },
  values: {
    gap: 8,
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  row: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  rowValue: {
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[600],
  },
  rowValueStrong: { color: colors.palette.grey[900] },
  summary: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[900],
  },
  footnote: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  actionBar: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  actions: { width: "100%", maxWidth: 720, alignSelf: "center", gap: 8 },
  action: { borderRadius: 12 },
  discard: { borderWidth: 1.5, borderColor: colors.palette.red[700] },
  discardText: { color: colors.palette.red[700] },
});
