import {
  JOB_TITLE_MISSING,
  TRANSFER_STATUS,
  toBatchTransferInput,
} from "./collaborator-transfer-model";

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

function failureOf(error) {
  return { status: error?.status, code: error?.code, details: error?.details };
}

/**
 * Executor de um lote por vez.
 *
 * - `run(lote, onProgress)`: `{ originPropertyId, destination, items }`.
 *   `onProgress` recebe os resultados a cada colaborador. Devolve os resultados,
 *   ou `null` quando já há um lote em andamento, sem enviar nada.
 * - `stop()`: não começa o próximo colaborador; o da vez termina. Os que faltam
 *   ficam não processados.
 *
 * Resultado: `{ id, status, warnings?, reason?, error?, unanswered? }`.
 *
 * @param {(userId: string, input: object) => Promise<{ warnings?: object[] }>} transfer
 */
export function createTransferBatchRunner(transfer) {
  let isRunning = false;
  let isStopped = false;

  async function transferItem(batch, item) {
    if (!item.jobTitleId) {
      return { result: { status: TRANSFER_STATUS.REFUSED, reason: JOB_TITLE_MISSING } };
    }

    try {
      const response = await transfer(
        item.id,
        toBatchTransferInput(batch.originPropertyId, batch.destination.id, item),
      );

      return {
        result: { status: TRANSFER_STATUS.TRANSFERRED, warnings: response?.warnings ?? [] },
      };
    } catch (error) {
      if (REFUSAL_STATUSES.includes(error?.status)) {
        return { result: { status: TRANSFER_STATUS.REFUSED, error: failureOf(error) } };
      }

      return {
        result: {
          status: TRANSFER_STATUS.NOT_PROCESSED,
          error: failureOf(error),
          unanswered: isUnanswered(error),
        },
        interrupts: true,
      };
    }
  }

  async function run(batch, onProgress = () => {}) {
    if (isRunning) return null;
    isRunning = true;
    isStopped = false;

    let results = batch.items.map(({ id }) => ({ id, status: TRANSFER_STATUS.PENDING }));

    try {
      for (const [index, item] of batch.items.entries()) {
        if (isStopped) break;

        const { result, interrupts } = await transferItem(batch, item);
        results = results.map((current, position) =>
          position === index ? { id: item.id, ...result } : current,
        );
        onProgress(results);
        if (interrupts) break;
      }
    } finally {
      isRunning = false;
    }

    return results.map((result) =>
      result.status === TRANSFER_STATUS.PENDING
        ? { id: result.id, status: TRANSFER_STATUS.NOT_PROCESSED }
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
