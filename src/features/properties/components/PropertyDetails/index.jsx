import { Image } from "expo-image";
import { StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { getPropertyImageSource } from "@/features/properties/property-images";
import { canInactivateProperty } from "@/features/properties/property-inactivation";
import {
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} from "@/features/properties/property-presentation";
import { colors, fontVariants, shadows, typography } from "@/theme";

function StatusBadge({ status }) {
  const presentation = getPropertyStatusPresentation(status);

  return (
    <View
      accessibilityLabel={`Situação: ${presentation.label}`}
      style={[
        styles.statusBadge,
        { backgroundColor: presentation.background },
      ]}
    >
      <Text style={[styles.statusText, { color: presentation.color }]}>
        {presentation.label}
      </Text>
    </View>
  );
}

function SectionCard({ children, description, title }) {
  return (
    <View style={styles.card}>
      <View style={styles.sectionHeading}>
        <Text style={styles.sectionTitle}>{title}</Text>
        {description ? (
          <Text style={styles.sectionDescription}>{description}</Text>
        ) : null}
      </View>
      {children}
    </View>
  );
}

function DetailItem({ label, value }) {
  return (
    <View style={styles.detailItem}>
      <Text style={styles.detailLabel}>{label}</Text>
      <Text selectable style={styles.detailValue}>
        {value || "Não informado"}
      </Text>
    </View>
  );
}

function SummaryMetric({ label, value }) {
  return (
    <View style={styles.metric}>
      <Text numberOfLines={1} style={styles.metricValue}>
        {value}
      </Text>
      <Text style={styles.metricLabel}>{label}</Text>
    </View>
  );
}

function PropertyPhoto({ property }) {
  const source = getPropertyImageSource(property);

  if (!source) {
    return (
      <View
        accessibilityLabel={`Sem imagem cadastrada para ${property.name}`}
        style={styles.emptyPhoto}
      >
        <View style={styles.emptyPhotoIcon}>
          <Icon color={colors.brand.primary} name="building" size={34} />
        </View>
        <Text style={styles.emptyPhotoTitle}>Sem imagem cadastrada</Text>
        <Text style={styles.emptyPhotoDescription}>
          Esta propriedade ainda não possui uma foto de identificação.
        </Text>
      </View>
    );
  }

  return (
    <Image
      accessible
      accessibilityLabel={
        property.photoDescription || `Foto da propriedade ${property.name}`
      }
      contentFit="cover"
      source={source}
      style={styles.photo}
      transition={180}
    />
  );
}

/**
 * Ações do cartão de resumo.
 *
 * Só aparecem para quem pode editar a propriedade. "Inativar" some quando a
 * propriedade já está inativa: a volta é pela edição, que pede confirmação.
 */
function PropertyActions({ canInactivate, onEdit, onInactivate }) {
  return (
    <View style={styles.actions}>
      {canInactivate ? (
        <Button
          accessibilityHint="Pede confirmação antes de inativar"
          buttonStyle={BUTTON_STYLES.OUTLINE}
          iconColor={colors.status.danger}
          iconLeft="minus-circle"
          iconSize={16}
          label="Inativar"
          onPress={onInactivate}
          size={BUTTON_SIZES.MEDIUM}
          style={[styles.actionButton, styles.inactivateButton]}
          textStyle={styles.inactivateText}
        />
      ) : null}
      <Button
        iconLeft="edit"
        iconSize={14}
        label="Editar"
        onPress={onEdit}
        size={BUTTON_SIZES.MEDIUM}
        style={styles.actionButton}
      />
    </View>
  );
}

/**
 * @param {boolean} [canManage] se o perfil pode editar esta propriedade. Sem
 *   isso as ações do cartão de resumo nem aparecem.
 * @param {() => void} [onInactivate] início do fluxo de inativação. A decisão
 *   entre confirmar e pedir o desvínculo dos usuários é de quem renderiza.
 * @param {() => void} [onOpenLinkedUsers] abre a tela de usuários vinculados.
 */
export default function PropertyDetails({
  property,
  canManage,
  onEdit,
  onInactivate,
  onOpenLinkedUsers,
}) {
  const status = getPropertyStatusPresentation(property.status);
  const typeLabel = getPropertyTypeLabel(property.type);
  const location = [property.city, property.state].filter(Boolean).join(", ");
  const address = [property.addressLine, location].filter(Boolean).join(" — ");

  const detailItems = [
    ["CNPJ", property.document],
    ["Tipo de propriedade", typeLabel],
    ["Endereço completo", address],
    ["CEP", property.zipCode],
    ["Responsável", property.managerName],
    ["Telefone de contato", property.phone],
    ["E-mail", property.email],
  ];

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <PropertyPhoto property={property} />
        <View style={styles.summaryContent}>
          <View style={styles.summaryTitleRow}>
            <Text style={styles.propertyName}>{property.name}</Text>
            <StatusBadge status={property.status} />
          </View>
          <Text style={styles.propertyMeta}>
            {typeLabel} {location ? `• ${location}` : ""}
          </Text>
          <Text style={styles.document}>CNPJ: {property.document}</Text>
        </View>
        {canManage ? (
          <PropertyActions
            canInactivate={canInactivateProperty(property)}
            onEdit={onEdit}
            onInactivate={onInactivate}
          />
        ) : null}
      </View>

      <SectionCard
        description="Dados cadastrais e principais contatos."
        title="Informações cadastrais"
      >
        <View style={styles.divider} />
        <View>
          {detailItems.map(([label, value]) => (
            <DetailItem key={label} label={label} value={value} />
          ))}
        </View>
      </SectionCard>

      <SectionCard
        description={`${property.sectors.length} setor${property.sectors.length === 1 ? "" : "es"} associado${property.sectors.length === 1 ? "" : "s"} a esta propriedade`}
        title="Setores vinculados"
      >
        {property.sectors.length ? (
          <View style={styles.sectors}>
            {property.sectors.map((sector) => (
              <View key={sector} style={styles.sectorChip}>
                <Text style={styles.sectorText}>{sector}</Text>
              </View>
            ))}
          </View>
        ) : (
          <Text style={styles.emptySectionText}>
            Nenhum setor vinculado até o momento.
          </Text>
        )}
      </SectionCard>

      <SectionCard title="Resumo organizacional">
        <View style={styles.metrics}>
          <SummaryMetric
            label="Colaboradores"
            value={property.collaboratorsCount}
          />
          <SummaryMetric label="Cargos" value={property.rolesCount} />
          <SummaryMetric label="Setores" value={property.sectors.length} />
          <SummaryMetric label="Situação" value={status.label} />
        </View>
        {/* Mesma permissão das outras ações: a tela de usuários vinculados
            também confere, e o serviço recusa por último. */}
        {canManage ? (
          <Button
            accessibilityHint="Abre a lista para mover ou inativar colaboradores"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Colaboradores vinculados"
            onPress={onOpenLinkedUsers}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.linkedUsersButton}
          />
        ) : null}
      </SectionCard>

      <SectionCard title="Histórico recente">
        <View style={styles.history}>
          {property.history.length ? (
            property.history.map((entry, index) => (
              <View key={`${entry.date}-${entry.description}`} style={styles.historyItem}>
                <View style={styles.timeline}>
                  <View style={styles.timelineDot} />
                  {index < property.history.length - 1 ? (
                    <View style={styles.timelineLine} />
                  ) : null}
                </View>
                <View style={styles.historyContent}>
                  <Text style={styles.historyDate}>{entry.date}</Text>
                  <Text style={styles.historyDescription}>
                    {entry.description}
                  </Text>
                </View>
              </View>
            ))
          ) : (
            <Text style={styles.emptySectionText}>
              Nenhuma alteração registrada.
            </Text>
          )}
        </View>
      </SectionCard>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    width: "100%",
    padding: 16,
    gap: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  photo: {
    width: "100%",
    aspectRatio: 16 / 9,
    minHeight: 166,
    maxHeight: 310,
    borderRadius: 10,
    backgroundColor: colors.surface.tint,
  },
  emptyPhoto: {
    width: "100%",
    minHeight: 190,
    padding: 24,
    alignItems: "center",
    justifyContent: "center",
    gap: 8,
    borderRadius: 10,
    backgroundColor: colors.surface.tint,
  },
  emptyPhotoIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.surface.default,
  },
  emptyPhotoTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
  emptyPhotoDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    maxWidth: 300,
    color: colors.text.subtle,
    textAlign: "center",
  },
  // O `gap` do cartão já separa as ações do bloco de identificação.
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8, paddingHorizontal: 10 },
  inactivateButton: { borderColor: colors.status.dangerBorder },
  inactivateText: { color: colors.status.danger },
  summaryContent: { gap: 4 },
  summaryTitleRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    justifyContent: "space-between",
    gap: 12,
  },
  propertyName: {
    ...typography.h4,
    ...fontVariants.montserrat.bold,
    flex: 1,
    color: colors.text.input,
  },
  statusBadge: {
    minHeight: 24,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    justifyContent: "center",
  },
  statusText: { ...typography.small, ...fontVariants.inter.semiBold },
  propertyMeta: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.primary,
  },
  document: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  sectionHeading: { gap: 3 },
  sectionTitle: {
    ...typography.h6,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
  },
  sectionDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  divider: { height: 1, backgroundColor: colors.border.subtle },
  detailItem: { paddingVertical: 9, gap: 3 },
  detailLabel: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.text.subtle,
    textTransform: "uppercase",
  },
  detailValue: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    fontSize: 15,
    color: colors.text.input,
  },
  sectors: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  sectorChip: {
    paddingHorizontal: 14,
    paddingVertical: 7,
    borderRadius: 16,
    backgroundColor: colors.surface.tintStrong,
  },
  sectorText: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    color: colors.brand.primary,
  },
  emptySectionText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  metrics: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  linkedUsersButton: { borderRadius: 8 },
  metric: {
    minWidth: "47%",
    flexGrow: 1,
    flexBasis: 150,
    padding: 12,
    gap: 5,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    borderRadius: 12,
    backgroundColor: colors.surface.tintStrong,
  },
  metricValue: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    color: colors.text.input,
  },
  metricLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  history: { paddingLeft: 4, gap: 4 },
  historyItem: { minHeight: 58, flexDirection: "row", gap: 12 },
  timeline: { width: 14, alignItems: "center" },
  timelineDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: colors.brand.primary,
  },
  timelineLine: {
    width: 2,
    flex: 1,
    marginVertical: 3,
    backgroundColor: colors.border.lavenderStrong,
  },
  historyContent: { flex: 1, gap: 2 },
  historyDate: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.subtle,
  },
  historyDescription: {
    ...typography.p,
    ...fontVariants.inter.medium,
    fontSize: 13,
    color: colors.text.input,
  },
});
