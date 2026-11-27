import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import PageHeading from "@/components/ui/PageHeading";
import LinkCard from "@/features/links/components/LinkCard";
import { LinkLoadError, LinkLoading, LinkNoAccess } from "@/features/links/components/LinkStates";
import { countLabel } from "@/features/links/link-messages";
import {
  LINK_TYPES,
  canEditLinkType,
  canSeeLinkType,
  canSeeLinks,
} from "@/features/links/link-permissions";
import { typeEditabilityBadge } from "@/features/links/link-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import useLinkPermissionsState from "@/features/links/use-link-permissions";
import { listJobTitles } from "@/services/job-titles/job-titles-service";
import { listRoles } from "@/services/job-title-roles/job-title-roles-service";
import { PERMISSIONS, isAdmin } from "@/services/permissions/permissions-service";
import { listSectors } from "@/services/sectors/sectors-service";
import { listUsers } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

// Os dois tipos de propriedade (ADR-017).
const PROPERTY_TYPES_COUNT = 2;

// VINC 02 e 08: descrições, ícones e o contador de cada tipo. Os ícones são os
// do menu; o de Perfis, que os frames revisados não têm, é o de Usuários
// (TASK-ORG-045). A descrição de Cargos continua a da especificação (6.1) até
// a decisão sobre Perfis em Vínculos (TASK-DOC-071).
const LINK_TYPE_CARDS = [
  {
    type: LINK_TYPES.PROPERTIES,
    icon: "building",
    title: "Propriedades",
    description: "Setores de cada tipo de propriedade",
    count: () => Promise.resolve(PROPERTY_TYPES_COUNT),
    countLabel: (count) => countLabel(count, "tipo", "tipos"),
  },
  {
    type: LINK_TYPES.SECTORS,
    icon: "grid",
    title: "Setores",
    description: "Cargos de cada setor",
    count: () => listSectors({ page: 1, pageSize: 1 }).then((r) => r.pagination.totalItems),
    countLabel: (count) => countLabel(count, "setor", "setores"),
  },
  {
    type: LINK_TYPES.JOB_TITLES,
    icon: "briefcase",
    title: "Cargos",
    description: "Perfis e cargo superior de cada cargo",
    count: (context) =>
      listJobTitles({ page: 1, pageSize: 1 }, context).then((r) => r.pagination.totalItems),
    countLabel: (count) => countLabel(count, "cargo", "cargos"),
  },
  {
    type: LINK_TYPES.ROLES,
    icon: "users",
    title: "Perfis",
    description: "Permissões de cada perfil",
    count: (context) =>
      listRoles({ page: 1, pageSize: 1 }, context).then((r) => r.pagination.totalItems),
    countLabel: (count) => countLabel(count, "perfil", "perfis"),
  },
];

// Situação do aviso de administrador único (VINC 08).
const SINGLE_ADMIN = Object.freeze({
  UNKNOWN: "unknown",
  SINGLE: "single",
  SEVERAL: "several",
  ERROR: "error",
});

/**
 * Há um só administrador ativo? `listUsers` com `role=admin` e
 * `status=active`: o aviso aparece quando `totalItems` é 1 (ADR-030 e seção 6.1
 * da especificação). A falha da consulta é propagada: a tela mostra o estado de
 * erro, e não o silêncio (SPEC-020, US4, FR-021).
 */
async function hasSingleAdmin(context) {
  const response = await listUsers(
    { page: 1, pageSize: 1, filters: { role: "admin", status: "active" } },
    context,
  );
  return response.pagination.totalItems === 1;
}

/**
 * Vínculos: escolha do tipo de vínculo (VINC 01, 02, 02.1 a 02.4 e 08;
 * FEAT-ORG-008 e TASK-ORG-018). Só aparecem os tipos que a pessoa pode
 * consultar ou editar, com "Pode editar" ou "Só consulta".
 */
export default function LinksScreen() {
  const context = useServiceContext();
  const {
    permissions,
    isLoaded: permissionsLoaded,
    hasError: permissionsFailed,
    reload: reloadPermissions,
  } = useLinkPermissionsState();
  const [counts, setCounts] = useState({});
  const [singleAdmin, setSingleAdmin] = useState(SINGLE_ADMIN.UNKNOWN);
  const isMountedRef = useRef(true);

  const visibleCards = LINK_TYPE_CARDS.filter((card) => canSeeLinkType(permissions, card.type));

  // Consulta só o aviso de administrador único; "Tentar novamente" repete só ela.
  const loadSingleAdmin = useCallback(() => {
    hasSingleAdmin(context)
      .then((single) => {
        if (isMountedRef.current) setSingleAdmin(single ? SINGLE_ADMIN.SINGLE : SINGLE_ADMIN.SEVERAL);
      })
      .catch(() => {
        if (isMountedRef.current) setSingleAdmin(SINGLE_ADMIN.ERROR);
      });
  }, [context]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  // Recarrega a cada foco: as contagens mudam com os cadastros. O aviso de
  // administrador único volta a cada acesso enquanto a situação durar.
  const loadSummary = useCallback(() => {
    if (!permissionsLoaded || !canSeeLinks(permissions)) return undefined;

    let isMounted = true;

    LINK_TYPE_CARDS.filter((card) => canSeeLinkType(permissions, card.type)).forEach((card) => {
      // Cargos aparece só com `users.roles.read`, mas a contagem é do catálogo.
      if (card.type === LINK_TYPES.JOB_TITLES && !permissions.includes(PERMISSIONS.JOB_TITLES_READ)) {
        return;
      }

      card
        .count(context)
        .then((count) => {
          if (isMounted) setCounts((current) => ({ ...current, [card.type]: count }));
        })
        .catch(() => {});
    });

    if (isAdmin(context.roles)) loadSingleAdmin();

    return () => {
      isMounted = false;
    };
  }, [context, loadSingleAdmin, permissions, permissionsLoaded]);

  useFocusEffect(loadSummary);

  useHardwareBack(
    useCallback(() => {
      router.replace("/home");
      return true;
    }, []),
  );

  function renderContent() {
    if (permissionsFailed) {
      return <LinkLoadError entity="os tipos de vínculo" onRetry={reloadPermissions} />;
    }

    // VINC 02.2 revisado: cinco cartões e "Carregando os tipos de vínculo…".
    if (!permissionsLoaded) return <LinkLoading count={5} entity="os tipos de vínculo" />;

    if (!canSeeLinks(permissions)) {
      return <LinkNoAccess access="o acesso aos tipos de vínculo" />;
    }

    return (
      <>
        <View style={styles.list}>
          {visibleCards.map((card) => (
            <LinkCard
              badges={[typeEditabilityBadge(canEditLinkType(permissions, card.type))]}
              icon={card.icon}
              key={card.type}
              lines={[card.description]}
              meta={counts[card.type] === undefined ? undefined : card.countLabel(counts[card.type])}
              onPress={() => router.push(`/links/${card.type}`)}
              title={card.title}
            />
          ))}
        </View>
        <Text style={styles.footer}>Você vê só os tipos que pode consultar ou editar.</Text>
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        {/*
          VINC 08: fixo, sem ação de fechar. PENDENTE na especificação (6.1): o
          destino de "Ver perfis", por isso o link não aparece.
        */}
        {singleAdmin === SINGLE_ADMIN.SINGLE ? (
          <InlineAlert
            description="O SURA precisa de ao menos dois. Dê o perfil de administrador a mais uma pessoa."
            title="Só existe um administrador"
            tone={ALERT_TONES.WARNING}
          />
        ) : null}

        {/*
          Falha da consulta do aviso (SPEC-020, US4, FR-021): o mesmo aviso, no
          tom de erro, com "Tentar novamente". Desenho recomendado na DEC-019,
          que aguarda a resposta da UX/UI.
        */}
        {singleAdmin === SINGLE_ADMIN.ERROR ? (
          <View style={styles.singleAdminError}>
            <InlineAlert
              title="Não foi possível verificar os administradores."
              tone={ALERT_TONES.DANGER}
            />
            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              label="Tentar novamente"
              onPress={loadSingleAdmin}
              size={BUTTON_SIZES.SMALL}
              style={styles.singleAdminRetry}
            />
          </View>
        ) : null}

        <PageHeading subtitle="Escolha o que você quer organizar." title="Vínculos" />

        {renderContent()}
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
  list: { gap: 16 },
  singleAdminError: { gap: 8 },
  singleAdminRetry: { alignSelf: "flex-start" },
  // VINC 02 revisado: 14 px, na cor da descrição dos cartões.
  footer: {
    fontSize: 14,
    lineHeight: 17,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
});
