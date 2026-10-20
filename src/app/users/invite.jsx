import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import ScreenHeader from "@/components/ui/ScreenHeader";
import SkeletonList from "@/components/ui/SkeletonList";
import InvitationForm from "@/features/users/components/InvitationForm";
import InvitationSent from "@/features/users/components/InvitationSent";
import {
  EMPTY_INVITATION_VALUES,
  INVITATION_FEEDBACK,
  applyInvitationScope,
  changeInvitationField,
  getInvitationErrorFeedback,
  isInvitationDirty,
  normalizeEmail,
  requiresAdmissionYearConfirmation,
  toInvitationInput,
  validateInvitationForm,
} from "@/features/users/invitation-form-model";
import useServiceContext from "@/features/users/useServiceContext";
import useHardwareBack from "@/hooks/useHardwareBack";
import { getInvitationOptions, inviteUser } from "@/services/users/users-service";
import { colors } from "@/theme";

const DIALOG = Object.freeze({
  CONFIRM_YEAR: "confirm-year",
  DISCARD: "discard",
  FORBIDDEN: "forbidden",
});

const OPTIONS_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  FORBIDDEN: "forbidden",
});

/** Erros de validação local no formato que o formulário consome. */
function toFieldErrors(messages) {
  return Object.fromEntries(
    Object.entries(messages).map(([field, message]) => [field, { message, tone: "error" }]),
  );
}

export default function InviteUserScreen() {
  const insets = useSafeAreaInsets();
  const context = useServiceContext();
  const [options, setOptions] = useState(null);
  const [optionsState, setOptionsState] = useState(OPTIONS_STATE.LOADING);
  const [reloadKey, setReloadKey] = useState(0);
  const [initialValues, setInitialValues] = useState(EMPTY_INVITATION_VALUES);
  const [values, setValues] = useState(EMPTY_INVITATION_VALUES);
  const [errors, setErrors] = useState({});
  const [sendFailed, setSendFailed] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialog, setDialog] = useState(null);
  const [invitedUser, setInvitedUser] = useState(null);

  // O escopo vem junto com as opções: o que ele fixa nasce preenchido.
  useEffect(() => {
    let isMounted = true;

    getInvitationOptions(context)
      .then((nextOptions) => {
        if (!isMounted) return;
        const scoped = applyInvitationScope(EMPTY_INVITATION_VALUES, nextOptions.scope);

        setOptions(nextOptions);
        setInitialValues(scoped);
        setValues(scoped);
        setOptionsState(OPTIONS_STATE.READY);
      })
      .catch((error) => {
        if (!isMounted) return;
        setOptionsState(
          error?.code === "FORBIDDEN" ? OPTIONS_STATE.FORBIDDEN : OPTIONS_STATE.ERROR,
        );
      });

    return () => {
      isMounted = false;
    };
  }, [context, reloadKey]);

  const backToUsers = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace("/users");
  }, []);

  const handleCancel = useCallback(() => {
    if (isSubmitting) return;

    if (!invitedUser && isInvitationDirty(values, initialValues)) setDialog(DIALOG.DISCARD);
    else backToUsers();
  }, [backToUsers, initialValues, invitedUser, isSubmitting, values]);

  useHardwareBack(
    useCallback(() => {
      handleCancel();
      return true;
    }, [handleCancel]),
  );

  function handleChange(field, value) {
    setValues((current) => changeInvitationField(current, field, value, options?.scope));
    setErrors((current) => {
      if (!current[field]) return current;
      const { [field]: _removed, ...rest } = current;
      return rest;
    });
  }

  async function sendInvitation() {
    setDialog(null);
    setIsSubmitting(true);
    setSendFailed(false);

    try {
      const created = await inviteUser(toInvitationInput(values), context);
      setInvitedUser(created);
    } catch (error) {
      const feedback = getInvitationErrorFeedback(error);

      if (feedback.type === INVITATION_FEEDBACK.FIELD) {
        setErrors({ [feedback.field]: feedback });
      } else if (feedback.type === INVITATION_FEEDBACK.FORBIDDEN) {
        setDialog(DIALOG.FORBIDDEN);
      } else {
        // Os dados ficam no formulário, e o botão passa a "Tentar novamente".
        setSendFailed(true);
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleSubmit() {
    if (isSubmitting) return;

    const fieldErrors = validateInvitationForm(values);
    setErrors(toFieldErrors(fieldErrors));
    if (Object.keys(fieldErrors).length > 0) return;

    if (requiresAdmissionYearConfirmation(values.admissionDate)) {
      setDialog(DIALOG.CONFIRM_YEAR);
      return;
    }

    sendInvitation();
  }

  function handleInviteAnother() {
    setInvitedUser(null);
    setValues(initialValues);
    setErrors({});
    setSendFailed(false);
  }

  function renderBody() {
    if (optionsState === OPTIONS_STATE.LOADING) {
      return <SkeletonList count={1} label="Carregando formulário…" lines={5} />;
    }

    if (optionsState === OPTIONS_STATE.ERROR) {
      return (
        <EmptyState
          action={{
            buttonStyle: BUTTON_STYLES.OUTLINE,
            label: "Tentar novamente",
            onPress: () => {
              setOptionsState(OPTIONS_STATE.LOADING);
              setReloadKey((key) => key + 1);
            },
          }}
          alert
          description="Verifique sua conexão e tente novamente."
          iconName="offline"
          title="Não foi possível carregar o formulário"
        />
      );
    }

    if (optionsState === OPTIONS_STATE.FORBIDDEN) return null;

    if (invitedUser) {
      return (
        <InvitationSent
          invitedUser={invitedUser}
          onBackToUsers={backToUsers}
          onInviteAnother={handleInviteAnother}
        />
      );
    }

    return (
      <>
        {sendFailed ? (
          <InlineAlert
            description="Verifique sua conexão e tente novamente. Os dados foram mantidos."
            title="Não foi possível enviar o convite"
            tone={ALERT_TONES.DANGER}
          />
        ) : null}

        <InvitationForm
          disabled={isSubmitting}
          errors={errors}
          onChange={handleChange}
          onOpenPendingInvitations={() => router.push("/users/invitations")}
          options={options}
          values={values}
        />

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
            disabled={isSubmitting}
            label={
              isSubmitting ? "Enviando convite…" : sendFailed ? "Tentar novamente" : "Enviar convite"
            }
            onPress={handleSubmit}
            size={BUTTON_SIZES.LARGE}
            style={styles.actionButton}
          />
        </View>
      </>
    );
  }

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView
        contentContainerStyle={[styles.content, { paddingBottom: Math.max(24, insets.bottom + 24) }]}
        extraBottomInset={insets.bottom}
        showsVerticalScrollIndicator={false}
      >
        <BackButton onPress={handleCancel} />
        <ScreenHeader
          subtitle="Enviaremos um convite por e-mail para o colaborador criar o acesso."
          title="Convidar colaborador"
        />
        {renderBody()}
      </KeyboardAwareScrollView>

      <AppModal
        description={`O colaborador ${normalizeEmail(values.email)} será convidado com admissão em ${values.admissionDate}. Confira antes de enviar.`}
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{
          closeOnPress: false,
          label: "Confirmar e enviar",
          onPress: () => {
            sendInvitation();
          },
        }}
        secondaryAction={{ label: "Revisar data" }}
        title="Confirmar data de admissão"
        visible={dialog === DIALOG.CONFIRM_YEAR}
      />

      <AppModal
        description="Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas."
        iconName="alert"
        onRequestClose={() => setDialog(null)}
        primaryAction={{ label: "Descartar", onPress: backToUsers }}
        secondaryAction={{ label: "Continuar editando" }}
        title="Descartar alterações?"
        visible={dialog === DIALOG.DISCARD}
      />

      <AppModal
        description="Seu perfil não permite convidar colaboradores. Fale com o administrador do SURA."
        iconName="lock"
        onRequestClose={() => {
          setDialog(null);
          if (optionsState === OPTIONS_STATE.FORBIDDEN) backToUsers();
        }}
        primaryAction={{ label: "Entendi" }}
        title="Sem permissão para esta ação"
        visible={dialog === DIALOG.FORBIDDEN || optionsState === OPTIONS_STATE.FORBIDDEN}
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
  actions: { flexDirection: "row", gap: 12 },
  actionButton: { flex: 1, borderRadius: 8 },
});
