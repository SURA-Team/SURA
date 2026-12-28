import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import TextField from "@/components/ui/TextField";
import {
  OFFER_ACTION,
  OFFER_BODY,
  OFFER_FOOTER,
  OFFER_TITLE,
  SAVED_BADGE,
} from "../draft-messages";
import { useFormDraft } from "../useFormDraft";

// Formulário de teste do rascunho (SPEC-014, T015 e T025): dois campos de
// texto, um campo de arquivo, "Enviar" e "Cancelar". Mostra o aviso, o selo e
// os avisos como texto, sem o desenho dos frames, que é de quem liga o
// mecanismo num cadastro real. Não é tela do aplicativo.
export default function DraftTestForm({
  formType = "property",
  userId = "u-1",
  filesToPick = [],
  onSubmit = async () => true,
  onCancel = () => {},
}) {
  const draft = useFormDraft({ formType, userId, labelField: "name" });
  const [values, setValues] = useState({ name: "", city: "" });
  const [files, setFiles] = useState([]);

  function change(field, value) {
    setValues((current) => ({ ...current, [field]: value }));
    draft.fieldChanged(field, value);
  }

  async function accept() {
    const restored = await draft.accept();
    setValues((current) => ({ ...current, ...restored.values }));
    setFiles(restored.files.files ?? []);
  }

  async function pick() {
    const next = [...files, ...filesToPick];
    setFiles(next);
    draft.fieldChanged("files", next);
    await draft.attachFiles("files", next);
  }

  async function submit() {
    const confirmed = await onSubmit({ values, files });
    // FR-010: só depois que o servidor confirmou o cadastro.
    if (confirmed) await draft.clearAfterSuccess();
  }

  function cancel() {
    // FR-008: sai sem pedir confirmação e mantém o rascunho.
    draft.cancel();
    draft.dismissNotice();
    onCancel();
  }

  return (
    <View>
      {draft.status === "loading" ? <Text testID="loading">Carregando</Text> : null}
      {draft.status === "offer" ? (
        <View testID="offer">
          <Text>{OFFER_TITLE}</Text>
          <Text>
            {OFFER_BODY[formType]({
              label: draft.offerLabel,
              savedAt: draft.offerSavedAt,
              fileCount: draft.offerFileCount,
            })}
          </Text>
          <Pressable testID="accept" onPress={accept}>
            <Text>{OFFER_ACTION}</Text>
          </Pressable>
          <Text>{OFFER_FOOTER}</Text>
        </View>
      ) : null}
      {draft.savedBadgeVisible ? <Text testID="badge">{SAVED_BADGE}</Text> : null}
      {draft.notice ? <Text testID="notice">{draft.notice.message}</Text> : null}
      <TextField
        label="Nome"
        testID="name"
        value={values.name}
        onChangeText={(value) => change("name", value)}
        onBlur={() => draft.fieldLeft("name", values.name)}
      />
      <TextField
        label="Cidade"
        testID="city"
        value={values.city}
        onChangeText={(value) => change("city", value)}
        onBlur={() => draft.fieldLeft("city", values.city)}
      />
      <Pressable testID="pick" onPress={pick}>
        <Text>Escolher arquivo</Text>
      </Pressable>
      <Text testID="files">{files.map((file) => file.fileName).join(", ")}</Text>
      <Pressable testID="submit" onPress={submit}>
        <Text>Enviar</Text>
      </Pressable>
      <Pressable testID="cancel" onPress={cancel}>
        <Text>Cancelar</Text>
      </Pressable>
    </View>
  );
}
