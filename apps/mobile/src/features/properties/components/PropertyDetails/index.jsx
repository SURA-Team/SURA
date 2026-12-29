import { Image } from "expo-image";
import { useState } from "react";
import { Linking, Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Chip from "@/components/ui/Chip";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import {
  PROPERTY_PHOTO_CACHE_POLICY,
  getPropertyImageSource,
} from "@/features/properties/property-images";
import {
  COLLABORATORS_UNAVAILABLE,
  formatDocument,
  formatPhone,
  MANAGER_NAME_MISSING_NOTICE,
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
      <Text numberOfLines={1} style={styles.tileLabel}>
        {label}
      </Text>
    </View>
  );
}

/**
 * Responsáveis da propriedade no grupo "Contato" de "Dados da propriedade"
 * (SPEC-013, FR-005; PROP 13.07): o rótulo em caixa alta e, abaixo, todos, com
 * o principal primeiro e o selo "Principal". Sem o nome de alguém (Serviço de Usuários fora
 * do ar), a linha mostra "Responsável" e o aviso abaixo da lista, sem impedir a
 * tela (PROP 13.09). A propriedade inativa não tem responsáveis (RN-ORG-40) e
 * mostra a linha com "Não informado".
 */
function PropertyManagersRow({ managers }) {
  const list = managers ?? [];
  const missingName = list.some((manager) => !manager.name);

  if (list.length === 0) return <DetailRow label="Responsáveis" value="" />;

  return (
    <View style={styles.managers}>
      <Text style={styles.groupTitle}>Responsáveis</Text>
      <PropertyManagersList managers={list} />
      {missingName ? (
        <Text style={styles.managersWarning}>{MANAGER_NAME_MISSING_NOTICE}</Text>
      ) : null}
    </View>
  );
}

/**
 * Linha de "Dados da propriedade" (PROP 05.12): rótulo à esquerda e valor à
 * direita. Telefone e e-mail viram link, na cor da marca.
 */
function DetailRow({ label, value, onPress, accessibilityLabel }) {
  const isLink = Boolean(value && onPress);

  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      {isLink ? (
        <Pressable
          accessibilityLabel={accessibilityLabel}
          accessibilityRole="link"
          hitSlop={8}
          onPress={onPress}
          style={styles.rowValueBox}
        >
          <Text style={[styles.rowValue, styles.rowLink]}>{value}</Text>
        </Pressable>
      ) : (
        <Text selectable style={[styles.rowValue, styles.rowValueBox]}>
          {value || "Não informado"}
        </Text>
      )}
    </View>
  );
}

/**
 * Detalhe da propriedade (PROP 05.12, 05.15, 05.16 e 05.19; SPEC-005, FR-016).
 *
 * O código interno (`code`) nunca aparece (RN-ORG-02). Sem foto, a faixa do
 * topo mostra o prédio, sem erro (PROP 05.15); sem `collaboratorsCount` (Serviço de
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
  // Setores sem colaboradores ficam ocultos até alguém ser transferido ou
  // convidado para eles; sem `linkStatus`, todos aparecem (SPEC-009, DOC-068 q5).
  const sectors = (property.sectors ?? []).filter(
    (sector) => sector.linkStatus !== "withoutCollaborators",
  );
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
        // A lista de responsáveis da SPEC-013 no lugar da linha "Responsável",
        // depois do contato (PROP 13.07).
        { label: "Responsáveis", isManagers: true, managers: property.managers },
      ],
    ],
  ];

  return (
    <View style={styles.container}>
      <View style={[styles.card, styles.headerCard]}>
        {/* Com foto, a imagem ocupa a faixa do topo (PROP 05.12); sem foto, a
            faixa cinza com o prédio, sem erro (PROP 05.15). */}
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
        ) : (
          <View
            accessibilityElementsHidden
            importantForAccessibility="no-hide-descendants"
            style={[styles.photo, styles.photoPlaceholder]}
          >
            <Icon color={colors.palette.grey[400]} name="building" size={32} />
          </View>
        )}
        <View style={styles.identification}>
          <View style={styles.nameRow}>
            <Text
              accessibilityRole="header"
              ellipsizeMode="tail"
              numberOfLines={1}
              style={styles.name}
            >
              {property.name}
            </Text>
            <StatusBadge
              background={status.background}
              color={status.color}
              label={status.label}
              style={styles.badge}
              textStyle={styles.badgeText}
            />
          </View>
          {/* O CNPJ fica só em Identificação. */}
          <Text style={styles.meta}>
            {[typeLabel, location].filter(Boolean).join(" • ")}
          </Text>
          {canManage && isInactive ? (
            <Button
              accessibilityHint="Pede o responsável e a confirmação antes de reativar"
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Reativar"
              onPress={onActivate}
              size={BUTTON_SIZES.LARGE}
              style={styles.reactivateButton}
              textStyle={styles.buttonText}
            />
          ) : null}
        </View>
      </View>

      <View>
        <View style={styles.card}>
          <Text accessibilityRole="header" style={styles.cardTitle}>
            Resumo
          </Text>
          <View style={styles.tiles}>
            <SummaryTile
              label="Colaboradores"
              value={hasCollaboratorsCount ? property.collaboratorsCount : "—"}
            />
            <SummaryTile label="Cargos" value={property.jobTitlesCount ?? 0} />
            <SummaryTile label="Setores" value={sectors.length} />
          </View>
        </View>
        {/* PROP 05.16: o aviso fica logo abaixo do card do resumo. */}
        {hasCollaboratorsCount ? null : (
          <Text style={styles.unavailableText}>{COLLABORATORS_UNAVAILABLE}</Text>
        )}
      </View>

      <View style={styles.card}>
        <Text accessibilityRole="header" style={styles.cardTitle}>
          Dados da propriedade
        </Text>
        {/* Grupos separados por um traço, rótulo à esquerda e valor à direita
            (PROP 05.12). */}
        {detailGroups.map(([group, items], index) => (
          <View key={group} style={styles.detailGroup}>
            {index > 0 ? <View style={styles.divider} /> : null}
            <Text accessibilityRole="header" style={styles.groupTitle}>
              {group}
            </Text>
            <View style={styles.detailRows}>
              {items.map((item) =>
                item.isManagers ? (
                  <PropertyManagersRow key={item.label} managers={item.managers} />
                ) : (
                  <DetailRow
                    accessibilityLabel={item.accessibilityLabel}
                    key={item.label}
                    label={item.label}
                    onPress={item.onPress}
                    value={item.value}
                  />
                ),
              )}
            </View>
          </View>
        ))}
      </View>

      {/* Os setores abrem o detalhe do setor na propriedade (SPEC-009, PROP 09.01
          e 09.02); o cartão segue o PROP 05.12 da SPEC-005. */}
      <View style={styles.card}>
        <Text accessibilityRole="header" style={styles.cardTitle}>
          Setores vinculados
        </Text>
        {sectors.length > 0 ? (
          <View style={styles.chips}>
            {visibleSectors.map((sector) => (
              <Chip
                key={sector.id}
                label={sector.name}
                onPress={onOpenSector ? () => onOpenSector(sector) : undefined}
                style={styles.chip}
                textStyle={styles.chipText}
              />
            ))}
            {hiddenSectors > 0 ? (
              <Chip
                label={`+${hiddenSectors} ${hiddenSectors === 1 ? "setor" : "setores"}`}
                onPress={() => setShowAllSectors(true)}
                style={[styles.chip, styles.moreChip]}
                textStyle={styles.moreChipText}
              />
            ) : null}
          </View>
        ) : (
          <Text style={styles.emptyText}>Nenhum setor vinculado.</Text>
        )}
      </View>

      {/* Bloco "Inativar propriedade" no fim do detalhe (FR-016; história 3,
          cenário 4; PROP 05.12). */}
      {canManage && !isInactive ? (
        <View style={[styles.card, styles.inactivateCard]}>
          <Text accessibilityRole="header" style={styles.cardTitle}>
            Inativar propriedade
          </Text>
          <Text style={styles.inactivateDescription}>{INACTIVATE_BLOCK_DESCRIPTION}</Text>
          <Button
            accessibilityHint="Pede confirmação antes de inativar"
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Inativar"
            onPress={onInactivate}
            size={BUTTON_SIZES.LARGE}
            style={styles.inactivateButton}
            textStyle={[styles.buttonText, styles.inactivateText]}
          />
        </View>
      ) : null}
    </View>
  );
}

// Medidas do PROP 05.12 (cards brancos com borda cinza e radius 16).
const styles = StyleSheet.create({
  container: { gap: 16 },
  card: {
    padding: 16,
    gap: 12,
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  // A foto fica a 4 da borda de cima, e o texto, 16 para dentro dela.
  headerCard: { paddingVertical: 4, gap: 0 },
  cardTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  photo: {
    width: "100%",
    height: 140,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
    backgroundColor: colors.palette.primary[50],
  },
  photoPlaceholder: {
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.palette.grey[100],
  },
  identification: { padding: 16, gap: 8 },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  name: {
    ...fontVariants.inter.bold,
    fontSize: 20,
    lineHeight: 29,
    flex: 1,
    color: colors.palette.grey[900],
  },
  badge: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { ...fontVariants.inter.semiBold, fontSize: 11, lineHeight: 16 },
  meta: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  buttonText: { ...typography.h6, ...fontVariants.inter.semiBold },
  reactivateButton: { marginTop: 4, alignSelf: "stretch", borderRadius: 12 },
  // Três quadros de largura igual, com o número e o rótulo centralizados.
  tiles: { flexDirection: "row", gap: 8 },
  tile: {
    flex: 1,
    paddingVertical: 12,
    paddingHorizontal: 2,
    alignItems: "center",
    gap: 2,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tileValue: {
    ...typography.h3,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
  },
  tileLabel: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    textAlign: "center",
    color: colors.palette.grey[600],
  },
  unavailableText: {
    ...fontVariants.inter.regular,
    paddingTop: 8,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  // 12 entre o traço, o título e as linhas; 8 entre uma linha e outra.
  detailGroup: { gap: 12 },
  detailRows: { gap: 8 },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  groupTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    textTransform: "uppercase",
    color: colors.palette.grey[600],
  },
  row: { flexDirection: "row", alignItems: "flex-start", gap: 12 },
  rowLabel: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  rowValueBox: { flex: 1 },
  rowValue: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "right",
    color: colors.palette.grey[900],
  },
  rowLink: { color: colors.brand.primary },
  managers: { gap: 8 },
  managersWarning: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.status.warningText,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999 },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.primary,
  },
  // "+N setores": branco com borda, e área de toque de 44.
  moreChip: {
    minHeight: 44,
    justifyContent: "center",
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
  },
  moreChipText: {
    ...fontVariants.inter.semiBold,
    fontSize: 13,
    lineHeight: 18,
    color: colors.brand.primary,
  },
  inactivateCard: { gap: 10 },
  inactivateDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.palette.grey[500],
  },
  inactivateButton: {
    marginTop: 2,
    alignSelf: "stretch",
    borderWidth: 1.5,
    borderRadius: 12,
    borderColor: colors.palette.red[700],
    backgroundColor: colors.surface.default,
  },
  inactivateText: { color: colors.palette.red[700] },
  emptyText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
});
