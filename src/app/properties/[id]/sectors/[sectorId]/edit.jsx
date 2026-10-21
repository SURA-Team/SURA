import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import AppModal from "@/components/ui/AppModal";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Card, { CARD_VARIANTS } from "@/components/ui/Card";
import InlineNotice, { NOTICE_TONES } from "@/components/ui/InlineNotice";
import OptionSheet from "@/components/ui/OptionSheet";
import PageHeading from "@/components/ui/PageHeading";
import PersonRow from "@/components/ui/PersonRow";
import SectionSelect from "@/components/ui/SectionSelect";
import PropertySectorStates from "@/features/properties/components/PropertySectorStates";
import { discardChangesDialog } from "@/features/properties/property-dialogs";
import usePropertySector from "@/features/properties/use-property-sector";
import useAuth from "@/hooks/useAuth";
import useHardwareBack from "@/hooks/useHardwareBack";
import {
  listPropertySectorManagerCandidates,
  replacePropertySectorManagers,
} from "@/services/property-sectors/property-sectors-service";
import { colors, fontVariants, typography } from "@/theme";

// O frame só desenha a seção "Responsável".
const SECTION_OPTIONS = [{ label: "Responsável", value: "manager" }];

function sameIds(left, right) {
  return left.length === right.length && left.every((id, index) => id === right[index]);
}

/**
 * Edição do responsável pelo setor na propriedade (PROP 05.1). Só mock: o
 * contrato não tem os responsáveis específicos (seção 5.7 da especificação).
 *
 * PENDENTE na especificação: o frame é ambíguo quanto à quantidade de
 * responsáveis (RN-ORG-42 e RN-ORG-43) e não desenha a escolha da pessoa. Aqui
 * a lista é editada inteira, e a escolha usa a folha de opções.
 */
export default function EditPropertySectorScreen() {
  const insets = useSafeAreaInsets();
  const { user } = useAuth();
  const { propertyId, sectorId, data, setData, loadState, reload } = usePropertySector();
  const [candidates, setCandidates] = useState([]);
  const [draftIds, setDraftIds] = useState(null);
  const [isPickerVisible, setIsPickerVisible] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [saveState, setSaveState] = useState(null);
  const [dialog, setDialog] = useState(null);

  const savedIds = data?.managers.map((manager) => manager.id) ?? [];
  const ids = draftIds ?? savedIds;
  const isDirty = draftIds !== null && !sameIds(draftIds, savedIds);

  useEffect(() => {
    let isMounted = true;

    listPropertySectorManagerCandidates(propertyId, sectorId)
      .then((result) => {
        if (isMounted) setCandidates(result.items);
      })
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, [propertyId, sectorId]);

  const leave = useCallback(() => {
    if (router.canGoBack()) router.back();
    else router.replace(`/properties/${propertyId}/sectors/${sectorId}`);
  }, [propertyId, sectorId]);

  const handleCancel = useCallback(() => {
    if (isDirty) setDialog(discardChangesDialog(leave));
    else leave();
  }, [isDirty, leave]);

  useHardwareBack(
    useCallback(() => {
      handleCancel();
      return true;
    }, [handleCancel]),
  );

  function changeIds(nextIds) {
    setSaveState(null);
    setDraftIds(nextIds);
  }

  async function handleSave() {
    setIsSaving(true);
    setSaveState(null);

    try {
      const result = await replacePropertySectorManagers(
        propertyId,
        sectorId,
        { managerIds: ids },
        { roles: user?.roles },
      );

      setData(result);
      setDraftIds(null);
      setSaveState("saved");
    } catch (error) {
      setSaveState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
    } finally {
      setIsSaving(false);
    }
  }

  const personOf = (id) => candidates.find((person) => person.id === id) ??
    data?.managers.find((manager) => manager.id === id);
  const current = ids.filter((id) => savedIds.includes(id)).map(personOf).filter(Boolean);
  const added = ids.filter((id) => !savedIds.includes(id)).map(personOf).filter(Boolean);
  const pickerOptions = candidates
    .filter((person) => !ids.includes(person.id))
    .map((person) => ({ label: person.name, value: person.id, description: person.jobTitle }));

  function renderPerson(person) {
    return (
      <PersonRow
        action={{ label: "Remover", onPress: () => changeIds(ids.filter((id) => id !== person.id)) }}
        bordered
        key={person.id}
        name={person.name}
        subtitle={person.jobTitle}
      />
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView
        contentContainerStyle={[styles.content, { paddingBottom: insets.bottom + 24 }]}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <PageHeading
          onBack={handleCancel}
          subtitle={data ? `Defina quem responde pelo setor ${data.sector.name}.` : undefined}
          title="Editar setor"
        />

        {loadState !== "ready" ? (
          <PropertySectorStates loadState={loadState} onBack={leave} onRetry={reload} />
        ) : (
          <>
            {saveState === "saved" ? (
              <InlineNotice
                message="O histórico do setor foi atualizado."
                title="Alterações salvas"
                tone={NOTICE_TONES.SUCCESS}
              />
            ) : null}
            {saveState === "forbidden" ? (
              <InlineNotice message="Seu perfil não permite editar setores. Fale com o administrador do SURA." />
            ) : null}
            {saveState === "error" ? (
              <InlineNotice message="Não foi possível salvar. Tente novamente." />
            ) : null}

            <Card style={styles.summary} variant={CARD_VARIANTS.WARM}>
              <Text style={styles.summaryTitle}>{data.sector.name}</Text>
              <Text style={styles.caption}>
                {`${data.property.name} • ${data.collaboratorsCount} colaboradores • ${data.jobTitlesCount} cargos`}
              </Text>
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
              {current.length > 0 ? (
                current.map(renderPerson)
              ) : (
                <Text style={styles.caption}>Vale o responsável da propriedade.</Text>
              )}

              {added.length > 0 ? (
                <>
                  <Text style={styles.overline}>Novo responsável</Text>
                  {added.map(renderPerson)}
                </>
              ) : null}

              <Button
                label="Adicionar novo responsável"
                onPress={() => setIsPickerVisible(true)}
                size={BUTTON_SIZES.LARGE}
                style={styles.button}
                textStyle={styles.buttonText}
              />
            </Card>

            <Button
              buttonStyle={BUTTON_STYLES.OUTLINE}
              disabled={isSaving}
              label="Cancelar"
              onPress={handleCancel}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
            <Button
              disabled={!isDirty}
              label="Salvar alterações"
              loading={isSaving}
              loadingLabel="Enviando…"
              onPress={handleSave}
              size={BUTTON_SIZES.LARGE}
              style={styles.button}
              textStyle={styles.buttonText}
            />
            <Text style={styles.caption}>As alterações serão registradas no histórico do setor.</Text>
          </>
        )}
      </ScrollView>

      <OptionSheet
        emptyLabel="Todas as pessoas do setor já são responsáveis."
        onClose={() => setIsPickerVisible(false)}
        onSelect={(option) => {
          changeIds([...ids, option.value]);
          setIsPickerVisible(false);
        }}
        options={pickerOptions}
        title="Novo responsável"
        visible={isPickerVisible}
      />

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
});
