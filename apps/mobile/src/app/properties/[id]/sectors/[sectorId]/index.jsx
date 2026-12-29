import { router, useFocusEffect } from "expo-router";
import { Fragment, useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import StatusBadge from "@/components/ui/StatusBadge";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import HistoryLinkRow from "@/features/history/components/HistoryLinkRow";
import { PrimaryManagerBadge } from "@/features/properties/components/PropertyManagersList";
import { SectorInfoNote, SectorSavedNotice } from "@/features/properties/components/PropertySectorParts";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import {
  formatManagerName,
  sortManagersForDisplay,
} from "@/features/properties/property-presentation";
import usePropertySector, {
  SECTOR_DETAIL_COLLABORATORS,
  loadStateForSectorError,
  propertySectorRoute,
  takePropertySectorNotice,
} from "@/features/properties/use-property-sector";
import useHardwareBack from "@/hooks/useHardwareBack";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { listPropertySectorCollaborators } from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

function Tile({ value, label }) {
  return (
    <View style={styles.tile}>
      <Text style={styles.tileValue}>{value}</Text>
      <Text style={styles.tileLabel}>{label}</Text>
    </View>
  );
}

/** Selo da situação no cartão do setor (PROP 09.03). */
function SectorBadge(props) {
  return <StatusBadge {...props} style={styles.badge} textStyle={styles.badgeText} />;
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
        .catch((error) => {
          if (!isMounted) return;
          // Sem `users.links.read`, a lista é recusada (DEC-059): mensagem própria,
          // sem "Tentar novamente" (DEC-057, q9).
          const state = loadStateForSectorError(error) === "forbidden" ? "forbidden" : "error";
          setTeam((current) => ({ ...current, state }));
        });

      return () => {
        isMounted = false;
      };
    }, [enabled, propertyId, reloadKey, sectorId]),
  );

  const reload = useCallback(() => setReloadKey((key) => key + 1), []);

  return { ...team, reload };
}

/** "Recepcionista · Hotel Batel": o cargo e a propriedade de quem trabalha no setor. */
function personLink(person, propertyName) {
  return [person.jobTitle?.name, propertyName].filter(Boolean).join(" · ");
}

/**
 * Detalhe do setor na propriedade (PROP 09.03 a 09.13; SPEC-009, história 1),
 * pelo `getPropertySector` do contrato: situação, contagens, responsáveis
 * específicos com o principal, 5 colaboradores com "Ver todos (N)" e os cargos
 * do setor.
 *
 * - "Editar" fica no cartão dos responsáveis, só com a permissão própria do
 *   ADR-036, que aceita o escopo `property` (SPEC-020, pesquisa D11; PROP 09.06).
 * - Sem responsável específico, vale o da propriedade (RN-ORG-46 e RN-ORG-48;
 *   PROP 09.04).
 * - Os responsáveis do setor aparecem sem "cargo · propriedade": o contrato não
 *   traz o cargo deles (`PropertySectorManager`), e o cargo sai do frame
 *   (DEC-057, q4).
 * - Os cargos aparecem só na contagem "Cargos ativos", sem a lista (DEC-057, q6). A
 *   lista do setor mantém o cargo inativado (RN-ORG-99), por isso só os ativos contam.
 * - Na propriedade inativa, "Editar" some e o bloco mostra "Sem responsável"
 *   (DEC-057, q8). O detalhe não traz a situação da propriedade, mas só ela fica
 *   sem principal (RN-ORG-21 e RN-ORG-34): sem responsável próprio e sem o da
 *   propriedade na referência, a propriedade está inativa.
 * - Sem `users.links.read`, a lista de colaboradores mostra a mensagem de sem
 *   permissão, sem "Tentar novamente" (DEC-057, q9; DEC-059).
 * - Os nomes vêm depois de "setor" e de "propriedade", porque o artigo dos
 *   frames muda com o nome ("da Recepção no Hotel Batel").
 *
 * Não há "Inativar" nem "Exportar dados" (DOC-068, q11 e q15). O acesso ao
 * histórico só aparece com `structures.history.read` no alcance da propriedade
 * (SPEC-012, cenário 2.6; HIST 12.26).
 */
export default function PropertySectorScreen() {
  const { can } = useUserPermissionsState();
  const { propertyId, sectorId, propertyName, propertyCity, data, loadState, isOffline, reload } =
    usePropertySector();
  const canEditManagers = can(PERMISSIONS.PROPERTY_SECTOR_MANAGERS_UPDATE, { propertyId });
  const canReadHistory = can(PERMISSIONS.HISTORY_READ, { propertyId });
  const team = useFirstCollaborators(propertyId, sectorId, loadState === "ready");
  // Aviso da edição salva (PROP 09.23), deixado pela tela de edição.
  const [notice, setNotice] = useState(null);
  const hideNotice = useCallback(() => setNotice(null), []);

  useFocusEffect(
    useCallback(() => {
      const message = takePropertySectorNotice(propertyId, sectorId);
      if (message) setNotice(message);
    }, [propertyId, sectorId]),
  );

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
  const propertyLabel = [propertyName, propertyCity].filter(Boolean).join(" — ");
  const managers = sortManagersForDisplay(data?.managers);
  const referenceName = data?.reference?.manager?.name;
  const isPropertyInactive = Boolean(data) && managers.length === 0 && !data.reference?.manager;
  const collaboratorsCount = data?.collaboratorsCount;

  function retryAll() {
    reload();
    team.reload();
  }

  function renderTeam() {
    if (team.state === "loading") return <Text style={styles.caption}>Carregando colaboradores…</Text>;

    if (team.state === "forbidden") {
      return <Text style={styles.caption}>Seu perfil não permite ver os colaboradores deste setor.</Text>;
    }

    if (team.state === "error") {
      return (
        <View style={styles.gap8}>
          <Text style={styles.caption}>
            Não foi possível carregar os colaboradores agora. Tente novamente em alguns instantes.
          </Text>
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
      return <Text style={styles.caption}>Ninguém trabalha neste setor nesta propriedade ainda.</Text>;
    }

    return team.items.map((person, index) => (
      <Fragment key={person.id}>
        {index > 0 ? <View style={styles.divider} /> : null}
        <PersonRow name={person.name} subtitle={personLink(person, propertyName)} />
      </Fragment>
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
            sectorName
              ? `Veja equipe, cargos e responsáveis do setor ${sectorName}${
                  propertyLabel ? ` na propriedade ${propertyLabel}` : ""
                }.`
              : undefined
          }
          title="Detalhes do setor"
          variant="frame"
        />

        {loadState !== "ready" ? (
          <PropertySectorStates
            loadState={loadState}
            onBack={() => router.replace(`/properties/${propertyId}`)}
            onHome={() => router.replace("/home")}
            onRetry={reload}
          />
        ) : (
          <>
            {isOffline ? (
              <OfflineBanner
                action={{ label: "Tentar novamente", onPress: retryAll }}
                message="Sem internet. Você está vendo os últimos dados carregados."
              />
            ) : null}

            <Card style={styles.gap8}>
              <View style={styles.nameRow}>
                <Text style={styles.sectorName}>{sectorName}</Text>
                {/* Sem a situação (Usuários fora do ar), o selo não aparece. Na
                    propriedade inativa, o selo é o dela (PROP 09.49). */}
                {isPropertyInactive ? <SectorBadge label="Propriedade inativa" /> : null}
                {!isPropertyInactive && data.link?.status === "withCollaborators" ? (
                  <SectorBadge
                    background={colors.wireframe.badgeActiveSurface}
                    color={colors.wireframe.badgeActiveText}
                    label="Com colaboradores"
                  />
                ) : null}
                {!isPropertyInactive && data.link?.status === "withoutCollaborators" ? (
                  <SectorBadge label="Sem colaboradores" />
                ) : null}
              </View>
              {propertyName ? (
                <Text style={styles.caption}>{propertyLabel}</Text>
              ) : null}
            </Card>

            <Card>
              <View style={styles.tiles}>
                <Tile
                  label="Colaboradores"
                  value={typeof collaboratorsCount === "number" ? collaboratorsCount : "—"}
                />
                <Tile
                  label="Cargos ativos"
                  value={(data.jobTitles ?? []).filter((item) => item.status === "active").length}
                />
              </View>
            </Card>

            <Card
              headerRight={
                canEditManagers && !isPropertyInactive ? (
                  <Button
                    buttonStyle={BUTTON_STYLES.CLEAR}
                    label="Editar"
                    onPress={() =>
                      router.push(propertySectorRoute(propertyId, sectorId, { name: propertyName, city: propertyCity }, "edit"))
                    }
                    size={BUTTON_SIZES.SMALL}
                    style={styles.headerLink}
                    textStyle={styles.linkText}
                  />
                ) : null
              }
              style={styles.section}
              title="Responsáveis"
              titleStyle={styles.sectionTitle}
            >
              {isPropertyInactive ? (
                <SectorInfoNote message="Sem responsável" />
              ) : managers.length > 0 ? (
                managers.map((manager, index) => (
                  <Fragment key={manager.id}>
                    {index > 0 ? <View style={styles.divider} /> : null}
                    <PersonRow
                      badge={manager.primary ? <PrimaryManagerBadge /> : null}
                      name={formatManagerName(manager)}
                    />
                  </Fragment>
                ))
              ) : (
                <View style={styles.gap12}>
                  <SectorInfoNote message="Este setor não tem responsável próprio. Quem responde é o responsável da propriedade." />
                  {referenceName ? (
                    <PersonRow
                      name={referenceName}
                      subtitle={
                        propertyName
                          ? `Responsável pela propriedade ${propertyLabel}`
                          : "Responsável pela propriedade"
                      }
                    />
                  ) : null}
                </View>
              )}
            </Card>

            <Card
              headerRight={
                team.state === "ready" && team.totalItems > SECTOR_DETAIL_COLLABORATORS ? (
                  <Button
                    buttonStyle={BUTTON_STYLES.CLEAR}
                    label={`Ver todos (${team.totalItems})`}
                    onPress={() =>
                      router.push(
                        propertySectorRoute(propertyId, sectorId, { name: propertyName, city: propertyCity }, "collaborators", sectorName),
                      )
                    }
                    size={BUTTON_SIZES.SMALL}
                    style={styles.headerLink}
                    textStyle={styles.linkText}
                  />
                ) : null
              }
              style={styles.section}
              title="Colaboradores"
              titleStyle={styles.sectionTitle}
            >
              {renderTeam()}
            </Card>

            {canReadHistory ? (
              <Card>
                <HistoryLinkRow
                  description="Alterações e trocas de responsáveis"
                  onPress={() =>
                    router.push(
                      propertySectorRoute(propertyId, sectorId, { name: propertyName, city: propertyCity }, "history", sectorName),
                    )
                  }
                  title="Histórico do setor nesta propriedade"
                />
              </Card>
            ) : null}
          </>
        )}
      </ScrollView>
      <SectorSavedNotice message={notice} onHide={hideNotice} />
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
    paddingTop: 11,
    gap: 16,
  },
  gap6: { gap: 6 },
  gap8: { gap: 8 },
  gap12: { gap: 12 },
  nameRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  badge: { minHeight: 0, paddingHorizontal: 8, paddingVertical: 2, borderRadius: 999 },
  badgeText: { fontSize: 11, lineHeight: 16 },
  // Valores do PROP 09.03: cartões brancos com borda cinza 200 e raio 16;
  // títulos em 16, links em 14 e os números em 22 sobre o lilás.
  sectorName: {
    fontSize: 20,
    lineHeight: 29,
    ...fontVariants.inter.bold,
    flexShrink: 1,
    color: colors.palette.grey[900],
  },
  section: { gap: 12 },
  sectionTitle: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  divider: { height: 1, backgroundColor: colors.palette.grey[200] },
  tiles: { flexDirection: "row", gap: 8 },
  tile: {
    flex: 1,
    alignItems: "center",
    gap: 2,
    paddingHorizontal: 2,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  tileValue: {
    fontSize: 22,
    lineHeight: 32,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
  },
  tileLabel: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.medium,
    color: colors.palette.grey[600],
  },
  actionButton: { height: 44, borderRadius: 8, paddingHorizontal: 16 },
  actionText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  managerName: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  caption: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  textButton: { alignSelf: "flex-start", paddingHorizontal: 0 },
  // Encostado à direita e da altura do título: as margens descontam o respiro dos 44 de
  // toque, que no navegador não podem vir do `hitSlop`.
  headerLink: {
    height: "auto",
    minHeight: 44,
    marginVertical: -10.5,
    paddingHorizontal: 12,
    marginHorizontal: -12,
    borderWidth: 0,
  },
  linkText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  historyButton: { borderRadius: 8 },
});
