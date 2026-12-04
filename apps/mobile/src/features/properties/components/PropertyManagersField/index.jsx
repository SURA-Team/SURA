import { useCallback, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import AutocompleteField from "@/components/ui/AutocompleteField";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Chip from "@/components/ui/Chip";
import FieldError from "@/components/ui/FieldError";
import PersonRow from "@/components/ui/PersonRow";
import { FIELD_APPEARANCES, fieldStyles } from "@/components/ui/TextField";
import {
  addPropertyManager,
  canAddPropertyManager,
  removePropertyManager,
  setPrimaryPropertyManager,
} from "@/features/properties/property-form-model";
import { formatManagerName } from "@/features/properties/property-presentation";

/**
 * Responsáveis da propriedade, de 1 a 5, com um principal (SPEC-013), no
 * cadastro, na edição (PROP 02.3 e 04.3) e no pop-up de reativação (seção 5.8).
 *
 * Os frames com vários responsáveis ainda não existem: a lista segue o modelo
 * do PROP 05.1 (responsáveis do setor), com a proposta da seção 5.7 da
 * especificação de UX/UI — `Avatar` e nome de cada um, o selo "Principal"
 * (`Badge & Chip`), "Tornar principal" e "Remover" (`Text Button`) em cada
 * linha e "Adicionar responsável" abaixo. A pessoa é escolhida na busca de
 * `listPropertyManagers` (o `Dropdown` dos frames), como no campo único de
 * antes. Sem ninguém escolhido, o campo é o "Responsável" do PROP 02.3.
 *
 * O aplicativo não confere as regras da lista: só deixa de oferecer a adição
 * com 5 e mostra a recusa do servidor em `error` (constituição, VIII).
 *
 * @param {{ id: string, name?: string, primary: boolean }[]} managers
 * @param {(managers: object[], added?: object) => void} onChange recebe a lista
 *   nova e, quando alguém foi acrescentado, a pessoa escolhida na busca.
 * @param {(query: string) => Promise<object[]>} onSearch busca de candidatos.
 */
export default function PropertyManagersField({
  managers = [],
  onChange,
  onSearch,
  error,
  appearance = FIELD_APPEARANCES.DEFAULT,
}) {
  const [query, setQuery] = useState("");
  const [isAdding, setIsAdding] = useState(false);
  const chosenKey = managers.map((manager) => manager.id).join("|");

  // Quem já está na lista não volta como sugestão, como no PROP 05.1.
  const searchCandidates = useCallback(
    (text) => {
      const chosen = chosenKey.split("|");

      return onSearch(text).then((items) => items.filter((item) => !chosen.includes(item.id)));
    },
    [chosenKey, onSearch],
  );

  function handleSelect(person) {
    // Mexer no texto da busca desfaz a escolha (`null`): nada a acrescentar.
    if (!person) return;

    onChange(addPropertyManager(managers, person), person);
    setIsAdding(false);
  }

  function handleRemove(id) {
    const next = removePropertyManager(managers, id);

    if (next.length === 0) setQuery("");
    onChange(next);
  }

  function startAdding() {
    setQuery("");
    setIsAdding(true);
  }

  function renderSearch(label) {
    return (
      <AutocompleteField
        appearance={appearance}
        error={managers.length === 0 ? error : undefined}
        label={label}
        onQueryChange={setQuery}
        onSearch={searchCandidates}
        onSelect={handleSelect}
        placeholder="Selecione o responsável"
        query={query}
        selected={null}
      />
    );
  }

  if (managers.length === 0) return renderSearch("Responsável");

  return (
    <View style={styles.container}>
      <Text style={fieldStyles.label}>{managers.length > 1 ? "Responsáveis" : "Responsável"}</Text>

      {managers.map((manager) => (
        <PersonRow
          action={{ label: "Remover", onPress: () => handleRemove(manager.id) }}
          badge={manager.primary ? <Chip label="Principal" /> : null}
          bordered
          key={manager.id}
          name={formatManagerName(manager)}
          secondaryAction={
            manager.primary
              ? undefined
              : {
                  label: "Tornar principal",
                  onPress: () => onChange(setPrimaryPropertyManager(managers, manager.id)),
                }
          }
        />
      ))}

      {isAdding ? (
        renderSearch("Novo responsável")
      ) : (
        <Button
          buttonStyle={BUTTON_STYLES.CLEAR}
          disabled={!canAddPropertyManager(managers)}
          label="Adicionar responsável"
          onPress={startAdding}
          size={BUTTON_SIZES.SMALL}
          style={styles.textButton}
        />
      )}

      <FieldError message={error} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  textButton: { alignSelf: "flex-start", paddingHorizontal: 0 },
});
