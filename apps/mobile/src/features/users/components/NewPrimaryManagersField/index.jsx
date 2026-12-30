import { StyleSheet, Text, View } from "react-native";
import FieldError, { FIELD_ERROR_TONES } from "@/components/ui/FieldError";
import FormSection from "@/components/ui/FormSection";
import { FIELD_APPEARANCES, fieldStyles } from "@/components/ui/TextField";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import { NEW_PRIMARY_MESSAGES } from "@/features/users/new-primary-managers";
import { colors, fontVariants } from "@/theme";

/** "1 responsável" ou "2 responsáveis". */
function formatCount(count) {
  return count === 1 ? "1 responsável" : `${count} responsáveis`;
}

/**
 * Escolha do novo principal (SPEC-013, T078; PROP 13.24, 13.25 e 13.27; na
 * inativação, também USR 15.56 e 15.57): um bloco por propriedade em que a
 * pessoa é a principal, com os responsáveis que ficam na lista de responsáveis.
 * O escolhido leva o selo "Principal", e os demais, "Tornar principal"; não há
 * "x", porque a lista não muda aqui. Cada pessoa mostra o nome e, abaixo,
 * "cargo · propriedade", quando o 409 os traz (research D10).
 *
 * - Na inativação, cada bloco é um cartão, com o título "Novo principal da
 *   propriedade <nome>" e a orientação.
 * - Na transferência (`compact`, PROP 13.27), o pop-up já explica a troca: o
 *   bloco só tem "Responsáveis que ficam" e o contador.
 *
 * @param {{ propertyId: string, propertyName: string, remainingManagers: object[] }[]} blocks
 * @param {{ [propertyId: string]: string }} choices quem foi escolhido em cada propriedade.
 * @param {(propertyId: string, userId: string) => void} onChoose
 * @param {string} userName quem está sendo inativado ou transferido.
 * @param {string} verb "inativar" ou "transferir", para a mensagem do PROP 13.25.
 * @param {boolean} [compact] o bloco da transferência.
 * @param {boolean} [showErrors] marca os blocos sem escolha com a mensagem do PROP 13.25.
 * @param {boolean} [disabled] durante o envio.
 */
export default function NewPrimaryManagersField({
  blocks,
  choices,
  onChoose,
  userName,
  verb,
  compact = false,
  showErrors = false,
  disabled = false,
}) {
  return (
    <View
      pointerEvents={disabled ? "none" : "auto"}
      style={compact ? styles.compactBlocks : styles.blocks}
    >
      {blocks.map((block) => {
        const chosen = choices?.[block.propertyId];
        const invalid = showErrors && !chosen;
        const title = NEW_PRIMARY_MESSAGES.title(block.propertyName);
        const managers = block.remainingManagers.map((manager) => ({
          ...manager,
          primary: manager.id === chosen,
        }));
        const choice = (
          <>
            <PropertyManagersList
              invalid={invalid}
              managers={managers}
              onSetPrimary={(userId) => onChoose(block.propertyId, userId)}
            />
            {invalid ? (
              <FieldError
                message={NEW_PRIMARY_MESSAGES.required(block.propertyName, userName, verb)}
                tone={FIELD_ERROR_TONES.FRAME}
              />
            ) : null}
          </>
        );

        return compact ? (
          <View accessibilityLabel={title} key={block.propertyId} style={styles.compactBlock}>
            <View style={styles.header}>
              <Text style={[fieldStyles.label, styles.label]}>
                {NEW_PRIMARY_MESSAGES.remainingTitle}
              </Text>
              <Text style={styles.count}>{formatCount(managers.length)}</Text>
            </View>
            {choice}
          </View>
        ) : (
          <FormSection
            appearance={FIELD_APPEARANCES.FRAME}
            description={NEW_PRIMARY_MESSAGES.hint(userName, block.propertyName)}
            key={block.propertyId}
            title={title}
          >
            {choice}
          </FormSection>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  blocks: { gap: 16 },
  compactBlocks: { gap: 20 },
  compactBlock: { gap: 8 },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  // PROP 13.27: rótulo em 13, sem espaçamento entre as letras, e a contagem
  // em cinza 500.
  label: {
    marginBottom: 0,
    fontSize: 13,
    lineHeight: 19,
    letterSpacing: 0,
    color: colors.palette.grey[600],
  },
  count: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
