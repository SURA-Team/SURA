import AppModal from "@/components/ui/AppModal";
import { BUTTON_STYLES } from "@/components/ui/Button";

/**
 * "Descartar alterações?" ao sair de um formulário preenchido.
 *
 * @param {string} [description] o que se perde naquela tela.
 * @param {string} [discardLabel] texto do botão que descarta.
 * @param {boolean} [destructive] pop-up dos frames USR 15.21 e 15.53, com o
 *   botão de descartar em vermelho.
 */
export default function DiscardChangesModal({
  visible,
  onDiscard,
  onClose,
  description = "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
  discardLabel = "Descartar",
  destructive = false,
}) {
  return (
    <AppModal
      description={description}
      iconName="alert-triangle"
      onRequestClose={onClose}
      primaryAction={{
        label: discardLabel,
        onPress: onDiscard,
        buttonStyle: destructive ? BUTTON_STYLES.DANGER : undefined,
      }}
      secondaryAction={{ label: "Continuar editando" }}
      title="Descartar alterações?"
      variant={destructive ? "frame" : undefined}
      visible={visible}
    />
  );
}
