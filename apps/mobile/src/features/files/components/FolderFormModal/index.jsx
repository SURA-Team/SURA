import { useState } from "react";
import AppModal from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import {
  FOLDER_NAME_MAX_LENGTH,
  describeCreateLocation,
  folderFormError,
  validateFolderName,
} from "@/features/files/folder-model";
import { colors } from "@/theme";

export const FOLDER_FORM_MODES = Object.freeze({ CREATE: "create", RENAME: "rename" });

const TEXTS = {
  [FOLDER_FORM_MODES.CREATE]: { title: "Nova pasta", action: "Criar pasta", loading: "Criando…" },
  [FOLDER_FORM_MODES.RENAME]: {
    title: "Renomear pasta",
    action: "Salvar nome",
    loading: "Salvando…",
    description: "Os arquivos continuam dentro dela, e a mudança fica no histórico.",
  },
};

// Altura da entrada do ARQ 02.10, com a borda do foco; com erro, ela não muda.
const FIELD_BOX = { height: 53 };

/**
 * Criar e renomear pasta (ARQ 02.10, 02.11 e 02.12). O nome repetido no mesmo nível
 * volta do servidor (409 `FOLDER_NAME_ALREADY_EXISTS`) e aparece no campo (FR-023).
 * `onSubmit(name)` devolve uma promessa; outra falha fica com quem chama, que mostra
 * o erro dela, e o pop-up fecha.
 *
 * @param {{ name: string }[]} path pastas do caminho até onde a pasta fica.
 */
export default function FolderFormModal({
  visible,
  mode,
  initialName = "",
  path = [],
  ownerUnit,
  onSubmit,
  onClose,
  onFailure,
}) {
  const [name, setName] = useState(initialName);
  const [error, setError] = useState(null);
  const texts = TEXTS[mode] ?? TEXTS[FOLDER_FORM_MODES.CREATE];

  // A cada abertura, o campo volta ao nome inicial e sem erro.
  const [wasVisible, setWasVisible] = useState(visible);
  if (visible !== wasVisible) {
    setWasVisible(visible);
    if (visible) {
      setName(initialName);
      setError(null);
    }
  }

  async function handleSubmit() {
    const checked = validateFolderName(name);
    if (checked.error) {
      setError(checked.error);
      return;
    }
    try {
      await onSubmit(checked.name);
      onClose?.();
    } catch (failure) {
      const message = folderFormError(failure, checked.name, path);
      if (message) setError(message);
      else {
        onClose?.();
        onFailure?.(failure);
      }
    }
  }

  return (
    <AppModal
      description={
        mode === FOLDER_FORM_MODES.RENAME ? texts.description : describeCreateLocation(path, ownerUnit)
      }
      iconBackground={colors.palette.primary[50]}
      iconColor={colors.brand.primary}
      iconName="archive"
      iconSize={32}
      keepKeyboardOpen
      onRequestClose={onClose}
      primaryAction={{
        label: texts.action,
        loadingLabel: texts.loading,
        closeOnPress: false,
        onPress: handleSubmit,
      }}
      secondaryAction={{
        label: "Cancelar",
        buttonStyle: BUTTON_STYLES.CLEAR,
        onPress: onClose,
      }}
      title={texts.title}
      variant="frame"
      visible={visible}
    >
      <TextField
        appearance={FIELD_APPEARANCES.FRAME}
        autoFocus
        error={error ?? undefined}
        frameInputStyle={FIELD_BOX}
        highlightOnFocus
        label="Nome da pasta"
        maxLength={FOLDER_NAME_MAX_LENGTH}
        onChangeText={(value) => {
          setName(value);
          setError(null);
        }}
        returnKeyType="done"
        value={name}
      />
    </AppModal>
  );
}
