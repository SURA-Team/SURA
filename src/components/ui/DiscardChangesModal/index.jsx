import AppModal from "@/components/ui/AppModal";

/** "Descartar alterações?" ao sair de um formulário preenchido. */
export default function DiscardChangesModal({ visible, onDiscard, onClose }) {
  return (
    <AppModal
      description="Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas."
      iconName="alert"
      onRequestClose={onClose}
      primaryAction={{ label: "Descartar", onPress: onDiscard }}
      secondaryAction={{ label: "Continuar editando" }}
      title="Descartar alterações?"
      visible={visible}
    />
  );
}
