import { Stack, useLocalSearchParams, usePreventRemove } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { View } from "react-native";
import AppModal from "@/components/ui/AppModal";
import LinkedCollaboratorsStep from "@/features/properties/components/LinkedCollaboratorsStep";
import TransferBatchResult, {
  TransferBatchProgress,
} from "@/features/properties/components/TransferBatchResult";
import TransferDestinationStep from "@/features/properties/components/TransferDestinationStep";
import {
  TRANSFER_STATUS,
  countByStatus,
  hasStaleRefusal,
} from "@/features/properties/collaborator-transfer-model";
import { confirmationTexts, transferredNotice } from "@/features/properties/collaborator-transfer-texts";
import { transferStepStyles } from "@/features/properties/transfer-step-styles";
import useCollaboratorTransfer, {
  TRANSFER_STEP,
} from "@/features/properties/use-collaborator-transfer";
import usePagedSearch, { LIST_PHASE } from "@/features/properties/use-paged-search";
import useServiceContext from "@/features/users/useServiceContext";
import { useHardwareBackAction, useLeave } from "@/hooks/useBackTo";
import { useUserPermissionsState } from "@/hooks/useUserPermissions";
import { PERMISSIONS } from "@/services/permissions/permissions-service";
import { getProperty, listPropertyLinkedUsers } from "@/services/properties/properties-service";

// As três valem para a propriedade da tela: uma concessão com o escopo de outra
// não serve (pesquisa D4).
const REQUIRED_PERMISSIONS = [
  PERMISSIONS.PROPERTIES_READ,
  PERMISSIONS.USERS_LINKS_READ,
  PERMISSIONS.USERS_TRANSFER,
];

/** O estado que a lista mostra sem ser consultada; `null` com acesso. */
function blockedPhase({ can, isLoaded, hasError }, propertyId) {
  if (!isLoaded) return LIST_PHASE.LOADING;
  if (REQUIRED_PERMISSIONS.every((code) => can(code, { propertyId }))) return null;

  // A consulta das permissões falhou: não dá para dizer que a pessoa não as tem.
  return hasError ? "error" : "forbidden";
}

/** Nome da propriedade para os textos. Sem ele, as frases ficam sem o nome. */
function usePropertyName(propertyId, enabled) {
  const [name, setName] = useState("");

  useEffect(() => {
    if (!enabled) return undefined;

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
  }, [enabled, propertyId]);

  return name;
}

/**
 * Colaboradores vinculados à propriedade e a transferência deles para outra
 * (SPEC-018; PROP 18.01 a 18.26), numa rota só: lista, destino, confirmação,
 * envio e conclusão (pesquisa D9). Durante o envio, nada tira a
 * pessoa desta tela: nem o voltar do Android, nem o gesto do iOS, nem o menu.
 */
export default function PropertyCollaboratorsScreen() {
  const { id } = useLocalSearchParams();
  const propertyId = Array.isArray(id) ? id[0] : id;
  const context = useServiceContext();
  const permissions = useUserPermissionsState();
  const blocked = blockedPhase(permissions, propertyId);
  const propertyName = usePropertyName(propertyId, !blocked);
  const transfer = useCollaboratorTransfer(propertyId, context);
  const { step, selected, destination, batch, results } = transfer;
  const list = usePagedSearch(
    useCallback(
      (params) => listPropertyLinkedUsers(propertyId, params, context),
      [context, propertyId],
    ),
    { enabled: !blocked },
  );
  const [notice, setNotice] = useState("");
  const hideNotice = useCallback(() => setNotice(""), []);
  const leave = useLeave(`/properties/${propertyId}`);
  const isSending = step === TRANSFER_STEP.SENDING;

  usePreventRemove(isSending);

  // Os transferidos saem da lista: ela é lida de novo, sem a busca (PROP 18.24). A
  // anterior não serve nem sem conexão, porque ainda os mostraria.
  function returnToReloadedList() {
    const transferredCount = countByStatus(results, TRANSFER_STATUS.TRANSFERRED);

    if (transferredCount > 0) setNotice(transferredNotice(transferredCount));
    list.restart();
    transfer.backToList();
  }

  // Depois de "Escolher outro destino", a lista também pode ter mudado.
  const leaveDestination = batch ? returnToReloadedList : transfer.backToList;

  const backActions = {
    [TRANSFER_STEP.LIST]: leave,
    [TRANSFER_STEP.DESTINATION]: leaveDestination,
    [TRANSFER_STEP.CONFIRM]: transfer.cancelConfirmation,
    [TRANSFER_STEP.SENDING]: () => {},
    [TRANSFER_STEP.RESULT]: returnToReloadedList,
  };
  useHardwareBackAction(backActions[step]);

  function renderStep() {
    if (step === TRANSFER_STEP.LIST) {
      return (
        <LinkedCollaboratorsStep
          list={blocked ? { ...list, phase: blocked, reload: permissions.reload } : list}
          notice={notice}
          onBack={leave}
          onHideNotice={hideNotice}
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
          onBackToProperty={leave}
          // Se alguém mudou desde que a lista abriu, outro destino daria a mesma
          // recusa: antes é preciso conferir a lista.
          onChangeDestination={
            hasStaleRefusal(results) ? returnToReloadedList : transfer.changeDestination
          }
          onRetry={transfer.retry}
          originName={propertyName}
          results={results}
        />
      );
    }

    return (
      <TransferDestinationStep
        destination={destination}
        onBack={leaveDestination}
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
        iconName="alert-triangle"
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
