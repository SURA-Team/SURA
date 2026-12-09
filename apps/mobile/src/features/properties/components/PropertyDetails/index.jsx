import { Image } from "expo-image";
import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import LabeledValue from "@/components/ui/LabeledValue";
import StatusBadge from "@/components/ui/StatusBadge";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import {
  PROPERTY_PHOTO_CACHE_POLICY,
  getPropertyImageSource,
} from "@/features/properties/property-images";
import {
  formatDate,
  formatDocument,
  formatPhone,
  MANAGER_NAME_MISSING_NOTICE,
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} from "@/features/properties/property-presentation";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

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

/**
 * Responsáveis da propriedade nas "Informações cadastrais" (SPEC-013, FR-005;
 * PROP 13.07): todos, com o principal primeiro e o selo "Principal". Sem o nome
 * de alguém (Serviço de Usuários fora do ar), a linha mostra "Responsável" e o
 * aviso abaixo da lista, sem impedir a tela (PROP 13.09). A propriedade inativa
 * não tem responsáveis (RN-ORG-40).
 */
function PropertyManagersValue({ managers }) {
  const list = managers ?? [];
  const missingName = list.some((manager) => !manager.name);

  return (
    <LabeledValue label="Responsáveis" value="">
      {list.length > 0 ? (
        <View style={styles.managers}>
          <PropertyManagersList managers={list} />
          {missingName ? (
            <Text style={styles.managersWarning}>{MANAGER_NAME_MISSING_NOTICE}</Text>
          ) : null}
        </View>
      ) : null}
    </LabeledValue>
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
  // Setores sem colaboradores ficam ocultos até alguém ser transferido ou
  // convidado para eles; sem `linkStatus`, todos aparecem (SPEC-009, DOC-068 q5).
  const sectors = (property.sectors ?? []).filter(
    (sector) => sector.linkStatus !== "withoutCollaborators",
  );
  const history = property.history ?? [];
  const visibleSectors = showAllSectors ? sectors : sectors.slice(0, VISIBLE_SECTORS);
  const hiddenSectors = sectors.length - visibleSectors.length;
  const visibleHistory = showAllHistory ? history : history.slice(0, VISIBLE_HISTORY);
  const isInactive = property.status === PROPERTY_STATUS.INACTIVE;

  const detailsBeforeManagers = [
    ["CNPJ", formatDocument(property.document)],
    ["Tipo de propriedade", typeLabel],
    ["Endereço completo", property.addressLine],
    ["Cidade e estado", location],
  ];
  const detailsAfterManagers = [
    ["Telefone de contato", property.phone ? formatPhone(property.phone) : ""],
    ["E-mail", property.email],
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
              {!isInactive ? (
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
              ) : (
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
              )}
              <Button
                iconLeft="edit"
                iconSize={16}
                label="Editar"
                onPress={onEdit}
                size={BUTTON_SIZES.MEDIUM}
                style={styles.actionButton}
                textStyle={styles.actionText}
              />
            </View>
          ) : null}
        </View>
      </Card>

      <Card description="Dados cadastrais e principais contatos." elevated title="Informações cadastrais">
        <View style={styles.divider} />
        <View style={styles.details}>
          {detailsBeforeManagers.map(([label, value]) => (
            <LabeledValue key={label} label={label} value={value} />
          ))}
          <PropertyManagersValue managers={property.managers} />
          {detailsAfterManagers.map(([label, value]) => (
            <LabeledValue key={label} label={label} value={value} />
          ))}
        </View>
      </Card>

      {/* PROP 09.01 e 09.02 (SPEC-009): os setores abrem o detalhe do setor na
          propriedade; os sem colaboradores ficam ocultos (DOC-068, q13). */}
      <Card
        description="Toque num setor para ver responsáveis, equipe e cargos."
        descriptionStyle={styles.sectorsDescription}
        style={styles.compactCard}
        title="Setores"
        titleStyle={styles.sectorsTitle}
      >
        {sectors.length > 0 ? (
          <View style={styles.chips}>
            {visibleSectors.map((sector) => (
              <Chip
                key={sector.id}
                label={sector.name}
                onPress={onOpenSector ? () => onOpenSector(sector) : undefined}
                style={styles.sectorChip}
                textStyle={styles.sectorChipText}
              />
            ))}
            {hiddenSectors > 0 ? (
              <Chip
                label={`+${hiddenSectors} ${hiddenSectors === 1 ? "setor" : "setores"}`}
                onPress={() => setShowAllSectors(true)}
                style={[styles.sectorChip, styles.moreChip]}
                textStyle={[styles.sectorChipText, styles.moreChipText]}
              />
            ) : null}
          </View>
        ) : (
          <Text style={styles.emptyText}>Nenhum setor vinculado.</Text>
        )}
      </Card>
      {/* PROP 09.01: a nota fica abaixo do cartão. */}
      <Text style={styles.sectorsNote}>Setores sem colaboradores não aparecem até alguém entrar neles.</Text>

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
  managers: { gap: 8 },
  managersWarning: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.warningText,
  },
  compactCard: { gap: 12 },
  chips: { paddingTop: 4, flexDirection: "row", flexWrap: "wrap", gap: 8 },
  // Valores do PROP 09.01: título em 16, chips lilás com o texto roxo em 13 e
  // o "+N setores" branco, com borda.
  sectorsTitle: { fontSize: 16, lineHeight: 23 },
  sectorsDescription: {
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  sectorChip: { paddingVertical: 6, paddingHorizontal: 12, borderRadius: 999 },
  sectorChipText: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  moreChip: {
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  moreChipText: { ...fontVariants.inter.semiBold },
  sectorsNote: {
    marginTop: -4,
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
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
