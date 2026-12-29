import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import KeyboardAwareScrollView from "@/components/layout/KeyboardAwareScrollView";
import AppModal from "@/components/ui/AppModal";
import BackButton from "@/components/ui/BackButton";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Button, { BUTTON_DISABLED_APPEARANCES, BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import SkeletonList from "@/components/ui/SkeletonList";
import StateCard, { STATE_CARD_TONES } from "@/components/ui/StateCard";
import FolderAccessList from "@/features/files/components/FolderAccessList";
import FolderToast, { TOAST_ABOVE_ACTION_BAR } from "@/features/files/components/FolderToast";
import GrantForm from "@/features/files/components/GrantForm";
import IndividualGrantForm from "@/features/files/components/IndividualGrantForm";
import {
  ACCESS_LOAD_STATES,
  EMPTY_ACCESS_DRAFT,
  addToDraft,
  applyAccessDraft,
  describeIndividualGranted,
  describeOwnerNotice,
  describeReadOnlyNotice,
  describeRevokeConfirmation,
  hasDraftChanges,
  ownerShortName,
  removeFromDraft,
  saveAccessDraft,
} from "@/features/files/folder-access-model";
import useHardwareBack from "@/hooks/useHardwareBack";
import { colors, fontVariants, shadows } from "@/theme";

/**
 * Tela "Quem pode acessar", comum à pasta (ARQ 02.17 a 02.26 e 02.29 a 02.34) e
 * ao arquivo com acesso próprio (ARQ 02.28). As mudanças de perfil e de unidade
 * ficam num rascunho até "Salvar acesso"; o acesso individual é salvo no próprio
 * formulário (ARQ 02.31 a 02.33). Quem gere o acesso é decidido pelo servidor
 * (`canManageAccess`); sem ele, a lista é só leitura (ARQ 02.21).
 *
 * @param {() => Promise<{ grants: object[], canManageAccess: boolean, ownerUnit?: object }>} loadAccess
 * @param {(access: object) => boolean} [isEditable] se a lista pode mudar nesta
 *   tela; o arquivo que segue a pasta mostra a da pasta, só leitura (ARQ 02.27).
 * @param {(access: object, reload: () => void) => React.ReactNode} [renderTop]
 * @param {boolean} [showOwnerNotice] quadro da unidade dona (ARQ 02.17); a tela do
 *   arquivo não o tem (ARQ 02.27 e 02.28).
 */
export default function AccessEditor({
  breadcrumb,
  targetName,
  ownerUnit: ownerUnitProp,
  context,
  loadAccess,
  loadOptions,
  createGrant,
  deleteGrant,
  isEditable = () => true,
  renderTop,
  showOwnerNotice = true,
  onBack,
  onSaved,
}) {
  const [state, setState] = useState(ACCESS_LOAD_STATES.LOADING);
  const [access, setAccess] = useState(null);
  const [draft, setDraft] = useState(EMPTY_ACCESS_DRAFT);
  const [saving, setSaving] = useState(false);
  const [saveFailed, setSaveFailed] = useState(false);
  const [sheetVisible, setSheetVisible] = useState(false);
  const [options, setOptions] = useState(null);
  const [optionsState, setOptionsState] = useState("loading");
  const [pendingRemoval, setPendingRemoval] = useState(null);
  const [individual, setIndividual] = useState(false);
  const [toast, setToast] = useState(null);

  const reload = useCallback(() => {
    let isCurrent = true;
    setState(ACCESS_LOAD_STATES.LOADING);
    loadAccess()
      .then((loaded) => {
        if (!isCurrent) return;
        setAccess(loaded);
        setState(ACCESS_LOAD_STATES.READY);
      })
      .catch((error) => {
        if (!isCurrent) return;
        setState(
          error?.code === "FOLDER_ACCESS_DENIED" || error?.code === "FORBIDDEN"
            ? ACCESS_LOAD_STATES.DENIED
            : ACCESS_LOAD_STATES.ERROR,
        );
      });
    return () => {
      isCurrent = false;
    };
  }, [loadAccess]);

  useFocusEffect(reload);

  const fetchOptions = useCallback(() => {
    setOptionsState("loading");
    loadOptions()
      .then((loaded) => {
        setOptions(loaded);
        setOptionsState("ready");
      })
      .catch(() => setOptionsState("error"));
  }, [loadOptions]);

  const leave = useCallback(() => {
    if (individual) {
      setIndividual(false);
      return true;
    }
    onBack();
    return true;
  }, [individual, onBack]);
  useHardwareBack(leave);

  const ownerUnit = access?.ownerUnit ?? ownerUnitProp;
  const canManage = Boolean(access?.canManageAccess);
  const editable = canManage && access ? isEditable(access) : false;
  const shown = applyAccessDraft(access?.grants ?? [], draft);
  const changed = hasDraftChanges(draft);

  function openSheet() {
    setSheetVisible(true);
    if (!options) fetchOptions();
  }

  async function save() {
    setSaving(true);
    setSaveFailed(false);
    const result = await saveAccessDraft(draft, { createGrant, deleteGrant });
    setSaving(false);
    if (result.error) {
      setDraft(result.remaining);
      setSaveFailed(true);
      // As mudanças que deram certo já estão no servidor: a lista é relida e o
      // rascunho fica só com o que falta.
      loadAccess()
        .then(setAccess)
        .catch(() => {});
      return;
    }
    setDraft(EMPTY_ACCESS_DRAFT);
    onSaved();
  }

  function confirmRemoval() {
    setDraft((current) => removeFromDraft(current, pendingRemoval));
    setPendingRemoval(null);
  }

  const notice = ownerUnit ? describeOwnerNotice(ownerUnit) : null;
  const revoke = pendingRemoval ? describeRevokeConfirmation(pendingRemoval, targetName) : null;

  if (individual) {
    return (
      <View style={styles.screen}>
        <IndividualGrantForm
          contentStyle={styles.content}
          context={context}
          footerStyle={styles.footer}
          header={
            <>
              <View style={styles.heading}>
                <BackButton onPress={() => setIndividual(false)} style={styles.back} variant="frame" />
                <Text accessibilityRole="header" style={styles.title}>
                  Acesso por pessoa
                </Text>
                <Text style={styles.lead}>Use só como exceção. O normal é dar acesso por perfil ou por unidade.</Text>
              </View>
              <Breadcrumb items={breadcrumb} />
            </>
          }
          onCancel={() => setIndividual(false)}
          onGranted={(grant, userName) => {
            setIndividual(false);
            setToast(describeIndividualGranted(grant, userName));
            loadAccess()
              .then(setAccess)
              .catch(() => {});
          }}
          onSubmit={createGrant}
        />
      </View>
    );
  }

  function renderBody() {
    if (state === ACCESS_LOAD_STATES.LOADING) return <SkeletonList label="Carregando o acesso…" />;
    if (state === ACCESS_LOAD_STATES.DENIED) {
      return (
        <StateCard
          action={{ label: "Voltar", onPress: onBack }}
          description="Quem libera o acesso são os responsáveis pela pasta."
          icon="lock"
          title="Você não tem acesso a esta pasta"
          tone={STATE_CARD_TONES.NEUTRAL}
        />
      );
    }
    if (state === ACCESS_LOAD_STATES.ERROR) {
      return (
        <StateCard
          action={{ label: "Tentar novamente", onPress: reload }}
          description="Confira sua internet e tente novamente."
          icon="alert-triangle"
          title="Não foi possível carregar o acesso"
          tone={STATE_CARD_TONES.WARNING}
        />
      );
    }
    return (
      <>
        {renderTop ? renderTop(access, reload) : null}
        {shown.length ? (
          <FolderAccessList
            grants={shown}
            onRemove={editable ? setPendingRemoval : undefined}
            properties={options?.properties}
            showEmptyUnits={editable}
          />
        ) : (
          <StateCard
            action={editable ? { label: "Dar acesso", onPress: openSheet } : undefined}
            description={
              editable
                ? "Para compartilhar, dê acesso a um perfil ou a uma unidade. Acesso por pessoa é só para exceções."
                : undefined
            }
            icon="users"
            title={`Só o ${ownerShortName(ownerUnit)} acessa ${access?.fileId ? "este arquivo" : "esta pasta"}`}
            tone={STATE_CARD_TONES.NEUTRAL}
          />
        )}
        {editable && shown.length ? (
          <Button
            buttonStyle={BUTTON_STYLES.OUTLINE}
            label="Dar acesso"
            onPress={openSheet}
            size={BUTTON_SIZES.LARGE}
            style={styles.grantButton}
          />
        ) : null}
        {shown.some((grant) => grant.type === "user" && grant.expired) ? (
          <Text style={styles.footnote}>Quando o acesso vence, a pasta some para a pessoa automaticamente.</Text>
        ) : null}
      </>
    );
  }

  const showsFooter = state !== ACCESS_LOAD_STATES.DENIED && (canManage || state !== ACCESS_LOAD_STATES.READY);

  return (
    <View style={styles.screen}>
      <KeyboardAwareScrollView contentContainerStyle={styles.content} extraBottomInset={24}>
        <View style={styles.heading}>
          <BackButton onPress={leave} style={styles.back} variant="frame" />
          <Text accessibilityRole="header" style={styles.title}>
            Quem pode acessar
          </Text>
        </View>
        <Breadcrumb items={breadcrumb} />
        {saveFailed ? (
          <InlineAlert
            description="Não foi possível salvar o acesso. Suas escolhas continuam marcadas."
            tone={ALERT_TONES.DANGER}
          />
        ) : null}
        {state === ACCESS_LOAD_STATES.READY && !canManage ? (
          <View style={styles.notice}>
            <Icon color={colors.brand.primary} name="eye" size={18} />
            <Text style={styles.noticeText}>{describeReadOnlyNotice(ownerUnit)}</Text>
          </View>
        ) : null}
        {showOwnerNotice && notice && state !== ACCESS_LOAD_STATES.DENIED ? (
          <View style={styles.notice}>
            <Icon color={colors.brand.deep} name="building" size={20} />
            <View style={styles.ownerTexts}>
              <Text style={styles.ownerTitle}>{notice.title}</Text>
              <Text style={styles.ownerText}>{notice.description}</Text>
            </View>
          </View>
        ) : null}
        {renderBody()}
      </KeyboardAwareScrollView>

      {showsFooter ? (
        <View style={styles.footer}>
          {editable || state !== ACCESS_LOAD_STATES.READY ? (
            <>
              <Pressable accessibilityRole="button" disabled={saving} onPress={onBack} style={styles.cancel}>
                <Text style={[styles.cancelText, saving && styles.disabledText]}>Cancelar</Text>
              </Pressable>
              <Button
                disabled={!changed || state !== ACCESS_LOAD_STATES.READY}
                disabledAppearance={BUTTON_DISABLED_APPEARANCES.NEUTRAL}
                label={saveFailed ? "Tentar novamente" : "Salvar acesso"}
                loading={saving}
                loadingLabel="Salvando…"
                onPress={save}
                size={BUTTON_SIZES.LARGE}
                style={styles.save}
              />
            </>
          ) : (
            <Button label="Concluir" onPress={onBack} size={BUTTON_SIZES.LARGE} style={styles.save} />
          )}
        </View>
      ) : null}

      <GrantForm
        current={shown}
        onClose={() => setSheetVisible(false)}
        onConfirm={(grants) => {
          setDraft((current) => addToDraft(current, grants, access?.grants ?? []));
          setSheetVisible(false);
        }}
        onPerson={() => {
          setSheetVisible(false);
          setIndividual(true);
        }}
        onRetryOptions={fetchOptions}
        options={options}
        optionsState={optionsState}
        targetName={targetName}
        visible={sheetVisible}
      />

      <AppModal
        description={revoke?.description}
        iconBackground={colors.wireframe.stateWarningSurface}
        iconColor={colors.wireframe.stateWarningIcon}
        iconName="alert-triangle"
        iconSize={32}
        onRequestClose={() => setPendingRemoval(null)}
        primaryAction={{
          label: "Sim, retirar acesso",
          buttonStyle: BUTTON_STYLES.DANGER,
          onPress: confirmRemoval,
        }}
        secondaryAction={{ label: "Manter acesso", onPress: () => setPendingRemoval(null) }}
        title={revoke?.title ?? ""}
        variant="frame"
        visible={Boolean(pendingRemoval)}
      />

      <FolderToast
        bottomOffset={showsFooter ? TOAST_ABOVE_ACTION_BAR : undefined}
        message={toast}
        onHide={() => setToast(null)}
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
    paddingTop: 11,
    gap: 16,
  },
  heading: { gap: 4 },
  // "Voltar" do ARQ 02.17: linha de 44, com 13 acima e 8 abaixo do texto.
  back: { minHeight: 44, paddingTop: 13, paddingBottom: 8, gap: 6 },
  title: {
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  },
  lead: {
    ...fontVariants.inter.regular,
    fontSize: 14,
    lineHeight: 20,
    color: colors.palette.grey[500],
  },
  notice: {
    flexDirection: "row",
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  ownerTexts: { flex: 1, gap: 2 },
  ownerTitle: {
    ...fontVariants.inter.semiBold,
    fontSize: 14,
    lineHeight: 20,
    color: colors.brand.deep,
  },
  ownerText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: colors.palette.grey[600],
  },
  noticeText: { ...fontVariants.inter.regular, flex: 1, fontSize: 13, color: colors.palette.primary[900] },
  grantButton: { borderRadius: 12 },
  footnote: { ...fontVariants.inter.regular, fontSize: 13, color: colors.text.subtle },
  footer: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    ...shadows.actionBar,
  },
  cancel: { paddingHorizontal: 12, paddingVertical: 12 },
  cancelText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
  disabledText: { opacity: 0.5 },
  save: { flex: 1, borderRadius: 12 },
});
