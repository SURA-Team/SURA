import { useCallback, useEffect, useMemo, useReducer, useRef } from "react";
import { transferUser } from "@/services/users/users-service";
import { createTransferBatchRunner } from "./collaborator-transfer-batch";
import { TRANSFER_STATUS, selectionAfterBatch, toggleCollaborator } from "./collaborator-transfer-model";

/** Etapas da transferência de colaboradores, numa rota só (SPEC-018, D9). */
export const TRANSFER_STEP = Object.freeze({
  LIST: "list",
  DESTINATION: "destination",
  CONFIRM: "confirm",
  SENDING: "sending",
  RESULT: "result",
});

export const INITIAL_TRANSFER_STATE = Object.freeze({
  step: TRANSFER_STEP.LIST,
  selected: Object.freeze([]),
  destination: null,
  // O lote enviado: a seleção e o destino do momento da confirmação.
  batch: null,
  results: Object.freeze([]),
});

/**
 * Redutor das etapas. Cada ação só vale na etapa dela: em `sending`, só o
 * andamento e a conclusão mudam alguma coisa.
 */
export function collaboratorTransferReducer(state, action) {
  const { step } = state;

  switch (action.type) {
    case "toggle":
      if (step !== TRANSFER_STEP.LIST) return state;
      return { ...state, selected: toggleCollaborator(state.selected, action.collaborator) };
    case "openDestination":
      if (step !== TRANSFER_STEP.LIST || state.selected.length === 0) return state;
      return { ...state, step: TRANSFER_STEP.DESTINATION };
    case "chooseDestination":
      if (step !== TRANSFER_STEP.DESTINATION) return state;
      return { ...state, destination: action.destination };
    case "askConfirmation":
      if (step !== TRANSFER_STEP.DESTINATION || !state.destination) return state;
      return { ...state, step: TRANSFER_STEP.CONFIRM };
    case "cancelConfirmation":
      if (step !== TRANSFER_STEP.CONFIRM) return state;
      return { ...state, step: TRANSFER_STEP.DESTINATION };
    case "start":
      if (step !== TRANSFER_STEP.CONFIRM) return state;
      return {
        ...state,
        step: TRANSFER_STEP.SENDING,
        batch: action.batch,
        results: action.batch.items.map(({ id }) => ({ id, status: TRANSFER_STATUS.PENDING })),
      };
    case "progress":
      if (step !== TRANSFER_STEP.SENDING) return state;
      return { ...state, results: action.results };
    case "finish":
      if (step !== TRANSFER_STEP.SENDING) return state;
      return { ...state, step: TRANSFER_STEP.RESULT, results: action.results };
    case "backToList":
      if (step === TRANSFER_STEP.DESTINATION) return { ...state, step: TRANSFER_STEP.LIST };
      if (step !== TRANSFER_STEP.RESULT) return state;
      return {
        ...INITIAL_TRANSFER_STATE,
        selected: selectionAfterBatch(state.batch.items, state.results),
      };
    default:
      return state;
  }
}

/**
 * Seleção, destino, confirmação e envio do lote (SPEC-018, D7 e D9).
 *
 * `confirm` envia uma pessoa por vez, e um segundo toque não envia de novo. Se a tela sair no meio, a transferência da vez termina no
 * servidor, as seguintes não começam e nenhum estado é atualizado.
 *
 * @param {string} originPropertyId
 * @param {object} context contexto do serviço de usuários; memorizado.
 */
export default function useCollaboratorTransfer(originPropertyId, context) {
  const [state, dispatch] = useReducer(collaboratorTransferReducer, INITIAL_TRANSFER_STATE);
  const runner = useMemo(
    () => createTransferBatchRunner((userId, input) => transferUser(userId, input, context)),
    [context],
  );
  const isMounted = useRef(false);
  const sendingRunner = useRef(null);
  const sentSelection = useRef(null);

  useEffect(() => {
    isMounted.current = true;

    return () => {
      isMounted.current = false;
      sendingRunner.current?.stop();
    };
  }, []);

  const { step, selected, destination } = state;

  async function confirm() {
    // O segundo toque pode chegar com a etapa da confirmação ainda na tela. Cada
    // seleção é enviada uma vez só: a volta à lista sempre cria outra.
    if (step !== TRANSFER_STEP.CONFIRM || sentSelection.current === selected) return;

    const batch = { originPropertyId, destination, items: selected };
    sentSelection.current = selected;
    sendingRunner.current = runner;
    dispatch({ type: "start", batch });

    const results = await runner.run(batch, (progress) => {
      if (isMounted.current) dispatch({ type: "progress", results: progress });
    });

    sendingRunner.current = null;
    if (isMounted.current && results) dispatch({ type: "finish", results });
  }

  return {
    ...state,
    toggle: useCallback((collaborator) => dispatch({ type: "toggle", collaborator }), []),
    openDestination: useCallback(() => dispatch({ type: "openDestination" }), []),
    chooseDestination: useCallback(
      ({ id, name }) => dispatch({ type: "chooseDestination", destination: { id, name } }),
      [],
    ),
    askConfirmation: useCallback(() => dispatch({ type: "askConfirmation" }), []),
    cancelConfirmation: useCallback(() => dispatch({ type: "cancelConfirmation" }), []),
    backToList: useCallback(() => dispatch({ type: "backToList" }), []),
    confirm,
  };
}
