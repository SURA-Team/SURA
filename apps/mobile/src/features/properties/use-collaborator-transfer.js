import { useCallback, useEffect, useMemo, useReducer, useRef } from "react";
import { transferUser } from "@/services/users/users-service";
import { createTransferBatchRunner } from "./collaborator-transfer-batch";
import {
  BATCH_CONCLUSION,
  concludeBatch,
  pendingResults,
  resultsToRetry,
  selectionAfterBatch,
  toggleCollaborator,
} from "./collaborator-transfer-model";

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
        results: pendingResults(action.batch.items),
      };
    // "Tentar novamente" (PROP 18.21 e 18.22): o mesmo lote, com os transferidos.
    case "retry":
      if (step !== TRANSFER_STEP.RESULT) return state;
      return { ...state, step: TRANSFER_STEP.SENDING, results: resultsToRetry(state.results) };
    // "Escolher outro destino" (PROP 18.23): as mesmas pessoas, sem destino. Só
    // com todos recusados: quem foi transferido não pode ir de novo.
    case "changeDestination":
      if (step !== TRANSFER_STEP.RESULT) return state;
      if (concludeBatch(state.results) !== BATCH_CONCLUSION.REFUSED) return state;
      return { ...state, step: TRANSFER_STEP.DESTINATION, destination: null };
    case "progress":
      if (step !== TRANSFER_STEP.SENDING) return state;
      return { ...state, results: action.results };
    case "finish":
      if (step !== TRANSFER_STEP.SENDING) return state;
      return { ...state, step: TRANSFER_STEP.RESULT, results: action.results };
    case "backToList":
      if (step !== TRANSFER_STEP.DESTINATION && step !== TRANSFER_STEP.RESULT) return state;
      // Ainda sem envio: a seleção e o destino continuam.
      if (!state.batch) return { ...state, step: TRANSFER_STEP.LIST };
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
 * `confirm` e `retry` enviam uma pessoa por vez, e um segundo toque não envia de
 * novo. Nada é repetido sem um toque. Se a tela sair no meio, a transferência da
 * vez termina no servidor, as seguintes não começam e nenhum estado é atualizado.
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
  // O que já virou envio: o destino escolhido ou o resultado da nova tentativa.
  const sent = useRef(new WeakSet());

  useEffect(() => {
    isMounted.current = true;

    return () => {
      isMounted.current = false;
      sendingRunner.current?.stop();
    };
  }, []);

  const { step, selected, destination, batch, results } = state;

  /**
   * `source` é enviado uma vez só: o segundo toque pode chegar com a tela antiga
   * ainda montada. Outro envio sempre traz uma escolha de destino ou um resultado
   * novos.
   */
  async function send(source, action, sentBatch, startingResults) {
    if (sent.current.has(source)) return;
    sent.current.add(source);
    sendingRunner.current = runner;
    dispatch(action);

    const finalResults = await runner.run(
      sentBatch,
      (progress) => {
        if (isMounted.current) dispatch({ type: "progress", results: progress });
      },
      startingResults,
    );

    sendingRunner.current = null;
    if (isMounted.current && finalResults) dispatch({ type: "finish", results: finalResults });
  }

  async function confirm() {
    if (step !== TRANSFER_STEP.CONFIRM) return;

    const newBatch = { originPropertyId, destination, items: selected };
    await send(destination, { type: "start", batch: newBatch }, newBatch);
  }

  async function retry() {
    if (step !== TRANSFER_STEP.RESULT) return;

    await send(results, { type: "retry" }, batch, resultsToRetry(results));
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
    changeDestination: useCallback(() => dispatch({ type: "changeDestination" }), []),
    confirm,
    retry,
  };
}
