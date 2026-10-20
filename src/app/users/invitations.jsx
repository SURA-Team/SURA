import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import Pagination from "@/components/ui/Pagination";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import InvitationCard from "@/features/users/components/InvitationCard";
import { describeInvitationSummary } from "@/features/users/user-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  USER_STATUS,
  cancelInvitation,
  listInvitations,
  resendInvitation,
} from "@/services/users/users-service";
import { colors, fontVariants, typography } from "@/theme";

const LOAD_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  FORBIDDEN: "forbidden",
});

const INVALID_STATE_MESSAGE = "Esta ação não está disponível para a situação atual do usuário.";

/**
 * Página de convites e a contagem do resumo. As contagens por situação saem
 * do `totalItems` de cada filtro, para não depender só da página aberta.
 */
async function loadInvitations(page, context) {
  const [current, invited, expired] = await Promise.all([
    listInvitations({ page }, context),
    listInvitations({ pageSize: 1, status: USER_STATUS.INVITED }, context),
    listInvitations({ pageSize: 1, status: USER_STATUS.INVITATION_EXPIRED }, context),
  ]);

  return {
    ...current,
    summary: {
      total: current.pagination.totalItems,
      invited: invited.pagination.totalItems,
      expired: expired.pagination.totalItems,
    },
  };
}

export default function InvitationsScreen() {
  const insets = useSafeAreaInsets();
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInvite = permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState(null);
  const [loadState, setLoadState] = useState(LOAD_STATE.LOADING);
  // Aviso no topo depois de uma ação: `{ tone, title, description }`.
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(null);
  const [toCancel, setToCancel] = useState(null);

  const reload = useCallback(() => {
    if (!canInvite) return undefined;

    let isMounted = true;
    setLoadState(LOAD_STATE.LOADING);

    loadInvitations(page, context)
      .then((nextResponse) => {
        if (!isMounted) return;
        setResponse(nextResponse);
        setLoadState(LOAD_STATE.READY);
      })
      .catch((error) => {
        if (!isMounted) return;
        setLoadState(error?.code === "FORBIDDEN" ? LOAD_STATE.FORBIDDEN : LOAD_STATE.ERROR);
      });

    return () => {
      isMounted = false;
    };
  }, [canInvite, context, page]);

  useFocusEffect(reload);

  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/users");
  }, []);

  useHardwareBack(
    useCallback(() => {
      leave();
      return true;
    }, [leave]),
  );

  function handleInvalidState() {
    setNotice({ tone: ALERT_TONES.WARNING, title: INVALID_STATE_MESSAGE });
    reload();
  }

  // Reenviar não pede confirmação (seção 6). Só informa sucesso depois da
  // resposta.
  async function handleResend(invitation) {
    setBusy({ id: invitation.id, action: "resend" });
    setNotice(null);

    try {
      const updated = await resendInvitation(invitation.id, context);
      setResponse((current) => ({
        ...current,
        items: current.items.map((item) => (item.id === updated.id ? updated : item)),
      }));
      setNotice({
        tone: ALERT_TONES.SUCCESS,
        title: "Convite reenviado",
        description: `Enviamos um novo e-mail para ${invitation.email}. O prazo foi renovado por 24 horas.`,
      });
      // A situação pode ter mudado de expirado para convidado: o resumo também.
      reload();
    } catch (error) {
      if (error?.code === "USER_INVALID_STATE") handleInvalidState();
      else {
        setNotice({
          tone: ALERT_TONES.DANGER,
          title: "Não foi possível reenviar o convite",
          description: "Verifique sua conexão e tente novamente.",
        });
      }
    } finally {
      setBusy(null);
    }
  }

  async function confirmCancel() {
    const invitation = toCancel;
    setToCancel(null);
    setBusy({ id: invitation.id, action: "cancel" });
    setNotice(null);

    try {
      await cancelInvitation(invitation.id, context);
      setNotice({
        tone: ALERT_TONES.SUCCESS,
        title: "Convite cancelado",
        description: `O convite para ${invitation.email} foi cancelado e a senha temporária deixou de valer.`,
      });
      reload();
    } catch (error) {
      if (error?.code === "USER_INVALID_STATE") handleInvalidState();
      else {
        setNotice({
          tone: ALERT_TONES.DANGER,
          title: "Não foi possível cancelar o convite",
          description: "O convite continua pendente. Tente novamente em instantes.",
        });
      }
    } finally {
      setBusy(null);
    }
  }

  const inviteButton = (
    <Button
      disabled={loadState === LOAD_STATE.LOADING}
      label="Convidar colaborador"
      onPress={() => router.push("/users/invite")}
      size={BUTTON_SIZES.LARGE}
      style={styles.inviteButton}
    />
  );

  function renderBody() {
    if (isLoadingPermissions) return <SkeletonList count={3} label="Carregando convites…" />;

    if (!canInvite || loadState === LOAD_STATE.FORBIDDEN) {
      return (
        <EmptyState
          action={{ label: "Voltar ao início", onPress: () => router.replace("/home") }}
          description="Fale com um administrador para liberar a consulta de convites pendentes."
          iconName="lock"
          title="Você não tem acesso aos convites"
        />
      );
    }

    if (loadState === LOAD_STATE.LOADING && !response) {
      return (
        <>
          <SkeletonList count={3} label="Carregando convites…" />
          {inviteButton}
        </>
      );
    }

    if (loadState === LOAD_STATE.ERROR) {
      return (
        <EmptyState
          action={{ buttonStyle: BUTTON_STYLES.OUTLINE, label: "Tentar novamente", onPress: reload }}
          alert
          description="Verifique sua conexão e tente novamente."
          iconName="offline"
          title="Não foi possível carregar os convites"
        />
      );
    }

    const items = response?.items ?? [];

    if (items.length === 0) {
      return (
        <>
          {notice ? <InlineAlert {...notice} /> : null}
          <EmptyState
            action={{ label: "Convidar colaborador", onPress: () => router.push("/users/invite") }}
            description="Os convites enviados aparecem aqui até serem aceitos ou expirarem."
            iconName="clock-outline"
            title="Nenhum convite pendente"
          />
        </>
      );
    }

    return (
      <>
        {notice ? <InlineAlert {...notice} /> : null}
        <Text style={styles.summary}>{describeInvitationSummary(response.summary)}</Text>
        <View style={styles.list}>
          {items.map((invitation) => (
            <InvitationCard
              busyAction={busy?.id === invitation.id ? busy.action : null}
              disabled={Boolean(busy) && busy.id !== invitation.id}
              invitation={invitation}
              key={invitation.id}
              onCancel={setToCancel}
              onResend={handleResend}
            />
          ))}
        </View>
        {response.pagination.totalPages > 1 ? (
          <Pagination {...response.pagination} itemLabel="convites" onPageChange={setPage} />
        ) : null}
        {inviteButton}
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: Math.max(24, insets.bottom + 24) }]}
        showsVerticalScrollIndicator={false}
      >
        <BackButton accessibilityLabel="Voltar para usuários" onPress={leave} />
        <ScreenHeader
          subtitle="Acompanhe os convites enviados e reenvie ou cancele quando precisar."
          title="Convites pendentes"
        />
        {renderBody()}
      </ScrollView>

      <AppModal
        description={
          toCancel
            ? `O convite para ${toCancel.email} deixará de valer e a senha temporária enviada não poderá mais ser usada.`
            : ""
        }
        iconName="alert"
        onRequestClose={() => setToCancel(null)}
        primaryAction={{
          buttonStyle: BUTTON_STYLES.DANGER,
          closeOnPress: false,
          label: "Cancelar convite",
          onPress: () => {
            confirmCancel();
          },
        }}
        secondaryAction={{ label: "Manter convite" }}
        title="Cancelar este convite?"
        visible={Boolean(toCancel)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: colors.background.default },
  content: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    paddingHorizontal: 16,
    paddingTop: 24,
    gap: 16,
  },
  summary: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  list: { gap: 12 },
  inviteButton: { borderRadius: 12 },
});
