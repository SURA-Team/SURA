import { TRANSFER_STATUS, pendingResults, toBatchTransferInput } from "./collaborator-transfer-model";
import { TRANSFER_REASON, refusalReason } from "./collaborator-transfer-reasons";

// Execução do lote de transferências (SPEC-018, pesquisa D7), sem tela nem texto:
// uma chamada de `transferUser` por vez, na ordem da seleção.

// Respostas que recusam só o colaborador da vez: o lote segue. Qualquer outra
// falha (sem resposta, sessão, 429 ou 5xx) para o lote, porque as chamadas
// seguintes falhariam igual.
const REFUSAL_STATUSES = Object.freeze([400, 403, 404, 409]);

/** O servidor pode ter gravado a transferência sem a resposta chegar. */
function isUnanswered(error) {
  return !error?.status || error.status >= 500;
}

/**
 * O servidor ainda concluía a tentativa sem resposta quando a nova chegou: o
 * vínculo mudou entre a validação e a gravação da segunda.
 */
function isStillFinishing(error) {
  return error?.code === "USER_INVALID_STATE";
}

/** Os pendentes, na ordem da seleção. Quem parou o lote antes vai por último. */
function sendingOrder(results) {
  const pending = results.flatMap(({ status }, index) =>
    status === TRANSFER_STATUS.PENDING ? [index] : [],
  );

  return [
    ...pending.filter((index) => !results[index].stoppedBatch),
    ...pending.filter((index) => results[index].stoppedBatch),
  ];
}

/**
 * Executor de um lote por vez.
 *
 * - `run(lote, onProgress, startingResults)`: o lote é `{ originPropertyId,
 *   destination, items }`. `onProgress` recebe os resultados a cada colaborador.
 *   Só os pendentes de `startingResults` são enviados: no primeiro envio, todos;
 *   na nova tentativa, os de `resultsToRetry`. Devolve os resultados, ou `null`
 *   quando já há um lote em andamento, sem enviar nada.
 * - `stop()`: não começa o próximo colaborador; o da vez termina. Os que faltam
 *   ficam não processados.
 *
 * Resultado: `{ id, status, warnings?, reason?, failure?, unanswered?,
 * stillFinishing? }`, com `reason` (`TRANSFER_REASON`) no recusado, `failure`
 * (`{ status, code }`) em quem parou o lote, `unanswered` em quem ficou sem
 * resposta, agora ou antes, e `stillFinishing` em quem, sem resposta antes,
 * recebeu `USER_INVALID_STATE` na nova tentativa.
 *
 * @param {(userId: string, input: object) => Promise<{ warnings?: object[] }>} transfer
 */
export function createTransferBatchRunner(transfer) {
  let isRunning = false;
  let isStopped = false;

  async function transferItem(batch, item, { unanswered: wasUnanswered, stillFinishing } = {}) {
    // Sem cargo não há corpo válido: a recusa é daqui, sem chamada (D4).
    if (!item.jobTitleId) {
      return { status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.JOB_TITLE_MISSING };
    }

    try {
      const response = await transfer(
        item.id,
        toBatchTransferInput(batch.originPropertyId, batch.destination.id, item),
      );

      return { status: TRANSFER_STATUS.TRANSFERRED, warnings: response?.warnings ?? [] };
    } catch (error) {
      if (REFUSAL_STATUSES.includes(error?.status)) {
        const reason = refusalReason(error);
        // A tentativa sem resposta tinha sido gravada: ele foi transferido (D7).
        if (wasUnanswered && reason === TRANSFER_REASON.ALREADY_THERE) {
          return { status: TRANSFER_STATUS.TRANSFERRED, warnings: [] };
        }
        // Ainda não dá para saber: a próxima tentativa confirma. Na segunda resposta
        // igual seguida, o servidor já concluiu, e o vínculo é outro: vira recusa,
        // para a pessoa não ficar sempre sem motivo.
        if (wasUnanswered && isStillFinishing(error) && !stillFinishing) {
          return { status: TRANSFER_STATUS.NOT_PROCESSED, unanswered: true, stillFinishing: true };
        }

        return { status: TRANSFER_STATUS.REFUSED, reason };
      }

      return {
        status: TRANSFER_STATUS.NOT_PROCESSED,
        failure: { status: error?.status ?? 0, code: error?.code },
        ...(wasUnanswered || isUnanswered(error) ? { unanswered: true } : null),
      };
    }
  }

  async function run(batch, onProgress = () => {}, startingResults = pendingResults(batch.items)) {
    if (isRunning) return null;
    isRunning = true;
    isStopped = false;

    let results = startingResults;

    try {
      for (const index of sendingOrder(results)) {
        if (isStopped) break;
        const item = batch.items[index];

        const result = await transferItem(batch, item, results[index]);
        results = results.map((current, position) =>
          position === index ? { id: item.id, ...result } : current,
        );
        onProgress(results);
        if (result.failure) break;
      }
    } finally {
      isRunning = false;
    }

    return results.map(({ stoppedBatch, ...result }) =>
      result.status === TRANSFER_STATUS.PENDING
        ? { ...result, status: TRANSFER_STATUS.NOT_PROCESSED }
        : result,
    );
  }

  return {
    run,
    stop() {
      isStopped = true;
    },
  };
}
