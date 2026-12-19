import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import StatusBadge from "@/components/ui/StatusBadge";
import {
  getJobTitleInitials,
  getSectorStatusPresentation,
  getSectorTypeLabel,
} from "@/features/sectors/sector-presentation";
import { SECTOR_PRESENCE, SECTOR_STATUS } from "@/services/sectors/sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// "Presente em" mostra as propriedades de 10 em 10, com "Mostrar mais", no
// padrão das listas (FR-021; DEC-063 q1).
export const PRESENCE_PAGE_SIZE = 10;

// Chips de "Presente em" (SET 06.32), na ordem das opções de presença.
const PRESENCE_CHIPS = Object.freeze([
  [SECTOR_PRESENCE.HOTELS, "Hotéis"],
  [SECTOR_PRESENCE.HEADQUARTERS, "Sedes"],
]);

const PROPERTY_TYPE_LABELS = Object.freeze({ hotel: "Hotel", headquarters: "Sede" });

// Textos dos SET 06.32 a 06.36 e 06.48.
export const SECTOR_WITHOUT_PRESENCE_TEXT =
  "Este setor ainda não está em nenhum hotel ou sede. Vincule o setor a um tipo de propriedade em Vínculos.";
const INACTIVATE_BLOCK_DESCRIPTION =
  "O setor sai das listas e não recebe novos cargos nem colaboradores. O histórico é mantido e dá para reativar depois.";
const REACTIVATE_BLOCK_DESCRIPTION =
  "O setor volta às listas e pode receber cargos e colaboradores de novo.";
// SET 06.38: Serviço de Usuários fora do ar.
export const COLLABORATORS_UNAVAILABLE_TEXT =
  "Não foi possível mostrar o número de colaboradores agora.";
const NO_JOB_TITLES_DESCRIPTION = "Os cargos do setor são escolhidos em Vínculos.";
const NO_JOB_TITLES_INACTIVE_DESCRIPTION =
  "Os cargos saíram da lista do setor ao inativar e continuam ativos nos demais.";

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

function CardTitle({ children }) {
  return (
    <Text accessibilityRole="header" style={styles.cardTitle}>
      {children}
    </Text>
  );
}

function Divider() {
  return <View style={styles.divider} />;
}

function PropertyRow({ property, onPress }) {
  return (
    <Pressable
      accessibilityHint="Abre o detalhe da propriedade"
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [styles.row, pressed && styles.pressed]}
    >
      <View style={styles.thumbnail}>
        <Icon color={colors.brand.primary} name="building" size={20} />
      </View>
      <View style={styles.rowText}>
        <Text numberOfLines={1} style={styles.rowTitle}>
          {property.name}
        </Text>
        {PROPERTY_TYPE_LABELS[property.type] ? (
          <Text numberOfLines={1} style={styles.rowSubtitle}>
            {PROPERTY_TYPE_LABELS[property.type]}
          </Text>
        ) : null}
      </View>
    </Pressable>
  );
}

function PresenceCard({ sector, properties, onOpenProperty }) {
  const [visibleCount, setVisibleCount] = useState(PRESENCE_PAGE_SIZE);
  const chips = PRESENCE_CHIPS.filter(([value]) => (sector.presence ?? []).includes(value));

  // SET 06.34: sem vínculo com tipo de propriedade, só o texto.
  if (chips.length === 0) {
    return (
      <View style={styles.card}>
        <CardTitle>Presente em</CardTitle>
        <Text style={styles.cardDescription}>{SECTOR_WITHOUT_PRESENCE_TEXT}</Text>
      </View>
    );
  }

  const items = properties.items ?? [];
  const visible = items.slice(0, visibleCount);
  const nextCount = Math.min(PRESENCE_PAGE_SIZE, items.length - visible.length);

  function renderProperties() {
    if (properties.state === "loading") {
      return <Text style={styles.cardDescription}>Carregando</Text>;
    }

    if (properties.state === "unavailable") {
      return (
        <Text style={styles.cardDescription}>
          Não foi possível carregar as propriedades. Tente novamente em alguns instantes.
        </Text>
      );
    }

    if (properties.state === "forbidden") {
      return (
        <Text style={styles.cardDescription}>
          Seu perfil não permite ver as propriedades deste setor.
        </Text>
      );
    }

    if (items.length === 0) {
      return (
        <Text style={styles.cardDescription}>
          O setor ainda não está ativo em nenhuma propriedade.
        </Text>
      );
    }

    return (
      <>
        <View>
          {visible.map((property, index) => (
            <View key={property.id}>
              {index > 0 ? <Divider /> : null}
              <PropertyRow onPress={() => onOpenProperty(property)} property={property} />
            </View>
          ))}
        </View>
        <View style={styles.loadMore}>
          <Text style={styles.loadedSummary}>
            {`Mostrando ${visible.length} de ${items.length} ${
              items.length === 1 ? "propriedade" : "propriedades"
            }`}
          </Text>
          {nextCount > 0 ? (
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label={`Mostrar mais ${nextCount}`}
              onPress={() => setVisibleCount((count) => count + PRESENCE_PAGE_SIZE)}
              size={BUTTON_SIZES.LARGE}
              style={styles.outlineButton}
              textStyle={styles.buttonText}
            />
          ) : null}
        </View>
      </>
    );
  }

  return (
    <View style={styles.card}>
      <CardTitle>Presente em</CardTitle>
      <Text style={styles.cardDescription}>Propriedades em que o setor está ativo.</Text>
      <View style={styles.chips}>
        {chips.map(([value, label]) => (
          <View key={value} style={styles.chip}>
            <Text style={styles.chipText}>{label}</Text>
          </View>
        ))}
      </View>
      {renderProperties()}
    </View>
  );
}

function JobTitlesCard({ jobTitles, isInactive, onOpenJobTitle }) {
  const items = jobTitles.items ?? [];

  function renderContent() {
    if (jobTitles.state === "loading") {
      return <Text style={styles.cardDescription}>Carregando</Text>;
    }

    if (jobTitles.state === "unavailable") {
      return (
        <Text style={styles.cardDescription}>
          Não foi possível carregar os cargos. Tente novamente em alguns instantes.
        </Text>
      );
    }

    // SET 06.33 e 06.48.
    if (items.length === 0) {
      return (
        <View style={styles.emptyState}>
          <View style={styles.emptyIcon}>
            <Icon color={colors.palette.grey[600]} name="menu" size={32} />
          </View>
          <Text style={styles.emptyTitle}>Nenhum cargo neste setor</Text>
          <Text style={styles.emptyDescription}>
            {isInactive ? NO_JOB_TITLES_INACTIVE_DESCRIPTION : NO_JOB_TITLES_DESCRIPTION}
          </Text>
        </View>
      );
    }

    return (
      <>
        <Text style={styles.cardDescription}>
          {items.length === 1
            ? "1 cargo faz parte deste setor."
            : `${items.length} cargos fazem parte deste setor.`}
        </Text>
        <View>
          {items.map((jobTitle, index) => (
            <View key={jobTitle.id}>
              {index > 0 ? <Divider /> : null}
              <View style={styles.row}>
                <View style={styles.thumbnail}>
                  <Text style={styles.initials}>{getJobTitleInitials(jobTitle.name)}</Text>
                </View>
                <View style={styles.rowText}>
                  <Text numberOfLines={2} style={styles.rowTitle}>
                    {jobTitle.name}
                  </Text>
                </View>
                <Pressable
                  accessibilityLabel={`Ver ${jobTitle.name}`}
                  accessibilityRole="link"
                  hitSlop={8}
                  onPress={() => onOpenJobTitle(jobTitle)}
                  style={({ pressed }) => [styles.seeLink, pressed && styles.pressed]}
                >
                  <Text style={styles.seeText}>Ver</Text>
                </Pressable>
              </View>
            </View>
          ))}
        </View>
      </>
    );
  }

  return (
    <View style={styles.card}>
      <CardTitle>Cargos do setor</CardTitle>
      {renderContent()}
    </View>
  );
}

/**
 * Detalhe do setor (SET 06.32 a 06.36; SPEC-006, história 3).
 *
 * Mostra o resumo, as propriedades em que o setor está ativo (RN-ORG-166), de
 * 10 em 10 (FR-021), e os cargos da lista do setor, com sigla, nome e **Ver**
 * (D14). A quantidade de colaboradores por cargo não existe no contrato e fica
 * para a SPEC-011; o código interno do setor e o do cargo não aparecem
 * (RN-ORG-66 e RN-ORG-88), nem os "Responsáveis por hotel" (FR-011).
 *
 * Com `structures.sectors.update`, o bloco "Inativar setor" (ou "Reativar
 * setor", no inativo) fica no fim; "Editar setor" é a barra fixa da tela (D14).
 * Sem internet, `actionsDisabled` desabilita **Inativar** (SET 06.41; DEC-116 q1).
 *
 * @param {{ state: string, items?: object[] }} properties propriedades do
 *   setor: `loading`, `ready`, `forbidden` ou `unavailable`.
 * @param {{ state: string, items?: object[] }} jobTitles cargos do setor:
 *   `loading`, `ready` ou `unavailable`.
 */
export default function SectorDetails({
  sector,
  properties,
  jobTitles,
  canManage,
  actionsDisabled = false,
  onInactivate,
  onActivate,
  onOpenProperty,
  onOpenJobTitle,
}) {
  const status = getSectorStatusPresentation(sector.status);
  const isInactive = sector.status === SECTOR_STATUS.INACTIVE;
  const hasCollaboratorsCount = typeof sector.collaboratorsCount === "number";

  return (
    <View style={styles.container}>
      <View style={styles.card}>
        <View style={styles.identification}>
          <View style={styles.nameRow}>
            <Text
              accessibilityRole="header"
              ellipsizeMode="tail"
              numberOfLines={1}
              style={styles.name}
            >
              {sector.name}
            </Text>
            <StatusBadge
              background={status.background}
              color={status.color}
              label={status.label}
              style={styles.badge}
              textStyle={styles.badgeText}
            />
          </View>
          <Text style={styles.meta}>{getSectorTypeLabel(sector.type)}</Text>
        </View>
      </View>

      <View>
        <View style={styles.card}>
          <CardTitle>Resumo do setor</CardTitle>
          <View style={styles.tiles}>
            <SummaryTile label="Propriedades" value={sector.propertiesCount ?? 0} />
            <SummaryTile
              label="Colaboradores"
              value={hasCollaboratorsCount ? sector.collaboratorsCount : "—"}
            />
          </View>
        </View>
        {/* SET 06.38: o aviso fica logo abaixo do card do resumo. */}
        {hasCollaboratorsCount ? null : (
          <Text style={styles.unavailableText}>{COLLABORATORS_UNAVAILABLE_TEXT}</Text>
        )}
      </View>

      <PresenceCard onOpenProperty={onOpenProperty} properties={properties} sector={sector} />

      <JobTitlesCard
        isInactive={isInactive}
        jobTitles={jobTitles}
        onOpenJobTitle={onOpenJobTitle}
      />

      {canManage ? (
        <View style={styles.card}>
          <CardTitle>{isInactive ? "Reativar setor" : "Inativar setor"}</CardTitle>
          <Text style={styles.blockDescription}>
            {isInactive ? REACTIVATE_BLOCK_DESCRIPTION : INACTIVATE_BLOCK_DESCRIPTION}
          </Text>
          {isInactive ? (
            <Button
              accessibilityHint="Pede confirmação antes de reativar"
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Reativar"
              onPress={onActivate}
              size={BUTTON_SIZES.LARGE}
              style={styles.outlineButton}
              textStyle={styles.buttonText}
            />
          ) : (
            <Button
              accessibilityHint="Pede confirmação antes de inativar"
              buttonStyle={BUTTON_STYLES.OUTLINE}
              disabled={actionsDisabled}
              label="Inativar"
              onPress={onInactivate}
              size={BUTTON_SIZES.LARGE}
              style={[styles.outlineButton, styles.inactivateButton]}
              textStyle={[styles.buttonText, styles.inactivateText]}
            />
          )}
        </View>
      ) : null}
    </View>
  );
}

// Medidas do SET 06.32 (cards brancos com borda cinza e raio 16), como no
// detalhe da propriedade (PROP 05.12).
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
  identification: { gap: 8 },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  name: {
    ...typography.h4,
    ...fontVariants.inter.bold,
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
  cardTitle: {
    ...typography.h6,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  cardDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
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
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[600],
  },
  unavailableText: {
    ...fontVariants.inter.regular,
    paddingTop: 12,
    fontSize: 13,
    lineHeight: 19,
    color: colors.status.warningText,
  },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.palette.primary[50],
  },
  chipText: {
    ...fontVariants.inter.medium,
    fontSize: 13,
    lineHeight: 19,
    color: colors.brand.primary,
  },
  row: {
    minHeight: 70,
    paddingVertical: 12,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  pressed: { opacity: 0.7 },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.palette.primary[50],
  },
  initials: {
    ...fontVariants.inter.bold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  rowText: { flex: 1, gap: 4 },
  rowTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: colors.palette.grey[900],
  },
  rowSubtitle: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[500],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  seeLink: { minWidth: 44, minHeight: 44, alignItems: "flex-end", justifyContent: "center" },
  seeText: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.primary,
  },
  loadMore: { gap: 10 },
  loadedSummary: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  // SET 06.33 e 06.48: caixa com borda, ícone num círculo cinza e texto
  // centralizado.
  emptyState: {
    paddingHorizontal: 24,
    paddingVertical: 32,
    gap: 12,
    alignItems: "center",
    borderWidth: 1,
    borderColor: colors.palette.grey[200],
    borderRadius: 16,
  },
  emptyIcon: {
    width: 64,
    height: 64,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 32,
    backgroundColor: colors.palette.grey[100],
  },
  emptyTitle: {
    ...fontVariants.inter.bold,
    fontSize: 18,
    lineHeight: 26,
    textAlign: "center",
    color: colors.palette.grey[900],
  },
  emptyDescription: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    textAlign: "center",
    color: colors.palette.grey[500],
  },
  blockDescription: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  buttonText: { ...typography.h6, ...fontVariants.inter.semiBold },
  outlineButton: {
    alignSelf: "stretch",
    borderWidth: 1.5,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
  },
  inactivateButton: { borderColor: colors.palette.red[700] },
  inactivateText: { color: colors.palette.red[700] },
});
