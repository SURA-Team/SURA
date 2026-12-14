import { Stack, useLocalSearchParams, usePreventRemove } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import LinkedCollaboratorsStep from "@/features/properties/components/LinkedCollaboratorsStep";
import TransferBatchResult, {
  TransferBatchProgress,
} from "@/features/properties/components/TransferBatchResult";
import TransferDestinationStep from "@/features/properties/components/TransferDestinationStep";
import { confirmationTexts } from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import useCollaboratorTransfer, {
  TRANSFER_STEP,
} from "@/features/properties/use-collaborator-transfer";
import usePagedSearch from "@/features/properties/use-paged-search";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import { getProperty, listPropertyLinkedUsers } from "@/services/properties/properties-service";

/** Nome da propriedade para os textos. Sem ele, as frases ficam sem o nome. */
function usePropertyName(propertyId) {
  const [name, setName] = useState("");

  useEffect(() => {
    let isMounted = true;

    getProperty(propertyId)
      .then(({ property }) => {
        if (isMounted) setName(property.name);
      })
      // A lista mostra a própria falha; a do nome não impede a transferência.
      .catch(() => {});

    return () => {
      isMounted = false;
    };
  }, [propertyId]);

  return name;
}

/**
 * Colaboradores vinculados à propriedade e a transferência deles para outra
 * (SPEC-018, história 1; PROP 18.01 a 18.20), numa rota só: lista, destino,
 * confirmação, envio e conclusão (pesquisa D9). Durante o envio, nada tira a
 * pessoa desta tela: nem o voltar do Android, nem o gesto do iOS, nem o menu.
 */
export default function PropertyCollaboratorsScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const propertyName = usePropertyName(propertyId);
  const transfer = useCollaboratorTransfer(propertyId, context);
  const { step, selected, destination, batch, results } = transfer;
  const list = usePagedSearch(
    useCallback(
      (params) => listPropertyLinkedUsers(propertyId, params, context),
      [context, propertyId],
    ),
  );
  const leave = useLeave(`/properties/${propertyId}`);
  const isSending = step === TRANSFER_STEP.SENDING;

  usePreventRemove(isSending);

  // Os transferidos saem da lista: ela é lida de novo, sem a busca.
  function returnToReloadedList() {
    list.clearSearch();
    list.reload();
    transfer.backToList();
  }

  const backActions = {
    [TRANSFER_STEP.LIST]: leave,
    [TRANSFER_STEP.DESTINATION]: transfer.backToList,
    [TRANSFER_STEP.CONFIRM]: transfer.cancelConfirmation,
    [TRANSFER_STEP.SENDING]: () => {},
    [TRANSFER_STEP.RESULT]: returnToReloadedList,
  };
  useHardwareBackAction(backActions[step]);

  function renderStep() {
    if (step === TRANSFER_STEP.LIST) {
      return (
        <LinkedCollaboratorsStep
          list={list}
          onBack={leave}
          onToggle={transfer.toggle}
          onTransfer={transfer.openDestination}
          propertyName={propertyName}
          selected={selected}
        />
      );
    }
    if (isSending) return <TransferBatchProgress results={results} />;
    if (step === TRANSFER_STEP.RESULT) {
      return (
        <TransferBatchResult
          batch={batch}
          onBackToList={returnToReloadedList}
          onBackToProperty={leave}
          originName={propertyName}
          results={results}
        />
      );
    }

    return (
      <TransferDestinationStep
        destination={destination}
        onBack={transfer.backToList}
        onChoose={transfer.chooseDestination}
        onTransfer={transfer.askConfirmation}
        originPropertyId={propertyId}
        selected={selected}
      />
    );
  }

  return (
    <View style={transferStepStyles.screen}>
      {/* O gesto do iOS sairia da rota, e não da etapa: só vale na primeira e na
          última. */}
      <Stack.Screen
        options={{ gestureEnabled: step === TRANSFER_STEP.LIST || step === TRANSFER_STEP.RESULT }}
      />
      {renderStep()}
      <AppModal
        iconName="alert"
        onRequestClose={transfer.cancelConfirmation}
        primaryAction={{
          label: "Sim, transferir",
          // Sem devolver a promessa: o pop-up fecha, e o andamento é da tela.
          onPress: () => {
            transfer.confirm();
          },
        }}
        secondaryAction={{ label: "Cancelar" }}
        variant="frame"
        visible={step === TRANSFER_STEP.CONFIRM}
        {...(destination ? confirmationTexts(selected, destination.name) : null)}
      />
    </View>
  );
}
