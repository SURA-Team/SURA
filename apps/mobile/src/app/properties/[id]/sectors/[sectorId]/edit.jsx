import { router } from "expo-router";
import { useCallback, useMemo, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import AutocompleteField from "@/components/ui/AutocompleteField";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import Chip from "@/components/ui/Chip";
import FieldError from "@/components/ui/FieldError";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import SectionSelect from "@/components/ui/SectionSelect";
import { CONFLICT_TITLE, conflictDescription } from "@/features/links/link-messages";
import useLeaveGuard from "@/features/links/use-leave-guard";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import { ALREADY_INACTIVE_DIALOG } from "@/features/properties/property-dialogs";
import { formatManagerName } from "@/features/properties/property-presentation";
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
import usePropertySector, { propertySectorRoute } from "@/features/properties/use-property-sector";
import useAuth from "@/hooks/useAuth";
import {
  getPropertySectorManagers,
  listPropertySectorCollaborators,
  replacePropertySectorManagers,
} from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// O frame só desenha a seção "Responsável".
const SECTION_OPTIONS = [{ label: "Responsável", value: "manager" }];

// A busca traz 10 colaboradores por vez, como as outras listas (FR-012).
const SEARCH_PAGE_SIZE = 10;

// Textos provisórios, no padrão das telas de propriedades, até a UX/UI validar
// (seção "Estados de cada tela" da spec).
const MESSAGES = Object.freeze({
  primaryRequired: "Escolha o novo principal antes de salvar.",
  listInvalid: `Escolha até ${PROPERTY_SECTOR_MANAGERS_LIMIT} responsáveis e marque o principal.`,
  personInvalid:
    "Uma das pessoas escolhidas não é colaboradora deste setor nesta propriedade. Revise a lista.",
  saveFailed: "Não foi possível salvar. Tente novamente.",
  reloadFailed: "Não foi possível recarregar a lista. Tente novamente em instantes.",
  offline: "Sem conexão. Verifique sua internet: nada foi salvo.",
  limit: `Limite de ${PROPERTY_SECTOR_MANAGERS_LIMIT} responsáveis atingido.`,
});

const FORBIDDEN_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Sem permissão para esta ação",
  description:
    "Seu perfil não permite trocar os responsáveis deste setor. Fale com o administrador do SURA.",
  primaryAction: { label: "Entendi" },
});

const UNAVAILABLE_DIALOG = Object.freeze({
  iconName: "alert",
  title: "Serviço indisponível",
  description:
    "Não foi possível conferir os colaboradores do setor agora. Nada foi salvo. Tente novamente em instantes.",
  primaryAction: { label: "Entendi" },
});

/** Mensagem do `VALIDATION_ERROR` pelo `details.field` (ADR-011). */
function validationMessage(field) {
  if (/^managers\[\d+\]\.userId$/.test(field ?? "")) return MESSAGES.personInvalid;
  return MESSAGES.listInvalid;
}

/**
 * Edição dos responsáveis do setor na propriedade (PROP 05.1; SPEC-009,
 * história 2), por `replacePropertySectorManagers`: a lista completa, de 0 a 5,
 * com o principal destacado e "Tornar principal" (FR-012), e o `ETag` lido em
 * `If-Match` (ADR-017). A pessoa é escolhida na busca por nome entre os
 * colaboradores do setor naquela propriedade (`listPropertyLinkedUsers` com
 * `sectorId`).
 *
 * O aplicativo só avisa antes de salvar (limite de 5 e principal obrigatório);
 * o servidor confere tudo (constituição, princípio VIII). Com HTTP 412 ou 428,
 * nada foi salvo: o aviso aparece, e "Salvar" vira "Recarregar", como em
 * Vínculos → Setores.
 */
export default function EditPropertySectorScreen() {
  const { user } = useAuth();
  const { propertyId, sectorId, propertyName, data, setData, loadState, reload } =
    usePropertySector();
  // Rascunho da edição, preso ao `ETag` em que começou: quando a lista salva
  // muda (salvar ou recarregar depois do 412), a edição recomeça sobre ela.
  const [draftState, setDraftState] = useState(null);
  const [query, setQuery] = useState("");
  const [isAdding, setIsAdding] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isConflict, setIsConflict] = useState(false);
  const [fieldError, setFieldError] = useState(null);
  const [saveError, setSaveError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [dialog, setDialog] = useState(null);
  // O setor saiu do tipo da propriedade, ou foi inativado, durante a edição.
  const [isRemoved, setIsRemoved] = useState(false);

  // A lista e o `ETag` lidos: o detalhe traz o mesmo `ETag` da lista de
  // responsáveis (contrato, `getPropertySector`).
  const savedDraft = useMemo(() => toSectorManagersDraft(data?.managers), [data]);
  const draft = draftState && draftState.etag === data?.etag ? draftState.list : null;
  const current = draft ?? savedDraft;
  const isDirty = draft !== null && hasSectorManagersChanges(draft, savedDraft);
  const problem = findSectorManagersProblem(current);

  const detailRoute = propertySectorRoute(propertyId, sectorId, propertyName);
  const { leave, requestLeave } = useLeaveGuard({ isDirty, fallback: detailRoute, setDialog });

  const searchCollaborators = useCallback(
    (text) => {
      const chosen = current.map((manager) => manager.userId);

      return listPropertySectorCollaborators(propertyId, sectorId, {
        page: 1,
        pageSize: SEARCH_PAGE_SIZE,
        search: text,
      }).then((result) => result.items.filter((person) => !chosen.includes(person.id)));
    },
    [current, propertyId, sectorId],
  );

  function change(nextDraft) {
    setFieldError(null);
    setSaveError(null);
    setNotice(null);
    setDraftState({ etag: data?.etag, list: nextDraft });
  }

  function handleSelect(person) {
    // Mexer no texto da busca desfaz a escolha (`null`): nada a acrescentar.
    if (!person) return;

    change(addSectorManager(current, person));
    setQuery("");
    setIsAdding(false);
  }

  /** "Recarregar": a lista atual e o novo `ETag`; a pessoa refaz a edição sobre ela. */
  async function reloadAfterConflict() {
    try {
      const latest = await getPropertySectorManagers(propertyId, sectorId);
      setData((previous) => ({
        ...previous,
        managers: latest.managers,
        reference: latest.reference,
        etag: latest.etag,
      }));
      setDraftState(null);
      setIsConflict(false);
      setSaveError(null);
      setNotice("Lista recarregada com a versão atual.");
    } catch {
      setSaveError(MESSAGES.reloadFailed);
    }
  }

  async function handleSave() {
    setIsSaving(true);
    setFieldError(null);
    setSaveError(null);
    setNotice(null);

    try {
      const result = await replacePropertySectorManagers(
        propertyId,
        sectorId,
        { managers: toSectorManagersInput(current) },
        { etag: data?.etag, roles: user?.roles },
      );

      setData((previous) => ({
        ...previous,
        managers: result.managers,
        reference: result.reference,
        etag: result.etag,
      }));
      setDraftState(null);
      setNotice("Alterações salvas.");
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
        setSaveError(MESSAGES.offline);
        return;
      }

      switch (error?.code) {
        case "PRECONDITION_FAILED":
        case "PRECONDITION_REQUIRED":
          setIsConflict(true);
          return;
        case "VALIDATION_ERROR":
          setFieldError(validationMessage(error.details?.field));
          return;
        case "FORBIDDEN":
          setDialog(FORBIDDEN_DIALOG);
          return;
        case "PROPERTY_ALREADY_INACTIVE":
          setDialog(ALREADY_INACTIVE_DIALOG);
          reload();
          return;
        case "SERVICE_UNAVAILABLE":
          setDialog(UNAVAILABLE_DIALOG);
          return;
        case "SESSION_ENDED":
          return;
        default:
          if (error?.status === 503) setDialog(UNAVAILABLE_DIALOG);
          else setSaveError(MESSAGES.saveFailed);
      }
    } finally {
      setIsSaving(false);
    }
  }

  const savedIds = savedDraft.map((manager) => manager.userId);
  const kept = current.filter((manager) => savedIds.includes(manager.userId));
  const added = current.filter((manager) => !savedIds.includes(manager.userId));

  function renderManager(manager) {
    return (
      <PersonRow
        action={{ label: "Remover", onPress: () => change(removeSectorManager(current, manager.userId)) }}
        badge={manager.primary ? <Chip label="Principal" /> : null}
        bordered
        key={manager.userId}
        name={formatManagerName(manager)}
        secondaryAction={
          manager.primary
            ? undefined
            : {
                label: "Tornar principal",
                onPress: () => change(setPrimarySectorManager(current, manager.userId)),
              }
        }
        subtitle={manager.jobTitleName ?? undefined}
      />
    );
  }

  function renderAdd() {
    if (!canAddSectorManager(current)) return <Text style={styles.caption}>{MESSAGES.limit}</Text>;

    if (isAdding) {
      return (
        <AutocompleteField
          label="Novo responsável"
          onQueryChange={setQuery}
          onSearch={searchCollaborators}
          onSelect={handleSelect}
          placeholder="Busque pelo nome"
          query={query}
          selected={null}
        />
      );
    }

    return (
      <Button
        disabled={isConflict}
        label="Adicionar novo responsável"
        onPress={() => {
          setQuery("");
          setIsAdding(true);
        }}
        size={BUTTON_SIZES.LARGE}
        style={styles.button}
        textStyle={styles.buttonText}
      />
    );
  }

  const collaboratorsCount = data?.collaboratorsCount;
  const collaboratorsLabel =
    typeof collaboratorsCount === "number"
      ? `${collaboratorsCount} ${collaboratorsCount === 1 ? "colaborador" : "colaboradores"}`
      : null;
  const jobTitlesCount = data?.jobTitles?.length ?? 0;
  const jobTitlesLabel = `${jobTitlesCount} ${jobTitlesCount === 1 ? "cargo" : "cargos"}`;
  const summary = [propertyName, collaboratorsLabel, jobTitlesLabel]
    .filter(Boolean)
    .join(" • ");

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={styles.content}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={requestLeave}
          subtitle={data ? `Defina quem responde pelo setor ${data.sector.name}.` : undefined}
          title="Editar setor"
        />

        {isRemoved ? (
          <PropertySectorStates
            loadState="not-found"
            onBack={() => router.replace(`/properties/${propertyId}`)}
            onRetry={reload}
          />
        ) : loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={reload} />
        ) : (
          <>
            {notice ? <InlineNotice message={notice} tone={NOTICE_TONES.SUCCESS} /> : null}
            {isConflict ? (
              <InlineAlert
                description={conflictDescription("os responsáveis do setor")}
                title={CONFLICT_TITLE}
                tone={ALERT_TONES.WARNING}
              />
            ) : null}
            {saveError ? <InlineNotice message={saveError} tone={NOTICE_TONES.ERROR} /> : null}

            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text style={styles.summaryTitle}>{data.sector.name}</Text>
              <Text style={styles.caption}>{summary}</Text>
            </Card>

            <SectionSelect
              label="Seção da edição"
              onChange={() => {}}
              options={SECTION_OPTIONS}
              value="manager"
            />

            <Card
              description="A pessoa responsável concentra decisões e aprovações."
              style={styles.gap12}
              title="Responsável pelo setor"
              variant={CARD_VARIANTS.WARM}
            >
              <Text style={styles.overline}>Responsável atual</Text>
              {kept.length > 0 ? (
                kept.map(renderManager)
              ) : (
                // Sem responsável específico, vale o da propriedade (RN-ORG-46).
                <Text style={styles.caption}>Vale o responsável da propriedade.</Text>
              )}

              {added.length > 0 ? (
                <>
                  <Text style={styles.overline}>Novo responsável</Text>
                  {added.map(renderManager)}
                </>
              ) : null}

              {renderAdd()}

              <FieldError
                message={
                  fieldError ??
                  (isDirty && problem === SECTOR_MANAGERS_PROBLEMS.PRIMARY_REQUIRED
                    ? MESSAGES.primaryRequired
                    : null)
                }
              />
            </Card>
          </>
        )}
      </ScrollView>

      {/* Barra fixa no rodapé, como no frame do PROP 05.1. */}
      {loadState === "ready" ? (
        <View style={styles.footer}>
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            disabled={isSaving}
            label="Cancelar"
            onPress={requestLeave}
            size={BUTTON_SIZES.LARGE}
            style={styles.cancelButton}
            textStyle={styles.buttonText}
          />
          {isConflict ? (
            <Button
              label="Recarregar"
              onPress={reloadAfterConflict}
              size={BUTTON_SIZES.LARGE}
              style={styles.footerButton}
              textStyle={styles.buttonText}
            />
          ) : (
            <Button
              disabled={!isDirty || Boolean(problem)}
              label="Salvar alterações"
              loading={isSaving}
              loadingLabel="Enviando…"
              onPress={handleSave}
              size={BUTTON_SIZES.LARGE}
              style={styles.footerButton}
              textStyle={styles.buttonText}
            />
          )}
        </View>
      ) : null}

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
  summary: { gap: 6 },
  summaryTitle: {
    ...typography.h4,
    ...fontVariants.inter.semiBold,
    color: colors.wireframe.heading,
  },
  caption: {
    ...typography.small,
    ...fontVariants.inter.regular,
    color: colors.palette.grey[800],
  },
  gap12: { gap: 12 },
  overline: {
    ...typography.label,
    ...fontVariants.inter.semiBold,
    color: colors.palette.grey[900],
  },
  button: { borderRadius: 8 },
  buttonText: { ...fontVariants.inter.semiBold, fontSize: 14, lineHeight: 20 },
  footer: {
    width: "100%",
    maxWidth: 720,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    gap: 16,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.palette.grey[200],
    // Mesma barra de ações da lista de propriedades.
    backgroundColor: colors.surface.default,
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -4 },
    shadowOpacity: 0.08,
    shadowRadius: 16,
    elevation: 8,
  },
  cancelButton: { borderRadius: 8, paddingHorizontal: 16 },
  footerButton: { flex: 1, borderRadius: 8 },
});
