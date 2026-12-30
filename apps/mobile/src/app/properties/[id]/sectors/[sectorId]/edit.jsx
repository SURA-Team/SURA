import { router } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import FieldError from "@/components/ui/FieldError";
import Icon from "@/components/ui/Icon";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import { OfflineBanner } from "@/features/chat/components/ChatParts";
import useLeaveGuard from "@/features/links/use-leave-guard";
import PropertyManagersList from "@/features/properties/components/PropertyManagersList";
import PropertyManagersSheet from "@/features/properties/components/PropertyManagersSheet";
import { SectorInfoNote } from "@/features/properties/components/PropertySectorParts";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import {
  PROPERTY_SECTOR_MANAGERS_LIMIT,
  SECTOR_MANAGERS_PROBLEMS,
  addSectorManager,
  canAddSectorManager,
  findSectorManagersProblem,
  hasSectorManagersChanges,
  removeSectorManager,
  setPrimarySectorManager,
  toSectorManagersDraft,
  toSectorManagersInput,
} from "@/features/properties/property-sector-managers-model";
import usePropertySector, {
  propertySectorRoute,
  setPropertySectorNotice,
} from "@/features/properties/use-property-sector";
import useAuth from "@/hooks/useAuth";
import {
  getPropertySectorManagers,
  listPropertySectorCollaborators,
  replacePropertySectorManagers,
} from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// A busca traz 10 colaboradores por vez, como as outras listas (FR-012).
const SEARCH_PAGE_SIZE = 10;
// Página única, no máximo do contrato, de onde sai o cargo de quem já é
// responsável (PROP 09.14 mostra "cargo · propriedade" em todas as pessoas).
const JOB_TITLES_PAGE_SIZE = 100;

// Textos dos frames PROP 09.14 a 09.29 e 09.48 (página SPEC 009 do Figma). O
// nome do setor e o da propriedade vêm depois de "setor" e de "propriedade",
// porque o artigo dos frames muda com o nome ("da Recepção no Hotel Batel").
const MESSAGES = Object.freeze({
  primaryRequired: "Escolha quem será o principal antes de salvar.",
  listInvalid: `Escolha até ${PROPERTY_SECTOR_MANAGERS_LIMIT} responsáveis e marque o principal.`,
  saveFailed: "Não foi possível salvar. Tente novamente.",
  reloadFailed: "Não foi possível atualizar a lista. Tente novamente em instantes.",
  offline: "Sem internet. Suas mudanças continuam aqui e podem ser salvas quando a internet voltar.",
  limit: `Já são ${PROPERTY_SECTOR_MANAGERS_LIMIT} responsáveis, o máximo. Retire alguém para adicionar outra pessoa.`,
  saved: "Responsáveis atualizados.",
});

/** PROP 09.21: sair com alterações não salvas. */
function discardDialog(onDiscard) {
  return {
    iconName: "alert-triangle",
    title: "Descartar alterações?",
    description: "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    primaryAction: { label: "Sim, descartar", buttonStyle: BUTTON_STYLES.DANGER, onPress: onDiscard },
    secondaryAction: { label: "Continuar editando" },
  };
}

/** PROP 09.24: HTTP 412 ou 428. Nada foi salvo. */
function conflictDialog(onRefresh) {
  return {
    iconName: "alert-triangle",
    title: "Esta lista foi alterada",
    description:
      "Outra pessoa mudou os responsáveis enquanto você editava. Nada foi salvo. Atualize a tela para ver como está agora.",
    primaryAction: { label: "Atualizar a tela", onPress: onRefresh },
    secondaryAction: { label: "Cancelar" },
  };
}

/** PROP 09.25: `PROPERTY_ALREADY_INACTIVE`. */
function inactivePropertyDialog(propertyName) {
  return {
    iconName: "alert-triangle",
    title: "Propriedade inativa",
    description: `A propriedade${propertyName ? ` ${propertyName}` : ""} está inativa, por isso não pode ter responsáveis. Nada foi alterado.`,
    primaryAction: { label: "Entendi" },
  };
}

/** PROP 09.26: `FORBIDDEN`. */
const FORBIDDEN_DIALOG = Object.freeze({
  iconName: "alert-triangle",
  title: "Sem permissão para esta ação",
  description:
    "Você não tem permissão para trocar os responsáveis do setor. Fale com o administrador do SURA.",
  primaryAction: { label: "Entendi" },
});

/**
 * Item da lista de responsáveis (`PropertyManagersList`) a partir do rascunho.
 * Quem já era responsável vem do contrato sem o cargo (`PropertySectorManager`):
 * o cargo sai da lista de colaboradores do setor, quando ela carregou.
 */
function toListItem(manager, propertyName, jobTitles) {
  const jobTitleName = manager.jobTitleName ?? jobTitles[manager.userId];

  return {
    id: manager.userId,
    name: manager.name ?? undefined,
    primary: manager.primary,
    jobTitleName: jobTitleName ?? undefined,
    linkPropertyName: jobTitleName ? propertyName ?? undefined : undefined,
  };
}

/**
 * Cargo de cada colaborador do setor na propriedade, por id, numa página única
 * de `listPropertyLinkedUsers` com `sectorId`. Sem a lista (falha ou sem
 * `users.links.read`), as pessoas aparecem só com o nome.
 */
function useSectorJobTitles(propertyId, sectorId, enabled) {
  const [jobTitles, setJobTitles] = useState({});

  useEffect(() => {
    if (!enabled) return undefined;

    let isMounted = true;
    listPropertySectorCollaborators(propertyId, sectorId, { page: 1, pageSize: JOB_TITLES_PAGE_SIZE })
      .then((result) => {
        if (!isMounted) return;
        const byId = {};
        for (const person of result.items) {
          if (person.jobTitle?.name) byId[person.id] = person.jobTitle.name;
        }
        setJobTitles(byId);
      })
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, [enabled, propertyId, sectorId]);

  return jobTitles;
}

/**
 * "Editar responsáveis" do setor na propriedade (PROP 09.14 a 09.29 e 09.48;
 * SPEC-009, história 2), por `replacePropertySectorManagers`: a lista completa,
 * de 0 a 5, com o principal e "Tornar principal" (FR-012), e o `ETag` lido em
 * `If-Match` (ADR-017). A pessoa é escolhida na folha de busca, entre os
 * colaboradores do setor naquela propriedade (`listPropertyLinkedUsers` com
 * `sectorId`); quem já é responsável aparece como "Já é responsável".
 *
 * O aplicativo só avisa antes de salvar (limite de 5 e principal obrigatório);
 * o servidor confere tudo (constituição, princípio VIII). Salva, a tela volta ao
 * detalhe com o aviso do PROP 09.23. A edição não fala em histórico, como os
 * frames PROP 09.14 a 09.23: o histórico é da SPEC-012 (DEC-020).
 */
export default function EditPropertySectorScreen() {
  const { user } = useAuth();
  const { propertyId, sectorId, propertyName, propertyCity, data, setData, loadState, reload } =
    usePropertySector();
  const propertyLabel = [propertyName, propertyCity].filter(Boolean).join(" — ");
  // Rascunho da edição, preso ao `ETag` em que começou: quando a lista salva
  // muda (atualizar depois do 412), a edição recomeça sobre ela.
  const [draftState, setDraftState] = useState(null);
  const [isSheetOpen, setIsSheetOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [fieldError, setFieldError] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [personError, setPersonError] = useState(null);
  const [isUnavailable, setIsUnavailable] = useState(false);
  const [isOffline, setIsOffline] = useState(false);
  const [dialog, setDialog] = useState(null);
  // O setor saiu do tipo da propriedade, ou foi inativado, durante a edição.
  const [isRemoved, setIsRemoved] = useState(false);

  const savedDraft = useMemo(() => toSectorManagersDraft(data?.managers), [data]);
  const draft = draftState && draftState.etag === data?.etag ? draftState.list : null;
  const current = draft ?? savedDraft;
  const isDirty = draft !== null && hasSectorManagersChanges(draft, savedDraft);
  const problem = findSectorManagersProblem(current);
  const sectorName = data?.sector.name;
  const referenceName = data?.reference?.manager?.name;
  const jobTitles = useSectorJobTitles(propertyId, sectorId, loadState === "ready");

  const detailRoute = propertySectorRoute(propertyId, sectorId, propertyName);
  const { leave, requestLeave } = useLeaveGuard({
    isDirty,
    fallback: detailRoute,
    setDialog,
    discardDialog,
  });

  const searchCollaborators = useCallback(
    (text) =>
      listPropertySectorCollaborators(propertyId, sectorId, {
        page: 1,
        pageSize: SEARCH_PAGE_SIZE,
        search: text,
      }).then((result) =>
        result.items.map((person) => ({
          ...person,
          jobTitleName: person.jobTitle?.name,
          linkPropertyName: propertyName ?? undefined,
        })),
      ),
    [propertyId, propertyName, sectorId],
  );

  function clearMessages() {
    setFieldError(null);
    setSaveError(null);
    setPersonError(null);
    setIsUnavailable(false);
    setIsOffline(false);
  }

  function change(nextDraft) {
    clearMessages();
    setDraftState({ etag: data?.etag, list: nextDraft });
  }

  function addPeople(people) {
    setIsSheetOpen(false);
    change(people.reduce((list, person) => addSectorManager(list, person), current));
  }

  /** "Atualizar a tela" depois do 412: a lista atual e o novo `ETag`. */
  async function refreshAfterConflict() {
    try {
      const latest = await getPropertySectorManagers(propertyId, sectorId);
      setData((previous) => ({
        ...previous,
        managers: latest.managers,
        reference: latest.reference,
        etag: latest.etag,
      }));
      setDraftState(null);
      clearMessages();
    } catch {
      setSaveError(MESSAGES.reloadFailed);
    }
  }

  async function handleSave() {
    // PROP 09.18: sem o principal, "Salvar alterações" continua habilitado, e o
    // erro já está à vista; nada é enviado.
    if (problem) return;
    setIsSaving(true);
    clearMessages();

    try {
      await replacePropertySectorManagers(
        propertyId,
        sectorId,
        { managers: toSectorManagersInput(current) },
        { etag: data?.etag, roles: user?.roles },
      );

      setDraftState(null);
      setPropertySectorNotice(propertyId, sectorId, MESSAGES.saved);
      leave();
    } catch (error) {
      if (error?.status === 404) {
        // O setor saiu do tipo da propriedade, ou foi inativado, durante a
        // edição (casos de borda da spec): a tela mostra o "não encontrado"
        // do PROP 09.10, com "Voltar à propriedade". Nada foi salvo.
        setDraftState(null);
        setIsRemoved(true);
        return;
      }

      if (error?.status === 0) {
        setIsOffline(true);
        return;
      }

      switch (error?.code) {
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setDialog(conflictDialog(refreshAfterConflict));
          return;
        case "VALIDATION_ERROR": {
          const match = /^managers\[(\d+)\]\.userId$/.exec(error.details?.field ?? "");
          const person = match ? current[Number(match[1])] : null;
          if (person) setPersonError(person.name ?? "Uma das pessoas escolhidas");
          else setFieldError(MESSAGES.listInvalid);
          return;
        }
        case "FORBIDDEN":
          setDialog(FORBIDDEN_DIALOG);
          return;
        case "PROPERTY_ALREADY_INACTIVE":
          setDialog(inactivePropertyDialog(propertyName));
          reload();
          return;
        case "SERVICE_UNAVAILABLE":
          setIsUnavailable(true);
          return;
        case "SESSION_ENDED":
          return;
        default:
          if (error?.status === 503) setIsUnavailable(true);
          else setSaveError(MESSAGES.saveFailed);
      }
    } finally {
      setIsSaving(false);
    }
  }

  const collaboratorsCount = data?.collaboratorsCount;
  const collaboratorsLabel =
    typeof collaboratorsCount === "number"
      ? `${collaboratorsCount} ${collaboratorsCount === 1 ? "colaborador" : "colaboradores"}`
      : null;
  const summary = [propertyLabel, collaboratorsLabel].filter(Boolean).join(" • ");
  const listItems = current.map((manager) => toListItem(manager, propertyName, jobTitles));
  const canAdd = canAddSectorManager(current);
  const primaryMissing = isDirty && problem === SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED;
  const saveDisabled =
    !isDirty || (Boolean(problem) && problem !== SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED);

  function renderEmpty() {
    // Sem responsável específico, vale o da propriedade (RN-ORG-46; PROP 09.19).
    return (
      <SectorInfoNote
        message={
          referenceName
            ? `Sem responsável próprio, quem responde é o responsável da propriedade (${referenceName}).`
            : "Sem responsável próprio, quem responde é o responsável da propriedade."
        }
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={requestLeave}
          subtitle={
            sectorName
              ? `Defina quem responde pelo setor ${sectorName}${
                  propertyLabel ? ` na propriedade ${propertyLabel}` : ""
                }.`
              : undefined
          }
          title="Editar responsáveis"
          variant="frame"
        />

        {isRemoved ? (
          <PropertySectorStates
            loadState="not-found"
            onBack={() => router.replace(`/properties/${propertyId}`)}
            onRetry={reload}
          />
        ) : loadState !== "ready" ? (
          <PropertySectorStates
            loadState={loadState}
            onBack={() => router.replace(`/properties/${propertyId}`)}
            onHome={() => router.replace("/home")}
            onRetry={reload}
          />
        ) : (
          <>
            {isUnavailable ? (
              // PROP 09.27: aviso vermelho com "Tentar novamente" dentro dele.
              <InlineAlert
                action={{ label: "Tentar novamente", onPress: handleSave }}
                description="O sistema não respondeu. Nada foi salvo. Tente novamente em alguns instantes."
                title="Serviço indisponível"
                tone={ALERT_TONES.DANGER}
              />
            ) : null}
            {isOffline ? <OfflineBanner message={MESSAGES.offline} /> : null}
            {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}

            {/* PROP 09.14: resumo lilás com o ícone, o setor e a propriedade. */}
            <View style={styles.summary}>
              <View style={styles.thumbnail}>
                <Icon color={colors.brand.primary} name="building" size={20} />
              </View>
              <View style={styles.summaryTexts}>
                <Text style={styles.summaryTitle}>{sectorName}</Text>
                {summary ? <Text style={styles.summaryCaption}>{summary}</Text> : null}
              </View>
            </View>

            <Card>
              <View style={styles.formTitle}>
                <Text accessibilityRole="header" style={styles.formHeading}>
                  Responsáveis do setor
                </Text>
                <Text style={styles.formDescription}>
                  {`Até ${PROPERTY_SECTOR_MANAGERS_LIMIT} pessoas do setor ${sectorName} nesta propriedade. Uma delas é a principal.`}
                </Text>
              </View>
              {personError ? (
                <InlineAlert
                  description={`${personError} não é colaborador do setor ${sectorName} nesta propriedade. Nada foi alterado.`}
                  title="Revise os responsáveis"
                  tone={ALERT_TONES.DANGER}
                />
              ) : null}

              <Text style={styles.counter}>
                {`${current.length} de ${PROPERTY_SECTOR_MANAGERS_LIMIT} responsáveis`}
              </Text>

              {current.length > 0 ? (
                <PropertyManagersList
                  managers={listItems}
                  onRemove={(userId) => change(removeSectorManager(current, userId))}
                  onSetPrimary={(userId) => change(setPrimarySectorManager(current, userId))}
                />
              ) : (
                renderEmpty()
              )}

              <FieldError message={fieldError ?? (primaryMissing ? MESSAGES.primaryRequired : null)} />

              <Button
                buttonStyle={BUTTON_STYLES.OUTLINE}
                disabled={!canAdd}
                label="Adicionar responsável"
                onPress={() => setIsSheetOpen(true)}
                size={BUTTON_SIZES.LARGE}
                style={[styles.button, !canAdd && styles.addDisabled]}
                textStyle={[styles.buttonText, !canAdd && styles.saveDisabledText]}
              />
              {canAdd ? null : <Text style={styles.limit}>{MESSAGES.limit}</Text>}
            </Card>

          </>
        )}
      </ScrollView>

      {loadState === "ready" && !isRemoved ? (
        <View style={styles.actionBar}>
          <View style={styles.actions}>
            <Button
              buttonStyle={BUTTON_STYLES.CLEAR}
              disabled={isSaving}
              label="Cancelar"
              onPress={requestLeave}
              size={BUTTON_SIZES.LARGE}
              style={styles.cancelButton}
              textStyle={styles.buttonText}
            />
            <Button
              disabled={saveDisabled}
              label="Salvar alterações"
              loading={isSaving}
              loadingLabel="Salvando…"
              onPress={handleSave}
              size={BUTTON_SIZES.LARGE}
              style={[styles.footerButton, saveDisabled && !isSaving && styles.saveDisabled]}
              textStyle={[styles.buttonText, saveDisabled && !isSaving && styles.saveDisabledText]}
            />
          </View>
        </View>
      ) : null}

      {/* Montada só aberta: cada abertura começa sem busca nem marcações. */}
      {isSheetOpen ? (
        <PropertyManagersSheet
          currentIds={current.map((manager) => manager.userId)}
          emptyState={(query) => ({
            title: "Nenhum colaborador encontrado",
            description: `Não encontramos colaboradores do setor ${sectorName} para “${query}”. Revise a busca.`,
          })}
          hint={`Só aparecem colaboradores do setor ${sectorName}${
            propertyLabel ? ` na propriedade ${propertyLabel}` : " nesta propriedade"
          }.`}
          onClose={() => setIsSheetOpen(false)}
          onConfirm={addPeople}
          onSearch={searchCollaborators}
          remaining={PROPERTY_SECTOR_MANAGERS_LIMIT - current.length}
          searchPlaceholder="Buscar colaborador"
          title="Adicionar responsável"
          visible
        />
      ) : null}

      <AppModal
        variant="frame"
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
    paddingTop: 11,
    gap: 16,
  },
  // Valores do PROP 09.14.
  summary: {
    paddingVertical: 12,
    paddingHorizontal: 14,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderRadius: 12,
    backgroundColor: colors.palette.primary[50],
  },
  thumbnail: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 10,
    backgroundColor: colors.surface.default,
  },
  summaryTexts: { flex: 1, minWidth: 0, gap: 2 },
  summaryTitle: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.brand.deep,
  },
  summaryCaption: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  formTitle: { gap: 4 },
  formHeading: {
    fontSize: 16,
    lineHeight: 23,
    ...fontVariants.inter.bold,
    color: colors.palette.grey[900],
  },
  formDescription: {
    fontSize: 14,
    lineHeight: 20,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[500],
  },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  counter: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.semiBold,
    color: colors.brand.deep,
  },
  gap6: { gap: 6 },
  gap12: { gap: 12 },
  textButton: { alignSelf: "flex-start", paddingHorizontal: 0 },
  button: { borderRadius: 12, borderWidth: 1.5 },
  // PROP 09.17: com 5, "Adicionar responsável" fica cinza, e o aviso em 13.
  addDisabled: { opacity: 1, borderColor: colors.palette.grey[200] },
  limit: {
    fontSize: 13,
    lineHeight: 19,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[600],
  },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 },
  // PROP 09.14: a mesma barra da edição da propriedade, com a sombra leve em cima.
  actionBar: {
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 28,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
  actions: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
  },
  // O texto começa a 28 da borda da tela, e a borda do botão conta 1.
  cancelButton: { paddingHorizontal: 11, borderRadius: 12 },
  footerButton: { flex: 1, borderRadius: 12 },
  saveDisabled: { opacity: 1, backgroundColor: colors.palette.grey[200], borderColor: colors.palette.grey[200] },
  saveDisabledText: { color: colors.palette.grey[400] },
});
