import { router, useLocalSearchParams } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import FormSection from "@/components/ui/FormSection";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import TextField from "@/components/ui/TextField";
import {
  INACTIVATION_OUTCOME,
  getInactivationOutcome,
  validateInactivationReason,
} from "@/features/users/user-inactivation";
import {
  describeJobAndSector,
  getDisplayName,
  getUserStatusPresentation,
} from "@/features/users/user-presentation";
import useServiceContext from "@/features/users/useServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { usePermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getUserFilterOptions, getUser, inactivateUser } from "@/services/users/users-service";
import { colors, fontVariants, shadows, typography } from "@/theme";

// Pop-ups do fluxo. Só um fica aberto por vez.
const DIALOG = Object.freeze({
  CONFIRM: "confirm",
  DISCARD: "discard",
  DONE: "done",
  OUTCOME: "outcome",
  FORBIDDEN: "forbidden",
});

const FORBIDDEN_DIALOG = Object.freeze({
  iconName: "lock",
  title: "Sem permissão para esta ação",
  description: "Seu perfil não permite inativar usuários. Fale com o administrador do SURA.",
  actionLabel: "Entendi",
  action: "details",
});

/** Nomes das propriedades recusadas, para o texto do último responsável. */
async function resolvePropertyNames(propertyIds = []) {
  if (!propertyIds.length) return [];

  try {
    const { properties } = await getUserFilterOptions();

    return propertyIds
      .map((id) => properties.find((property) => property.id === id)?.name)
      .filter(Boolean);
  } catch {
    return [];
  }
}

export default function InactivateUserScreen() {
  const { id } = useLocalSearchParams();
  const userId = Array.isArray(id) ? id[0] : id;
  const insets = useSafeAreaInsets();
  const context = useServiceContext();
  const { permissions, isLoading: isLoadingPermissions } = usePermissionsState();
  const canInactivate = permissions.includes(PERMISSIONS.USERS_INACTIVATE);
  const [user, setUser] = useState(null);
  const [loadError, setLoadError] = useState(false);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [outcomeDialog, setOutcomeDialog] = useState(null);

  useEffect(() => {
    let isMounted = true;

    getUser(userId, context)
      .then((nextUser) => {
        if (isMounted) setUser(nextUser);
      })
      .catch(() => {
        if (isMounted) setLoadError(true);
      });

    return () => {
      isMounted = false;
    };
  }, [context, userId]);

  const backToDetails = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/users/${userId}`);
  }, [userId]);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (reason.trim()) setDialog(DIALOG.DISCARD);
    else backToDetails();
  }, [backToDetails, isSubmitting, reason]);

  useHardwareBack(
    useCallback(() => {
      handleCancel();
      return true;
    }, [handleCancel]),
  );

  function handleInactivatePress() {
    const error = validateInactivationReason(reason);

    setReasonError(error);
    if (!error) setDialog(DIALOG.CONFIRM);
  }

  // A inativação só é enviada depois da confirmação, e só aparece como
  // concluída depois da resposta de sucesso.
  async function submitInactivation() {
    setDialog(null);
    setIsSubmitting(true);

    try {
      const updated = await inactivateUser(userId, { reason }, context);
      setUser(updated);
      setDialog(DIALOG.DONE);
    } catch (error) {
      const propertyNames = await resolvePropertyNames(error?.details?.propertyIds);
      const outcome = getInactivationOutcome(error, user, propertyNames);

      if (outcome.type === INACTIVATION_OUTCOME.FIELD) {
        setReasonError(outcome.message);
      } else {
        setOutcomeDialog(outcome.dialog);
        setDialog(DIALOG.OUTCOME);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  function closeOutcome(dialogToClose) {
    setDialog(null);
    if (dialogToClose?.action === "details") backToDetails();
  }

  const status = user ? getUserStatusPresentation(user.status) : null;
  const summaryLine = user
    ? [describeJobAndSector(user, " • "), status.label].filter(Boolean).join(" • ")
    : "";

  function renderBody() {
    if (loadError) {
      return (
        <EmptyState
          action={{
            buttonStyle: BUTTON_STYLES.OUTLINE,
            label: "Voltar para usuários",
            onPress: () => router.replace("/users"),
          }}
          alert
          description="Ele pode ter sido removido ou estar fora do seu escopo de acesso."
          iconName="search"
          title="Usuário não encontrado ou sem acesso"
        />
      );
    }

    if (!user) return <SkeletonList count={2} label="Carregando usuário…" />;

    return (
      <>
        <View style={styles.summaryCard}>
          <Text style={styles.summaryName}>{getDisplayName(user)}</Text>
          <Text style={styles.summaryMeta}>{summaryLine}</Text>
        </View>

        <FormSection
          description="Informe por que o acesso está sendo encerrado."
          title="Motivo da inativação"
        >
          <View style={isSubmitting && styles.dimmed}>
            <TextField
              editable={!isSubmitting}
              error={reasonError}
              label="Motivo"
              multiline
              onChangeText={(text) => {
                setReason(text);
                if (reasonError) setReasonError("");
              }}
              placeholder="Descreva o motivo para o registro interno."
              value={reason}
            />
          </View>
        </FormSection>

        <View style={styles.actions}>
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            disabled={isSubmitting}
            label="Cancelar"
            onPress={handleCancel}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
          <Button
            accessibilityState={{ busy: isSubmitting, disabled: isSubmitting }}
            buttonStyle={BUTTON_STYLES.DANGER}
            disabled={isSubmitting || !canInactivate}
            label={isSubmitting ? "Inativando…" : "Inativar usuário"}
            onPress={handleInactivatePress}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
        <Text style={styles.footnote}>A inativação será registrada no histórico do usuário.</Text>
      </>
    );
  }

  // Sem a permissão, a ação nem é oferecida no detalhe; quem chega aqui por
  // outro caminho vê o pop-up do USR 07.
  const isForbidden = dialog === DIALOG.FORBIDDEN || (!isLoadingPermissions && !canInactivate);
  const activeOutcome = isForbidden ? FORBIDDEN_DIALOG : outcomeDialog;

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={[styles.content, { paddingBottom: Math.max(24, insets.bottom + 24) }]}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        <BackButton onPress={handleCancel} />
        <ScreenHeader
          subtitle="O acesso será bloqueado, mas o histórico é mantido."
          title="Inativar usuário"
        />
        {renderBody()}
      </KeyboardAwareScrollView>

      <AppModal
        description="A ação será registrada no histórico e pode alterar fluxos em andamento."
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          buttonStyle: BUTTON_STYLES.DANGER,
          closeOnPress: false,
          label: "Confirmar",
          // Sem devolver a promessa: o andamento aparece no botão da tela
          // ("Inativando…"), e não no pop-up, que fecha na hora.
          onPress: () => {
            submitInactivation();
          },
        }}
        secondaryAction={{ label: "Cancelar" }}
        title="Antes de confirmar"
        visible={dialog === DIALOG.CONFIRM}
      />

      <AppModal
        description="Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas."
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{ label: "Descartar", onPress: backToDetails }}
        secondaryAction={{ label: "Continuar editando" }}
        title="Descartar alterações?"
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description="O colaborador foi inativado e não terá mais acesso ao sistema."
        iconName="confirmed"
        onRequestClose={() => {
          setDialog(null);
          backToDetails();
        }}
        primaryAction={{ label: "Fechar" }}
        title="Inativado com sucesso"
        visible={dialog === DIALOG.DONE}
      />

      <AppModal
        description={activeOutcome?.description}
        iconName={activeOutcome?.iconName}
        onRequestClose={() => closeOutcome(activeOutcome)}
        primaryAction={{ label: activeOutcome?.actionLabel ?? "Entendi" }}
        title={activeOutcome?.title}
        visible={dialog === DIALOG.OUTCOME || isForbidden}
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
  summaryCard: {
    padding: 16,
    gap: 6,
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 12,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  summaryName: {
    ...typography.h5,
    ...fontVariants.montserrat.bold,
    color: colors.text.input,
  },
  summaryMeta: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  dimmed: { opacity: 0.55 },
  actions: { gap: 12 },
  actionButton: { borderRadius: 8 },
  footnote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
});
