import { router } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import StatusBadge from "@/components/ui/StatusBadge";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import { formatDate } from "@/features/properties/property-presentation";
import usePropertySector, {
  exportFailedDialog,
  exportedDialog,
} from "@/features/properties/use-property-sector";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  exportPropertySectorData,
  inactivatePropertySector,
} from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

function Tile({ value, label }) {
  return (
    <View style={styles.tile}>
      <Text style={styles.tileValue}>{value}</Text>
      <Text style={styles.tileLabel}>{label}</Text>
    </View>
  );
}

/**
 * Detalhe do setor na propriedade (PROP 05). Só mock: o contrato não tem a
 * operação (pendência da seção 5.7 da especificação de UX/UI), nem a
 * inativação do setor numa única propriedade e a exportação, que o frame
 * desenha.
 */
export default function PropertySectorScreen() {
  const { user } = useAuth();
  const { can } = useUserPermissionsState();
  const { propertyId, sectorId, data, setData, loadState, reload } = usePropertySector();
  const canInactivate = can(PERMISSIONS.SECTORS_UPDATE);
  // "Editar setor" troca os responsáveis do setor nesta propriedade
  // (`replacePropertySectorManagers`), com a permissão própria do ADR-036, que
  // aceita o escopo `property` (SPEC-020, pesquisa D11).
  const canEditManagers = can(PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE, { propertyId });
  const [dialog, setDialog] = useState(null);
  const [notice, setNotice] = useState(null);

  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}`);
  }, [propertyId]);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, [leave]),
  );

  async function confirmInactivation() {
    try {
      setData(await inactivatePropertySector(propertyId, sectorId, { roles: user?.roles }));
      setDialog(null);
      setNotice("Setor inativado.");
    } catch (error) {
      setDialog({
        iconName: "alert",
        title: error?.code === "FORBIDDEN" ? "Sem permissão para esta ação" : "Não foi possível inativar",
        description:
          error?.code === "FORBIDDEN"
            ? "Seu perfil não permite inativar setores. Fale com o administrador do SURA."
            : "Não foi possível salvar. Tente novamente.",
        primaryAction: { label: "Entendi" },
      });
    }
  }

  async function handleExport() {
    try {
      const report = await exportPropertySectorData(propertyId, sectorId);
      setDialog(exportedDialog(report));
    } catch {
      setDialog(exportFailedDialog());
    }
  }

  const sectorName = data?.sector.name;

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={leave}
          subtitle={
            data
              ? `Veja equipe, cargos e atividades do ${sectorName} na ${data.property.name}.`
              : undefined
          }
          title="Detalhes do setor"
        />
        {notice ? <InlineNotice message={notice} tone={NOTICE_TONES.SUCCESS} /> : null}

        {loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={reload} />
        ) : (
          <>
            <Card elevated style={styles.gap10} variant={CARD_VARIANTS.WARM}>
              <View style={styles.nameRow}>
                <Text style={styles.sectorName}>{sectorName}</Text>
                <StatusBadge
                  background={data.sector.status === "active" ? colors.palette.green[50] : colors.palette.grey[200]}
                  color={data.sector.status === "active" ? colors.palette.green[900] : colors.palette.grey[700]}
                  label={data.sector.status === "active" ? "Ativo" : "Inativo"}
                />
              </View>
              <Text style={styles.body}>Propriedade selecionada: {data.property.name}</Text>
              <View style={styles.tiles}>
                <Tile label="colaboradores" value={data.collaboratorsCount} />
                <Tile label="cargos ativos" value={data.jobTitlesCount} />
              </View>
              {canInactivate || canEditManagers ? (
                <View style={styles.actions}>
                  {canInactivate && data.sector.status === "active" ? (
                    <Button
                      buttonStyle={BUTTON_STYLES.OUTLINE}
                      iconColor={colors.palette.red[700]}
                      iconLeft="minus-circle"
                      iconSize={16}
                      label="Inativar"
                      onPress={() =>
                        setDialog({
                          iconName: "alert",
                          title: "Inativar setor?",
                          description:
                            "Este setor deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.",
                          primaryAction: {
                            label: "Inativar",
                            buttonStyle: BUTTON_STYLES.DANGER,
                            onPress: confirmInactivation,
                            closeOnPress: false,
                          },
                          secondaryAction: { label: "Cancelar" },
                        })
                      }
                      size={BUTTON_SIZES.MEDIUM}
                      style={[styles.actionButton, styles.inactivateButton]}
                      textStyle={[styles.actionText, styles.inactivateText]}
                    />
                  ) : null}
                  {canEditManagers ? (
                    <Button
                      label="Editar setor"
                      onPress={() => router.push(`/properties/${propertyId}/sectors/${sectorId}/edit`)}
                      size={BUTTON_SIZES.MEDIUM}
                      style={styles.actionButton}
                      textStyle={styles.actionText}
                    />
                  ) : null}
                </View>
              ) : null}
            </Card>

            <Card elevated style={styles.gap8} title={`Responsável pelo ${sectorName}`} variant={CARD_VARIANTS.WARM}>
              {data.managers.length > 0 ? (
                data.managers.map((manager) => (
                  <View key={manager.id}>
                    <Text style={styles.managerName}>{manager.name}</Text>
                    <Text style={styles.caption}>{manager.jobTitle}</Text>
                  </View>
                ))
              ) : (
                // Sem responsável específico, vale o da propriedade (RN-ORG-46).
                <Text style={styles.caption}>Vale o responsável da propriedade.</Text>
              )}
            </Card>

            <Card elevated style={styles.gap10} title={`Colaboradores do ${sectorName}`} variant={CARD_VARIANTS.WARM}>
              {data.collaborators.map((person) => (
                <PersonRow key={person.id} name={person.name} subtitle={person.jobTitle} />
              ))}
            </Card>

            <Card
              elevated
              headerRight={
                <Button
                  buttonStyle={BUTTON_STYLES.CLEAR}
                  label="Ver histórico"
                  onPress={() => router.push(`/properties/${propertyId}/sectors/${sectorId}/history`)}
                  size={BUTTON_SIZES.SMALL}
                  textStyle={styles.linkText}
                />
              }
              style={styles.gap10}
              title={`Histórico do ${sectorName}`}
              variant={CARD_VARIANTS.WARM}
            >
              <View style={styles.history}>
                {data.recentHistory.map((entry) => (
                  <View key={`${entry.occurredAt}-${entry.title}`}>
                    <Text style={styles.historyDate}>{formatDate(entry.occurredAt)}</Text>
                    <Text style={styles.historyText}>{entry.title}</Text>
                  </View>
                ))}
              </View>
            </Card>

            <Button
              label={`Exportar dados do ${sectorName}`}
              onPress={handleExport}
              size={BUTTON_SIZES.LARGE}
              style={styles.exportButton}
              textStyle={styles.actionText}
            />
          </>
        )}
      </ScrollView>

      <AppModal
        {...(dialog ?? {})}
        onRequestClose={() => setDialog(null)}
        visible={Boolean(dialog)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    paddingBottom: 24,
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  gap8: { gap: 8 },
  gap10: { gap: 10 },
  nameRow: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: 10 },
  sectorName: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    flexShrink: 1,
    color: colors.wireframe.heading,
  },
  body: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  tiles: { flexDirection: "row", gap: 18 },
  tile: {
    flex: 1,
    paddingHorizontal: 10,
    paddingVertical: 8,
    borderWidth: 1,
    borderColor: colors.palette.primary[100],
    borderRadius: 8,
    backgroundColor: colors.palette.primary[50],
  },
  tileValue: {
    ...typography.h5,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
  },
  tileLabel: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  actions: { flexDirection: "row", gap: 18 },
  actionButton: { flex: 1, height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  inactivateButton: { borderColor: colors.palette.red[700] },
  inactivateText: { color: colors.palette.red[900] },
  managerName: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  history: { gap: 8 },
  historyDate: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[800],
  },
  historyText: {
    ...typography.small,
    ...fontVariants.inter.medium,
    color: colors.wireframe.historyText,
  },
  linkText: { ...fontVariants.inter.semiBold, fontSize: 12, lineHeight: 16 },
  exportButton: { borderRadius: 8 },
});
