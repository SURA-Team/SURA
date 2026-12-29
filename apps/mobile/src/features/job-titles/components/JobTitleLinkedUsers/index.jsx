import { Pressable, StyleSheet, Text, View } from "react-native";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PersonRow from "@/components/ui/PersonRow";
import { formatCount } from "@/features/job-titles/job-title-counts";
import { colors, fontVariants } from "@/theme";

const UNAVAILABLE_MESSAGE = "Não foi possível carregar os colaboradores agora.";
// O link tem só a linha do texto; a área de toque passa de 44.
const SHOW_ALL_HIT_SLOP = { top: 12, bottom: 12, left: 12, right: 8 };

/**
 * "Colaboradores vinculados" do detalhe do cargo (CARG 11.03 e 11.04;
 * SPEC-011, FR-015). `linkedUsers` `null` é o Serviço de Usuários fora;
 * ausente, quem consulta não pode ver usuários, e a seção não aparece (FR-017).
 *
 * Sem ninguém para mostrar, a seção também não aparece: esse estado não tem
 * frame ("Telas a desenhar" da spec).
 */
export default function JobTitleLinkedUsers({ linkedUsers, onRetry, onShowAll }) {
  if (linkedUsers === undefined) return null;

  const isUnavailable = linkedUsers === null;
  const items = linkedUsers?.items ?? [];
  const totalCount = linkedUsers?.totalCount;
  if (!isUnavailable && items.length === 0 && !totalCount) return null;

  // Sem o total (permissão só com escopo), o botão aparece sem o número.
  const showAllLabel =
    totalCount === undefined ? "Ver todos" : `Ver todos (${formatCount(totalCount)})`;

  return (
    <Card variant={CARD_VARIANTS.FRAME}>
      <View style={styles.content}>
        <View style={styles.header}>
          <Text accessibilityRole="header" style={styles.title}>
            Colaboradores vinculados
          </Text>
          {isUnavailable ? null : (
            <Pressable
              accessibilityHint="Abre a lista de usuários com este cargo"
              accessibilityRole="button"
              hitSlop={SHOW_ALL_HIT_SLOP}
              onPress={onShowAll}
              style={({ pressed }) => pressed && styles.pressed}
            >
              <Text style={styles.showAll}>{showAllLabel}</Text>
            </Pressable>
          )}
        </View>
        {isUnavailable ? (
          <InlineAlert
            action={{ label: "Tentar novamente", onPress: onRetry }}
            icon="alert-triangle"
            style={styles.alert}
            title={UNAVAILABLE_MESSAGE}
            titleStyle={styles.alertText}
            tone={ALERT_TONES.WARNING}
          />
        ) : (
          <View>
            {items.map((person, index) => (
              <View key={person.id}>
                {index > 0 ? <View style={styles.divider} /> : null}
                <PersonRow name={person.name} subtitle={person.propertyName} />
              </View>
            ))}
          </View>
        )}
      </View>
    </Card>
  );
}

const styles = StyleSheet.create({
  content: { gap: 12 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  title: {
    ...fontVariants.inter.bold,
    flexShrink: 1,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  showAll: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  pressed: { opacity: 0.7 },
  // CARG 11.03: 12 entre cada pessoa e o traço.
  divider: { height: 1, marginVertical: 12, backgroundColor: colors.palette.grey[200] },
  // CARG 11.04: sem borda, raio 12 e texto de 13 na cor do aviso.
  alert: { borderWidth: 0, borderRadius: 12 },
  alertText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.warningText,
  },
});
