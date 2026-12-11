import { Image } from "expo-image";
import { useState } from "react";
import { Linking, StyleSheet, Text, View } from "react-native";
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
  COLLABORATORS_UNAVAILABLE,
  formatDocument,
  formatPhone,
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} from "@/features/properties/property-presentation";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";
import { colors, fontVariants, typography } from "@/theme";

// Explicação do bloco "Inativar propriedade" (PROP 05.12).
const INACTIVATE_BLOCK_DESCRIPTION =
  "Ela sai das listas e não recebe novas pessoas nem setores. O histórico fica guardado e dá para reativar depois.";

/** Abre a ligação ou o e-mail; se o aparelho não puder, o texto segue visível (D11). */
function openContact(url) {
  Linking.openURL(url).catch(() => {});
}

// Quantos setores aparecem antes de expandir (PROP 05.12: cinco e "+N").
const VISIBLE_SECTORS = 5;

function SummaryTile({ label, value }) {
  return (
    <View style={styles.tile}>
      <Text style={styles.tileValue}>{value}</Text>
      <Text style={styles.tileLabel}>{label}</Text>
    </View>
  );
}

/**
 * Detalhe da propriedade (PROP 05.12, 05.15, 05.16 e 05.19; SPEC-005, FR-016).
 *
 * O código interno (`code`) nunca aparece (RN-ORG-02). Sem foto, o resumo
 * aparece sem ela e sem erro (PROP 05.15); sem `collaboratorsCount` (Serviço de
 * Usuários fora), a contagem aparece como "—", com o aviso do PROP 05.16. O
 * "Editar propriedade" fica na barra fixa da tela, fora deste componente.
 *
 * @param {boolean} [canManage] mostra o bloco "Inativar propriedade", ou
 *   "Reativar" na propriedade inativa (seção 5.8 da especificação de UX/UI).
 * @param {(sector: { id: string, name: string }) => void} [onOpenSector] abre o
 *   setor na propriedade (PROP 05).
 *
 * Os setores da propriedade são os do tipo e aparecem só para leitura: a
 * alteração fica em Vínculos → Propriedades (FEAT-ORG-008 e TASK-ORG-018).
 */
export default function PropertyDetails({
  property,
  canManage,
  onInactivate,
  onActivate,
  onOpenSector,
}) {
  const [showAllSectors, setShowAllSectors] = useState(false);
  const status = getPropertyStatusPresentation(property.status);
  const typeLabel = getPropertyTypeLabel(property.type);
  const location = [property.city, property.state].filter(Boolean).join(", ");
  const photoSource = getPropertyImageSource(property);
  const sectors = property.sectors ?? [];
  const visibleSectors = showAllSectors ? sectors : sectors.slice(0, VISIBLE_SECTORS);
  const hiddenSectors = sectors.length - visibleSectors.length;
  const isInactive = property.status === PROPERTY_STATUS.INACTIVE;

  const phone = property.phone ? formatPhone(property.phone) : "";
  const hasCollaboratorsCount = typeof property.collaboratorsCount === "number";
  // "Dados da propriedade" agrupados como no PROP 05.12 (SPEC-005, história 3,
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
          {/* O CNPJ fica só em Identificação, como no PROP 03. */}
          <Text style={styles.meta}>
            <Text style={styles.metaType}>{typeLabel}</Text>
            {location ? `  •  ${location}` : ""}
          </Text>
          {canManage && isInactive ? (
            <View style={styles.actions}>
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
            </View>
          ) : null}
        </View>
      </Card>

      <Card title="Resumo">
        <View style={styles.tiles}>
          <SummaryTile
            label="Colaboradores"
            value={hasCollaboratorsCount ? property.collaboratorsCount : "—"}
          />
          <SummaryTile label="Cargos" value={property.jobTitlesCount ?? 0} />
          <SummaryTile label="Setores" value={sectors.length} />
        </View>
        {hasCollaboratorsCount ? null : (
          <Text style={styles.unavailableText}>{COLLABORATORS_UNAVAILABLE}</Text>
        )}
      </Card>

      <Card elevated title="Dados da propriedade">
        <View style={styles.divider} />
        {/* Cada grupo numa caixa, com o título em roxo (PROP 03). */}
        {detailGroups.map(([group, items]) => (
          <View key={group} style={styles.detailGroup}>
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

      <Card style={styles.compactCard} title="Setores vinculados">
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

      {/* Bloco "Inativar propriedade" no fim do detalhe (FR-016; história 3,
          cenário 4). */}
      {canManage && !isInactive ? (
        <View style={styles.attentionZone}>
          <View style={styles.attentionTexts}>
            <Text accessibilityRole="header" style={styles.attentionTitle}>
              Inativar propriedade
            </Text>
            <Text style={styles.attentionDescription}>{INACTIVATE_BLOCK_DESCRIPTION}</Text>
          </View>
          <Button
            accessibilityHint="Pede confirmação antes de inativar"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            iconColor={colors.palette.red[700]}
            iconLeft="minus-circle"
            iconSize={16}
            label="Inativar"
            onPress={onInactivate}
            size={BUTTON_SIZES.MEDIUM}
            style={styles.inactivateButton}
            textStyle={[styles.actionText, styles.inactivateText]}
          />
        </View>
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
  meta: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  metaType: { ...fontVariants.inter.semiBold, color: colors.palette.grey[900] },
  actions: { paddingTop: 4, flexDirection: "row", gap: 10 },
  actionButton: { flex: 1, height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  // Zona de atenção do PROP 05.12: fundo e borda avermelhados, botão na
  // largura do bloco.
  attentionZone: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.wireframe.attentionBorder,
    borderRadius: 16,
    backgroundColor: colors.wireframe.attentionSurface,
  },
  attentionTexts: { gap: 8 },
  attentionTitle: {
    ...typography.p,
    ...fontVariants.inter.bold,
    color: colors.palette.red[900],
  },
  attentionDescription: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.red[900],
  },
  inactivateButton: {
    alignSelf: "stretch",
    height: 44,
    borderRadius: 8,
    paddingHorizontal: 16,
    borderColor: colors.palette.red[700],
    backgroundColor: colors.surface.default,
  },
  inactivateText: { color: colors.palette.red[900] },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  details: { gap: 2 },
  detailGroup: {
    gap: 2,
    padding: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 12,
    backgroundColor: colors.palette.grey[50],
  },
  groupTitle: {
    ...typography.small,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
  compactCard: { gap: 12 },
  chips: { paddingTop: 4, flexDirection: "row", flexWrap: "wrap", gap: 8 },
  unavailableText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  emptyText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  // Os três quadros lado a lado, como no PROP 03. Cada um parte da largura do
  // próprio texto e divide o espaço que sobra, para "Colaboradores" não
  // quebrar no meio da palavra em telas estreitas.
  tiles: { flexDirection: "row", gap: 8 },
  tile: {
    flexGrow: 1,
    flexShrink: 0,
    flexBasis: "auto",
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
});
