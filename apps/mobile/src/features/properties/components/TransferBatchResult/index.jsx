import { ScrollView, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import ProgressBar from "@/components/ui/ProgressBar";
import {
  BATCH_CONCLUSION,
  TRANSFER_STATUS,
  concludeBatch,
  countByStatus,
} from "@/features/properties/collaborator-transfer-model";
import {
  collaboratorName,
  completedTexts,
  incompleteTexts,
} from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import { colors, fontVariants } from "@/theme";

/**
 * Andamento do envio (PROP 18.19). A quantidade e a porcentagem são as de quem já
 * teve resposta: 100% só aparece quando não falta ninguém.
 */
export function TransferBatchProgress({ results }) {
  const total = results.length;
  const done = total - countByStatus(results, TRANSFER_STATUS.PENDING);

  return (
    <ScrollView
      contentContainerStyle={[transferStepStyles.content, styles.content]}
      style={transferStepStyles.screen}
    >
      <PageHeading title="Transferindo colaboradores" variant="frame" />
      <View style={[transferStepStyles.card, styles.progressCard]}>
        <View accessibilityLiveRegion="polite" style={styles.progressRow}>
          <Text style={styles.progressText}>{`Transferindo ${done} de ${total}…`}</Text>
          <Text style={[styles.progressText, styles.percent]}>
            {`${Math.round((done / total) * 100)}%`}
          </Text>
        </View>
        <ProgressBar max={total} style={styles.progressBar} value={done} />
        <Text style={transferStepStyles.hint}>
          Não feche esta tela. Os colaboradores são transferidos um por vez.
        </Text>
      </View>
    </ScrollView>
  );
}

function TransferredRow({ item, destinationName, divided }) {
  const name = collaboratorName(item);

  return (
    <View style={[styles.person, divided && transferStepStyles.divided]}>
      <Avatar colored name={name} size={32} />
      <View style={styles.personTexts}>
        <Text numberOfLines={1} style={styles.personName}>
          {name}
        </Text>
        <Text numberOfLines={1} style={transferStepStyles.hint}>
          {`Agora em ${destinationName}`}
        </Text>
      </View>
      <Icon color={colors.status.successText} name="check-circle" size={20} />
    </View>
  );
}

/**
 * Conclusão do lote. Com todos transferidos, é o PROP 18.20. Senão, a tela diz
 * quantos foram confirmados e leva à lista recarregada: a relação de quem não
 * foi, o motivo e a nova tentativa são das histórias 3 e 5 (PROP 18.21 a 18.23).
 */
export default function TransferBatchResult({
  batch,
  results,
  originName,
  onBackToProperty,
  onBackToList,
}) {
  const { items, destination } = batch;
  const conclusion = concludeBatch(results);
  const isCompleted = conclusion === BATCH_CONCLUSION.COMPLETED;
  const { title, description } = isCompleted
    ? completedTexts(items, destination.name)
    : incompleteTexts({
        transferredCount: countByStatus(results, TRANSFER_STATUS.TRANSFERRED),
        total: items.length,
        originName,
        isInterrupted: conclusion === BATCH_CONCLUSION.INTERRUPTED,
      });

  return (
    <ScrollView
      contentContainerStyle={[transferStepStyles.content, styles.content, styles.result]}
      showsVerticalScrollIndicator={false}
      style={transferStepStyles.screen}
    >
      <View accessibilityLiveRegion="polite" style={[transferStepStyles.card, styles.resultCard]}>
        <View style={[styles.circle, !isCompleted && styles.circleWarning]}>
          <Icon
            color={isCompleted ? colors.status.successText : colors.palette.yellow[800]}
            name={isCompleted ? "check-circle" : "alert"}
            size={32}
          />
        </View>
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        <Text style={styles.description}>{description}</Text>

        {isCompleted ? (
          <>
            <Text accessibilityRole="header" style={styles.section}>
              {`TRANSFERIDOS (${items.length})`}
            </Text>
            <View style={[transferStepStyles.list, styles.people]}>
              {items.map((item, index) => (
                <TransferredRow
                  destinationName={destination.name}
                  divided={index > 0}
                  item={item}
                  key={item.id}
                />
              ))}
            </View>
          </>
        ) : (
          <Button
            label="Voltar para a lista"
            onPress={onBackToList}
            size={BUTTON_SIZES.LARGE}
            style={styles.button}
            textStyle={styles.buttonText}
          />
        )}
        <Button
          buttonStyle={isCompleted ? BUTTON_STYLES.PRIMARY : BUTTON_STYLES.OUTLINE}
          label="Voltar para a propriedade"
          onPress={onBackToProperty}
          size={BUTTON_SIZES.LARGE}
          style={[styles.button, !isCompleted && styles.outlineButton]}
          textStyle={styles.buttonText}
        />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { paddingBottom: 24 },
  progressCard: { gap: 8 },
  progressRow: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  progressText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[900],
  },
  percent: { color: colors.brand.primary },
  progressBar: { height: 8, borderRadius: 4, backgroundColor: colors.palette.grey[100] },
  result: { paddingTop: 24 },
  resultCard: { alignItems: "center", padding: 24, gap: 14 },
  circle: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.status.successBackground,
  },
  circleWarning: { backgroundColor: colors.palette.yellow[50] },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  description: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  section: {
    ...fontVariants.inter.semiBold,
    alignSelf: "stretch",
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.successText,
  },
  people: { alignSelf: "stretch" },
  person: { minHeight: 64, paddingVertical: 12, flexDirection: "row", alignItems: "center", gap: 12 },
  personTexts: { flex: 1, minWidth: 0, gap: 2 },
  personName: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  button: { borderRadius: 12 },
  outlineButton: { borderWidth: 1.5 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 23 },
});
