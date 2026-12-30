import { ScrollView, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import PageHeading from "@/components/ui/PageHeading";
import ProgressBar from "@/components/ui/ProgressBar";
import { describeReason } from "@/features/properties/collaborator-transfer-reasons";
import {
  BATCH_CONCLUSION,
  TRANSFER_STATUS,
  concludeBatch,
  countByStatus,
  STOP_CAUSE,
  stopCause,
  hasStaleRefusal,
} from "@/features/properties/collaborator-transfer-model";
import {
  collaboratorName,
  collaboratorRole,
  completedTexts,
  interruptedTexts,
  notProcessedText,
  partialTexts,
  refusedTexts,
} from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import { describeTransferWarnings } from "@/features/users/user-transfer";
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

/** Uma pessoa do resultado; quem não tem nome aparece com o cargo e o setor (DEC-109, q4). */
function PersonResult({ item, lines, transferred, divided }) {
  const name = collaboratorName(item);
  const details = item.name ? lines : [collaboratorRole(item), ...lines];

  return (
    <View style={[styles.person, divided && transferStepStyles.divided]}>
      <Avatar colored name={name} size={32} />
      <View style={styles.personTexts}>
        <Text numberOfLines={1} style={styles.personName}>
          {name}
        </Text>
        {details.filter(Boolean).map((line) => (
          <Text key={line} style={transferStepStyles.hint}>
            {line}
          </Text>
        ))}
      </View>
      <Icon
        color={transferred ? colors.status.successText : colors.wireframe.errorText}
        name={transferred ? "check-circle" : "x-circle"}
        size={20}
      />
    </View>
  );
}

/** Um grupo do resultado, com a quantidade; sem ninguém, não aparece. */
function PeopleSection({ title, people, transferred = false }) {
  if (people.length === 0) return null;

  return (
    <View style={styles.group}>
      <Text
        accessibilityRole="header"
        style={[styles.section, !transferred && styles.sectionRefused]}
      >
        {`${title} (${people.length})`}
      </Text>
      <View style={transferStepStyles.list}>
        {people.map(({ item, lines }, index) => (
          <PersonResult
            divided={index > 0}
            item={item}
            key={item.id}
            lines={lines}
            transferred={transferred}
          />
        ))}
      </View>
    </View>
  );
}

const CIRCLES = Object.freeze({
  success: { background: colors.status.successBackground, icon: colors.status.successText },
  warning: { background: colors.palette.yellow[50], icon: colors.palette.yellow[800] },
  danger: { background: colors.status.dangerBackground, icon: colors.wireframe.errorText },
});

/** Ícone e textos de cada conclusão (PROP 18.20 a 18.23). */
function headingOf({ conclusion, items, destination, results, transferredCount, originName, cause }) {
  switch (conclusion) {
    case BATCH_CONCLUSION.COMPLETED:
      return {
        circle: CIRCLES.success,
        icon: "check-circle",
        ...completedTexts(items, destination.name),
      };
    case BATCH_CONCLUSION.INTERRUPTED:
      return {
        circle: CIRCLES.warning,
        icon: cause === STOP_CAUSE.CONNECTION ? "wifi-off" : "alert-triangle",
        ...interruptedTexts(cause),
      };
    case BATCH_CONCLUSION.PARTIAL:
      return {
        circle: CIRCLES.warning,
        icon: "alert-triangle",
        ...partialTexts({ transferredCount, originName, staysInOrigin: !hasStaleRefusal(results) }),
      };
    default:
      return { circle: CIRCLES.danger, icon: "x-circle", ...refusedTexts(items.length) };
  }
}

/**
 * Conclusão do lote (SPEC-018, histórias 1, 3 e 5): todos transferidos (PROP
 * 18.20), parte (18.21), interrompido (18.22) ou ninguém (18.23). Quem não foi
 * aparece com o motivo, e "Tentar novamente" envia só essas pessoas.
 */
export default function TransferBatchResult({
  batch,
  results,
  originName,
  onRetry,
  onChangeDestination,
  onBackToProperty,
}) {
  const { items, destination } = batch;
  const conclusion = concludeBatch(results);
  const isCompleted = conclusion === BATCH_CONCLUSION.COMPLETED;
  const isInterrupted = conclusion === BATCH_CONCLUSION.INTERRUPTED;
  const cause = stopCause(results);
  const people = items.map((item, index) => ({ item, result: results[index] }));
  const transferred = people
    .filter(({ result }) => result.status === TRANSFER_STATUS.TRANSFERRED)
    .map(({ item, result }) => ({
      item,
      lines: [`Agora em ${destination.name}`, describeTransferWarnings(result.warnings, item)],
    }));
  const remaining = people
    .filter(({ result }) => result.status !== TRANSFER_STATUS.TRANSFERRED)
    .map(({ item, result }) => ({
      item,
      lines: [
        result.status === TRANSFER_STATUS.REFUSED
          ? describeReason(result.reason)
          : notProcessedText(result, cause),
      ],
    }));
  const { circle, icon, title, description } = headingOf({
    conclusion,
    items,
    destination,
    results,
    transferredCount: transferred.length,
    originName,
    cause,
  });

  return (
    <ScrollView
      contentContainerStyle={[transferStepStyles.content, styles.content, styles.result]}
      showsVerticalScrollIndicator={false}
      style={transferStepStyles.screen}
    >
      <View accessibilityLiveRegion="polite" style={[transferStepStyles.card, styles.resultCard]}>
        <View style={[styles.circle, { backgroundColor: circle.background }]}>
          <Icon color={circle.icon} name={icon} size={32} />
        </View>
        <Text accessibilityRole="header" style={styles.title}>
          {title}
        </Text>
        {description ? <Text style={styles.description}>{description}</Text> : null}

        <PeopleSection people={transferred} title="TRANSFERIDOS" transferred />
        <PeopleSection
          people={remaining}
          title={isInterrupted ? "AINDA NÃO TRANSFERIDOS" : "NÃO TRANSFERIDOS"}
        />

        {isCompleted ? null : (
          <Button
            label={
              conclusion === BATCH_CONCLUSION.REFUSED
                ? "Escolher outro destino"
                : `Tentar novamente (${remaining.length})`
            }
            onPress={conclusion === BATCH_CONCLUSION.REFUSED ? onChangeDestination : onRetry}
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
  },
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
  group: { alignSelf: "stretch", gap: 6 },
  section: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.successText,
  },
  sectionRefused: { color: colors.wireframe.errorText },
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
