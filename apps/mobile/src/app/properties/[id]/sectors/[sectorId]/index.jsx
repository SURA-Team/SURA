import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import StatusBadge from "@/components/ui/StatusBadge";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import {
  formatManagerName,
  sortManagersForDisplay,
} from "@/features/properties/property-presentation";
import usePropertySector, {
  SECTOR_DETAIL_COLLABORATORS,
  propertySectorRoute,
} from "@/features/properties/use-property-sector";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  isPropertySectorHistoryAvailable,
  listPropertySectorCollaborators,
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
 * Os 5 primeiros colaboradores do setor na propriedade, relidos a cada foco,
 * com o total para "Ver todos" (`listPropertyLinkedUsers` com `sectorId`).
 */
function useFirstCollaborators(propertyId, sectorId, enabled) {
  const [team, setTeam] = useState({ state: "loading", items: [], totalItems: 0 });
  const [reloadKey, setReloadKey] = useState(0);

  useFocusEffect(
    useCallback(() => {
      if (!enabled) return undefined;

      let isMounted = true;
      // Nova tentativa depois de uma falha: volta ao carregando.
      if (reloadKey > 0) setTeam((current) => ({ ...current, state: "loading" }));
      listPropertySectorCollaborators(propertyId, sectorId, {
        page: 1,
        pageSize: SECTOR_DETAIL_COLLABORATORS,
      })
        .then((result) => {
          if (!isMounted) return;
          setTeam({
            state: "ready",
            items: result.items,
            totalItems: result.pagination?.totalItems ?? result.items.length,
          });
        })
        .catch(() => {
          if (isMounted) setTeam((current) => ({ ...current, state: "error" }));
        });

      return () => {
        isMounted = false;
      };
    }, [enabled, propertyId, reloadKey, sectorId]),
  );

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { ...team, reload };
}

/**
 * Detalhe do setor na propriedade (PROP 05; SPEC-009, história 1), pelo
 * `getPropertySector` do contrato: situação, responsáveis específicos com o
 * principal, 5 colaboradores com "Ver todos" e a contagem de cargos.
 *
 * Não há "Inativar" nem "Exportar dados" (DOC-068, q11 e q15). "Ver histórico"
 * só aparece no modo mock, até a SPEC-012 (DEC-020). Os estados sem frame
 * seguem o padrão das telas de propriedades, até a UX/UI validar os textos.
 */
export default function PropertySectorScreen() {
  const { can } = useUserPermissionsState();
  const { propertyId, sectorId, propertyName, data, loadState, reload } = usePropertySector();
  // "Editar setor" troca os responsáveis do setor nesta propriedade, com a
  // permissão própria do ADR-036, que aceita o escopo `property` (SPEC-020,
  // pesquisa D11).
  const canEditManagers = can(PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE, { propertyId });
  const team = useFirstCollaborators(propertyId, sectorId, loadState === "ready");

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

  const sectorName = data?.sector.name;
  const managers = sortManagersForDisplay(data?.managers);
  const referenceName = data?.reference?.manager?.name;

  function renderTeam() {
    if (team.state === "loading") return <Text style={styles.caption}>Carregando colaboradores…</Text>;

    if (team.state === "error") {
      return (
        <View style={styles.gap8}>
          <Text style={styles.caption}>Não foi possível carregar os colaboradores.</Text>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label="Tentar novamente"
            onPress={team.reload}
            size={BUTTON_SIZES.SMALL}
            style={styles.textButton}
          />
        </View>
      );
    }

    if (team.items.length === 0) {
      return <Text style={styles.caption}>Nenhum colaborador neste setor.</Text>;
    }

    return team.items.map((person) => (
      <PersonRow key={person.id} name={person.name} subtitle={person.jobTitle?.name} />
    ));
  }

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
              ? `Veja equipe, cargos e responsáveis do ${sectorName}${propertyName ? ` na ${propertyName}` : ""}.`
              : undefined
          }
          title="Detalhes do setor"
        />

        {loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={reload} />
        ) : (
          <>
            <Card elevated style={styles.gap10} variant={CARD_VARIANTS.WARM}>
              <View style={styles.nameRow}>
                <Text style={styles.sectorName}>{sectorName}</Text>
                {/* Selo da situação, como no frame do PROP 05; sem a situação (Usuários
                    fora do ar), não aparece. */}
                {data.link?.status === "withCollaborators" ? (
                  <StatusBadge
                    background={colors.palette.green[50]}
                    color={colors.palette.green[900]}
                    label="Com colaboradores"
                  />
                ) : null}
                {data.link?.status === "withoutCollaborators" ? (
                  <StatusBadge label="Sem colaboradores" />
                ) : null}
              </View>
              {propertyName ? (
                <Text style={styles.body}>{`Propriedade selecionada: ${propertyName}`}</Text>
              ) : null}
              {canEditManagers ? (
                <Button
                  iconLeft="edit"
                  iconSize={16}
                  label="Editar setor"
                  onPress={() =>
                    router.push(propertySectorRoute(propertyId, sectorId, propertyName, "edit"))
                  }
                  size={BUTTON_SIZES.MEDIUM}
                  style={styles.actionButton}
                  textStyle={styles.actionText}
                />
              ) : null}
            </Card>

            <Card elevated style={styles.gap10} title="Resumo do setor" variant={CARD_VARIANTS.WARM}>
              <View style={styles.tiles}>
                <Tile
                  label="Colaboradores"
                  value={typeof data.collaboratorsCount === "number" ? data.collaboratorsCount : "—"}
                />
                <Tile label="Cargos ativos" value={data.jobTitles?.length ?? 0} />
              </View>
            </Card>

            <Card
              elevated
              style={styles.gap8}
              title={`Responsável pelo ${sectorName}`}
              variant={CARD_VARIANTS.WARM}
            >
              {managers.length > 0 ? (
                managers.map((manager) => (
                  <PersonRow
                    badge={manager.primary ? <Chip label="Principal" /> : null}
                    key={manager.id}
                    name={formatManagerName(manager)}
                  />
                ))
              ) : (
                // Sem responsável específico, vale o da propriedade (RN-ORG-46 e RN-ORG-48).
                <View style={styles.gap4}>
                  <Text style={styles.caption}>Vale o responsável da propriedade.</Text>
                  {referenceName ? <Text style={styles.managerName}>{referenceName}</Text> : null}
                </View>
              )}
            </Card>

            <Card
              elevated
              headerRight={
                team.state === "ready" && team.totalItems > SECTOR_DETAIL_COLLABORATORS ? (
                  <Button
                    buttonStyle={BUTTON_STYLES.CLEAR}
                    label="Ver todos"
                    onPress={() =>
                      router.push(
                        propertySectorRoute(propertyId, sectorId, propertyName, "collaborators"),
                      )
                    }
                    size={BUTTON_SIZES.SMALL}
                    textStyle={styles.linkText}
                  />
                ) : null
              }
              style={styles.gap10}
              title={`Colaboradores do ${sectorName}`}
              variant={CARD_VARIANTS.WARM}
            >
              {renderTeam()}
            </Card>

            {isPropertySectorHistoryAvailable() ? (
              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                label="Ver histórico"
                onPress={() =>
                  router.push(propertySectorRoute(propertyId, sectorId, propertyName, "history"))
                }
                size={BUTTON_SIZES.LARGE}
                style={styles.historyButton}
                textStyle={styles.actionText}
              />
            ) : null}
          </>
        )}
      </ScrollView>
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
  gap4: { gap: 4 },
  gap8: { gap: 8 },
  gap10: { gap: 10 },
  nameRow: {
    minHeight: 44,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 10,
  },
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
  actionButton: { height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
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
  textButton: { alignSelf: "flex-start", paddingHorizontal: 0 },
  linkText: { ...fontVariants.inter.semiBold, fontSize: 12, lineHeight: 16 },
  historyButton: { borderRadius: 8 },
});
