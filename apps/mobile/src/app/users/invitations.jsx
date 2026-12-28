import { router } from "expo-router";
import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import Pagination from "@/components/ui/Pagination";
import SkeletonList from "@/components/ui/SkeletonList";
import InvitationCard from "@/features/users/components/InvitationCard";
import { LoadErrorState, NoAccessState } from "@/features/users/components/LoadStates";
import UsersScreenFrame from "@/features/users/components/UsersScreenFrame";
import { describeInvitationSummary } from "@/features/users/user-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import useBackTo from "@/hooks/useBackTo";
import useServiceLoad from "@/hooks/useServiceLoad";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import {
  USER_STATUS,
  cancelInvitation,
  listInvitations,
  resendInvitation,
} from "@/services/users/users-service";
import { colors, fontVariants, typography } from "@/theme";

const INVALID_STATE_MESSAGE = "Esta ação não está disponível para a situação atual do usuário.";

/**
 * Contagem do resumo. Cada situação sai do `totalItems` do seu filtro, para não
 * depender só da página aberta. É buscada à parte da página, só ao abrir a tela
 * e depois de reenviar ou cancelar, que são o que muda as contagens.
 *
 * PENDENTE no contrato: o resumo vir na própria resposta de `listInvitations`,
 * o que dispensaria estas duas chamadas.
 */
async function loadInvitationSummary(context) {
  const [invited, expired] = await Promise.all([
    listInvitations({ pageSize: 1, status: USER_STATUS.INVITED }, context),
    listInvitations({ pageSize: 1, status: USER_STATUS.INVITATION_EXPIRED }, context),
  ]);

  return {
    total: invited.pagination.totalItems + expired.pagination.totalItems,
    invited: invited.pagination.totalItems,
    expired: expired.pagination.totalItems,
  };
}

const FORBIDDEN_MESSAGE = "Sem permissão para esta ação";

// Textos de cada ação: o aviso de sucesso, com o tom dele, e o de falha. O
// convite cancelado é informativo, não de sucesso (USR 08, TASK-USER-025).
const ACTIONS = Object.freeze({
  resend: {
    call: resendInvitation,
    successTone: ALERT_TONES.SUCCESS,
    success: (invitation) => ({
      title: "Convite reenviado",
      description: `Enviamos um novo e-mail para ${invitation.email}. O prazo foi renovado por 24 horas.`,
    }),
    failure: {
      title: "Não foi possível reenviar o convite",
      description: "Verifique sua conexão e tente novamente.",
    },
  },
  cancel: {
    call: cancelInvitation,
    successTone: ALERT_TONES.INFO,
    success: (invitation) => ({
      title: "Convite cancelado",
      description: `O convite para ${invitation.email} foi cancelado e a senha temporária deixou de valer.`,
    }),
    failure: {
      title: "Não foi possível cancelar o convite",
      description: "O convite continua pendente. Tente novamente em instantes.",
    },
  },
});

export default function InvitationsScreen() {
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInvite = permissions.includes(PERMISSIONS.USERS_INVITATIONS_CREATE);
  const [page, setPage] = useState(1);
  const {
    data: response,
    error,
    isLoading,
    reload,
  } = useServiceLoad(
    useCallback(() => listInvitations({ page }, context), [context, page]),
    { enabled: canInvite, onFocus: true },
  );
  const { data: summary, reload: reloadSummary } = useServiceLoad(
    useCallback(() => loadInvitationSummary(context), [context]),
    { enabled: canInvite, onFocus: true },
  );
  // Aviso no topo depois de uma ação: `{ tone, title, description }`.
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(null);
  const [toCancel, setToCancel] = useState(null);

  const leave = useBackTo("/users");

  // Página além da última, como depois de cancelar o único convite dela: abre a
  // anterior, para a lista não aparecer vazia com convites nas outras páginas.
  if (response && !isLoading && response.items.length === 0 && page > 1) {
    setPage(page - 1);
  }

  // A situação pode ter mudado (de expirado para convidado, ou o convite saiu
  // da lista): a página e o resumo são recarregados.
  function refreshAfterAction() {
    reload();
    reloadSummary();
  }

  // Só informa sucesso depois da resposta.
  async function runAction(action, invitation) {
    const { call, success, successTone, failure } = ACTIONS[action];
    setBusy({ id: invitation.id, action });
    setNotice(null);

    try {
      await call(invitation.id, context);
      setNotice({ tone: successTone, ...success(invitation) });
      refreshAfterAction();
    } catch (actionError) {
      if (actionError?.code === "USER_INVALID_STATE") {
        setNotice({ tone: ALERT_TONES.DANGER, title: INVALID_STATE_MESSAGE });
        refreshAfterAction();
      } else if (actionError?.code === "FORBIDDEN") {
        // Permissão retirada ou convite fora do alcance: o servidor decide
        // (SPEC-020, US3 cenário 4; pesquisa D8).
        setNotice({ tone: ALERT_TONES.DANGER, title: FORBIDDEN_MESSAGE });
        refreshAfterAction();
      } else {
        setNotice({ tone: ALERT_TONES.DANGER, ...failure });
      }
    } finally {
      setBusy(null);
    }
  }

  function confirmCancel() {
    const invitation = toCancel;
    setToCancel(null);
    runAction("cancel", invitation);
  }

  // Barra fixa do USR 08: aparece com a lista e, desabilitada, enquanto ela
  // carrega. O estado vazio tem o próprio botão; erro e sem permissão, nenhum.
  const items = response?.items ?? [];
  const showsInviteBar =
    !isLoadingPermissions &&
    canInvite &&
    error?.code !== "FORBIDDEN" &&
    (isLoading ? !response || items.length > 0 : !error && items.length > 0);
  const inviteBar = showsInviteBar ? (
    <Button
      disabled={isLoading}
      iconLeft="user-plus"
      label="Convidar colaborador"
      onPress={() => router.push("/users/invite")}
      size={BUTTON_SIZES.LARGE}
      style={styles.inviteButton}
    />
  ) : null;

  function renderBody() {
    if (isLoadingPermissions) return <SkeletonList count={3} label="Carregando convites…" />;

    if (!canInvite || error?.code === "FORBIDDEN") {
      return (
        <NoAccessState
          description="Fale com um administrador para liberar a consulta de convites pendentes."
          title="Você não tem acesso aos convites"
        />
      );
    }

    if (isLoading && !response) {
      return <SkeletonList count={3} label="Carregando convites…" />;
    }

    if (error && !isLoading) {
      return <LoadErrorState onRetry={reload} title="Não foi possível carregar os convites" />;
    }

    const alert = notice ? <InlineAlert {...notice} /> : null;

    if (items.length === 0) {
      return (
        <>
          {alert}
          <EmptyState
            action={{ label: "Convidar colaborador", onPress: () => router.push("/users/invite") }}
            description="Os convites enviados aparecem aqui até serem aceitos ou expirarem."
            iconName="clock"
            title="Nenhum convite pendente"
          />
        </>
      );
    }

    return (
      <>
        {alert}
        {summary ? <Text style={styles.summary}>{describeInvitationSummary(summary)}</Text> : null}
        <View style={styles.list}>
          {items.map((invitation) => (
            <InvitationCard
              busyAction={busy?.id === invitation.id ? busy.action : null}
              disabled={Boolean(busy) && busy.id !== invitation.id}
              invitation={invitation}
              key={invitation.id}
              onCancel={setToCancel}
              onResend={(item) => runAction("resend", item)}
            />
          ))}
        </View>
        {response.pagination.totalPages > 1 ? (
          <Pagination {...response.pagination} itemLabel="convites" onPageChange={setPage} />
        ) : null}
      </>
    );
  }

  return (
    <UsersScreenFrame
      backLabel="Voltar para usuários"
      footer={inviteBar}
      onBack={leave}
      overlays={
        <AppModal
          description={
            toCancel
              ? `O convite para ${toCancel.email} deixará de valer e a senha temporária enviada não poderá mais ser usada.`
              : ""
          }
          iconName="alert-triangle"
          onRequestClose={() => setToCancel(null)}
          primaryAction={{
            buttonStyle: BUTTON_STYLES.DANGER,
            closeOnPress: false,
            label: "Cancelar convite",
            onPress: confirmCancel,
          }}
          secondaryAction={{ label: "Manter convite" }}
          title="Cancelar este convite?"
          visible={Boolean(toCancel)}
        />
      }
      subtitle="Acompanhe os convites enviados e reenvie ou cancele quando precisar."
      title="Convites pendentes"
    >
      {renderBody()}
    </UsersScreenFrame>
  );
}

const styles = StyleSheet.create({
  summary: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.muted,
  },
  list: { gap: 12 },
  inviteButton: { borderRadius: 12 },
});
