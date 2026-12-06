import { Image } from "expo-image";
import { useState } from "react";
import { Linking, Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import LabeledValue from "@/components/ui/LabeledValue";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  PROPERTY_PHOTO_CACHE_POLICY,
  getPropertyImageSource,
} from "@/features/properties/property-images";
import {
  formatDate,
  formatDocument,
  formatPhone,
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} from "@/features/properties/property-presentation";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

// PENDENTE UX/UI (SPEC-005, FR-016): explicação provisória do bloco "Inativar
// propriedade", com o efeito descrito na confirmação (seção 4.4 das Mensagens),
// até a conferência com o frame PROP 03.
const INACTIVATE_BLOCK_DESCRIPTION =
  "A propriedade deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.";

/** Abre a ligação ou o e-mail; se o aparelho não puder, o texto segue visível (D11). */
function openContact(url) {
  Linking.openURL(url).catch(() => {});
}

// Quantos setores e entradas do histórico aparecem antes de expandir.
const VISIBLE_SECTORS = 3;
const VISIBLE_HISTORY = 3;

function SummaryTile({ label, value }) {
  return (
    <View style={styles.tile}>
      <Text style={styles.tileValue}>{value}</Text>
      <Text style={styles.tileLabel}>{label}</Text>
    </View>
  );
}

function HistoryItem({ entry, isLast }) {
  return (
    <View style={styles.historyItem}>
      <View style={styles.timeline}>
        <View style={styles.timelineDot} />
        {!isLast ? <View style={styles.timelineLine} /> : null}
      </View>
      <View style={styles.historyTexts}>
        <Text style={styles.historyDate}>{formatDate(entry.occurredAt)}</Text>
        <Text style={styles.historyDescription}>{entry.description}</Text>
      </View>
    </View>
  );
}

/**
 * Detalhe da propriedade (PROP 03; seção 5.3 da especificação de UX/UI).
 *
 * O código interno (`code`) nunca aparece (RN-ORG-02). Sem foto, o resumo
 * aparece sem ela e sem erro; sem `collaboratorsCount` (Serviço de Usuários
 * fora), a contagem de colaboradores é omitida.
 *
 * @param {boolean} [canManage] mostra "Editar" e "Inativar", ou "Reativar" na
 *   propriedade inativa (seção 5.8 da especificação de UX/UI).
 * @param {(sector: { id: string, name: string }) => void} [onOpenSector] abre o
 *   setor na propriedade (PROP 05).
 *
 * Os setores da propriedade são os do tipo e aparecem só para leitura: a
 * alteração fica em Vínculos → Propriedades (FEAT-ORG-008 e TASK-ORG-018).
 */
export default function PropertyDetails({
  property,
  canManage,
  onEdit,
  onInactivate,
  onActivate,
  onOpenSector,
}) {
  const [showAllSectors, setShowAllSectors] = useState(false);
  const [showAllHistory, setShowAllHistory] = useState(false);
  const status = getPropertyStatusPresentation(property.status);
  const typeLabel = getPropertyTypeLabel(property.type);
  const location = [property.city, property.state].filter(Boolean).join(", ");
  const photoSource = getPropertyImageSource(property);
  const sectors = property.sectors ?? [];
  const history = property.history ?? [];
  const visibleSectors = showAllSectors ? sectors : sectors.slice(0, VISIBLE_SECTORS);
  const hiddenSectors = sectors.length - visibleSectors.length;
  const visibleHistory = showAllHistory ? history : history.slice(0, VISIBLE_HISTORY);
  const isInactive = property.status === PROPERTY_STATUS.INACTIVE;

  const phone = property.phone ? formatPhone(property.phone) : "";
  // Informações cadastrais agrupadas como no PROP 03 (SPEC-005, história 3,
  // cenário 1). Telefone e e-mail abrem a ligação e o e-mail (FR-017, D11).
  const detailGroups = [
    [
      "Identificação",
      [
        { label: "CNPJ", value: formatDocument(property.document) },
        { label: "Tipo de propriedade", value: typeLabel },
      ],
    ],
    [
      "Localização",
      [
        { label: "Endereço", value: property.addressLine },
        { label: "Cidade e estado", value: location },
      ],
    ],
    [
      "Contato",
      [
        { label: "Responsável", value: property.managerName },
        {
          label: "Telefone",
          value: phone,
          onPress: () => openContact(`tel:${String(property.phone).replace(/\D/g, "")}`),
          accessibilityLabel: `Ligar para ${phone}`,
        },
        {
          label: "E-mail",
          value: property.email,
          onPress: () => openContact(`mailto:${property.email}`),
          accessibilityLabel: `Enviar e-mail para ${property.email}`,
        },
      ],
    ],
  ];

  return (
    <View style={styles.container}>
      <Card elevated>
        {photoSource ? (
          <Image
            accessibilityLabel={property.photoDescription || `Foto de ${property.name}`}
            accessible
            cachePolicy={PROPERTY_PHOTO_CACHE_POLICY}
            contentFit="cover"
            source={photoSource}
            style={styles.photo}
            transition={180}
          />
        ) : null}
        <View style={styles.summary}>
          <View style={styles.nameRow}>
            <Text accessibilityRole="header" style={styles.name}>
              {property.name}
            </Text>
            <StatusBadge background={status.background} color={status.color} label={status.label} />
          </View>
          <View style={styles.metaBlock}>
            <Text style={styles.meta}>
              <Text style={styles.metaType}>{typeLabel}</Text>
              {location ? `  •  ${location}` : ""}
            </Text>
            <Text style={styles.document}>CNPJ: {formatDocument(property.document)}</Text>
          </View>
          {canManage ? (
            <View style={styles.actions}>
              {isInactive ? (
                <Button
                  accessibilityHint="Pede o responsável e a confirmação antes de reativar"
                  buttonStyle={BUTTON_STYLES.OUTLINE}
                  iconLeft="check-circle"
                  iconSize={16}
                  label="Reativar"
                  onPress={onActivate}
                  size={BUTTON_SIZES.MEDIUM}
                  style={styles.actionButton}
                  textStyle={styles.actionText}
                />
              ) : null}
              <Button
                iconLeft="edit"
                iconSize={16}
                label="Editar propriedade"
                onPress={onEdit}
                size={BUTTON_SIZES.MEDIUM}
                style={styles.actionButton}
                textStyle={styles.actionText}
              />
            </View>
          ) : null}
        </View>
      </Card>

      <Card title="Resumo organizacional">
        <View style={styles.tiles}>
          {typeof property.collaboratorsCount === "number" ? (
            <SummaryTile label="Colaboradores" value={property.collaboratorsCount} />
          ) : null}
          <SummaryTile label="Cargos" value={property.jobTitlesCount ?? 0} />
          <SummaryTile label="Setores" value={sectors.length} />
          <SummaryTile label="Situação" value={status.label} />
        </View>
      </Card>

      <Card description="Dados cadastrais e principais contatos." elevated title="Informações cadastrais">
        {detailGroups.map(([group, items]) => (
          <View key={group} style={styles.detailGroup}>
            <View style={styles.divider} />
            <Text accessibilityRole="header" style={styles.groupTitle}>
              {group}
            </Text>
            <View style={styles.details}>
              {items.map((item) => (
                <LabeledValue
                  accessibilityLabel={item.accessibilityLabel}
                  key={item.label}
                  label={item.label}
                  onPress={item.onPress}
                  value={item.value}
                />
              ))}
            </View>
          </View>
        ))}
      </Card>

      <Card
        description={`${sectors.length} ${sectors.length === 1 ? "setor associado" : "setores associados"} a esta propriedade`}
        style={styles.compactCard}
        title="Setores vinculados"
      >
        {sectors.length > 0 ? (
          <View style={styles.chips}>
            {visibleSectors.map((sector) => (
              <Chip
                key={sector.id}
                label={sector.name}
                onPress={onOpenSector ? () => onOpenSector(sector) : undefined}
              />
            ))}
            {hiddenSectors > 0 ? (
              <Chip
                label={`+${hiddenSectors} ${hiddenSectors === 1 ? "setor" : "setores"}`}
                onPress={() => setShowAllSectors(true)}
              />
            ) : null}
          </View>
        ) : (
          <Text style={styles.emptyText}>Nenhum setor vinculado.</Text>
        )}
      </Card>

      {/* Histórico: fora do recorte do MVP na especificação; o frame o desenha
          e o contrato traz `history`, então a tela só o exibe. */}
      <Card
        headerRight={
          history.length > VISIBLE_HISTORY && !showAllHistory ? (
            <Pressable accessibilityRole="button" hitSlop={8} onPress={() => setShowAllHistory(true)}>
              <Text style={styles.link}>Ver mais</Text>
            </Pressable>
          ) : null
        }
        title="Histórico recente"
      >
        {visibleHistory.length > 0 ? (
          <View style={styles.history}>
            {visibleHistory.map((entry, index) => (
              <HistoryItem
                entry={entry}
                isLast={index === visibleHistory.length - 1}
                key={`${entry.occurredAt}-${entry.description}`}
              />
            ))}
          </View>
        ) : (
          <Text style={styles.emptyText}>Nenhuma alteração registrada.</Text>
        )}
      </Card>

      {/* Bloco "Inativar propriedade" no fim do detalhe (FR-016; história 3,
          cenário 4). */}
      {canManage && !isInactive ? (
        <Card description={INACTIVATE_BLOCK_DESCRIPTION} title="Inativar propriedade">
          <Button
            accessibilityHint="Pede confirmação antes de inativar"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconColor={colors.palette.red[700]}
            iconLeft="minus-circle"
            iconSize={16}
            label="Inativar"
            onPress={onInactivate}
            size={BUTTON_SIZES.MEDIUM}
            style={[styles.actionButton, styles.inactivateButton]}
            textStyle={[styles.actionText, styles.inactivateText]}
          />
        </Card>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 16 },
  photo: {
    width: "100%",
    height: 166,
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  summary: { gap: 12 },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  name: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    flex: 1,
    color: colors.palette.grey[900],
  },
  metaBlock: { gap: 4 },
  meta: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  metaType: { ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  document: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  actions: { paddingTop: 4, flexDirection: "row", gap: 10 },
  actionButton: { flex: 1, height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  inactivateButton: { borderColor: colors.palette.red[700] },
  inactivateText: { color: colors.palette.red[900] },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  details: { gap: 2 },
  detailGroup: { gap: 8, paddingTop: 4 },
  groupTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  compactCard: { gap: 12 },
  chips: { paddingTop: 4, flexDirection: "row", flexWrap: "wrap", gap: 8 },
  emptyText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  tiles: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  tile: {
    flexGrow: 1,
    flexBasis: "45%",
    padding: 12,
    gap: 6,
    borderWidth: 1,
    borderColor: colors.palette.primary[100],
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tileValue: {
    ...typography.h4,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  tileLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  link: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
  history: { paddingLeft: 4 },
  historyItem: { flexDirection: "row", gap: 12 },
  timeline: { width: 16, alignItems: "center" },
  timelineDot: {
    width: 8,
    height: 8,
    marginTop: 4,
    borderRadius: 4,
    backgroundColor: colors.brand.primary,
  },
  timelineLine: {
    width: 2,
    flex: 1,
    marginTop: 4,
    backgroundColor: colors.palette.primary[100],
  },
  historyTexts: { flex: 1, gap: 2, paddingBottom: 16 },
  historyDate: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  historyDescription: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[900],
  },
});
