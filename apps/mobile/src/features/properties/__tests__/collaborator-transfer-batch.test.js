// Execução do lote em sequência (SPEC-018, T010, T028 e T034; pesquisa D7), sem
// tela.
import { createTransferBatchRunner } from "../collaborator-transfer-batch";
import { TRANSFER_STATUS, resultsToRetry, toggleCollaborator } from "../collaborator-transfer-model";
import { TRANSFER_REASON } from "../collaborator-transfer-reasons";
import { ApiRequestError } from "@/services/http/errors";

function item(id, overrides = {}) {
  return { id, name: id, sectorId: "s1", jobTitleId: "j1", ...overrides };
}

function batchOf(...items) {
  return {
    originPropertyId: "origem",
    destination: { id: "destino", name: "Destino" },
    items,
  };
}

function refusal(status, code) {
  return new ApiRequestError("Recusado", { status, code });
}

/** `transferUser` controlado: cada chamada espera `answer(id)`. */
function deferredTransfer() {
  const pending = new Map();
  const transfer = jest.fn(
    (id) => new Promise((resolve, reject) => pending.set(id, { resolve, reject })),
  );

  return {
    transfer,
    async answer(id, error) {
      const { resolve, reject } = pending.get(id);
      if (error) reject(error);
      else resolve({ user: { id }, warnings: [] });
      // Deixa o executor chegar à próxima chamada.
      await new Promise((done) => setTimeout(done, 0));
    },
  };
}

function idsOf(transfer) {
  return transfer.mock.calls.map(([id]) => id);
}

describe("execução do lote", () => {
  it("faz uma chamada por vez, na ordem da seleção, com o andamento", async () => {
    const { transfer, answer } = deferredTransfer();
    const onProgress = jest.fn();
    const running = createTransferBatchRunner(transfer).run(
      batchOf(item("c"), item("a"), item("b")),
      onProgress,
    );

    expect(idsOf(transfer)).toEqual(["c"]);
    await answer("c");
    expect(idsOf(transfer)).toEqual(["c", "a"]);
    expect(onProgress).toHaveBeenLastCalledWith([
      { id: "c", status: TRANSFER_STATUS.TRANSFERRED, warnings: [] },
      { id: "a", status: TRANSFER_STATUS.PENDING },
      { id: "b", status: TRANSFER_STATUS.PENDING },
    ]);
    await answer("a");
    await answer("b");

    const results = await running;
    expect(results.map(({ status }) => status)).toEqual(Array(3).fill(TRANSFER_STATUS.TRANSFERRED));
    expect(transfer.mock.calls[0]).toEqual([
      "c",
      {
        propertyId: "destino",
        sectorId: "s1",
        jobTitleId: "j1",
        expectedLink: { propertyId: "origem", sectorId: "s1", jobTitleId: "j1" },
      },
    ]);
  });

  it("guarda os avisos de quem foi transferido", async () => {
    const warnings = [{ code: "PROPERTY_MANAGERS_LIMIT_REACHED" }];
    const runner = createTransferBatchRunner(jest.fn().mockResolvedValue({ warnings }));

    expect(await runner.run(batchOf(item("a")))).toEqual([
      { id: "a", status: TRANSFER_STATUS.TRANSFERRED, warnings },
    ]);
  });

  it.each([
    [400, "VALIDATION_ERROR", TRANSFER_REASON.GENERIC],
    // Sem alcance sobre o colaborador (cenário 2.1).
    [403, "FORBIDDEN", TRANSFER_REASON.OUT_OF_REACH],
    [404, "USER_NOT_FOUND", TRANSFER_REASON.NOT_AVAILABLE],
    // No primeiro envio, outra pessoa o transferiu antes (cenário 2.2).
    [409, "TRANSFER_SAME_DESTINATION", TRANSFER_REASON.ALREADY_THERE],
    [409, "USER_LINK_CHANGED", TRANSFER_REASON.LINK_CHANGED],
    [409, "USER_INVALID_STATE", TRANSFER_REASON.LINK_CHANGED],
    [409, "USER_ALREADY_INACTIVE", TRANSFER_REASON.NOT_AVAILABLE],
  ])("uma recusa (%i %s) não para os demais", async (status, code, reason) => {
    const transfer = jest
      .fn()
      .mockRejectedValueOnce(refusal(status, code))
      .mockResolvedValue({ warnings: [] });

    const results = await createTransferBatchRunner(transfer).run(batchOf(item("a"), item("b")));

    expect(idsOf(transfer)).toEqual(["a", "b"]);
    expect(results[0]).toEqual({ id: "a", status: TRANSFER_STATUS.REFUSED, reason });
    expect(results[1].status).toBe(TRANSFER_STATUS.TRANSFERRED);
  });

  it("ignora um segundo início enquanto o primeiro não termina", async () => {
    const { transfer, answer } = deferredTransfer();
    const runner = createTransferBatchRunner(transfer);
    const first = runner.run(batchOf(item("a")));

    await expect(runner.run(batchOf(item("a")))).resolves.toBeNull();
    expect(transfer).toHaveBeenCalledTimes(1);

    await answer("a");
    await expect(first).resolves.toHaveLength(1);
  });

  it("recusa sem chamada quem não tem cargo, e segue", async () => {
    const transfer = jest.fn().mockResolvedValue({ warnings: [] });

    const results = await createTransferBatchRunner(transfer).run(
      batchOf(item("a", { jobTitleId: undefined }), item("b")),
    );

    expect(idsOf(transfer)).toEqual(["b"]);
    expect(results[0]).toEqual({ id: "a", status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.JOB_TITLE_MISSING });
  });

  it.each([
    ["sem conexão", 0, true],
    ["serviço indisponível", 503, true],
    ["limite de requisições", 429, undefined],
  ])("uma falha (%s) para o lote, sem dar ninguém por transferido", async (_, status, unanswered) => {
    const transfer = jest
      .fn()
      .mockResolvedValueOnce({ warnings: [] })
      .mockRejectedValueOnce(refusal(status, "FALHA"));

    const results = await createTransferBatchRunner(transfer).run(
      batchOf(item("a"), item("b"), item("c")),
    );

    expect(idsOf(transfer)).toEqual(["a", "b"]);
    expect(results[0].status).toBe(TRANSFER_STATUS.TRANSFERRED);
    expect(results[1]).toEqual({
      id: "b",
      status: TRANSFER_STATUS.NOT_PROCESSED,
      failure: { status, code: "FALHA" },
      unanswered,
    });
    expect(results[2]).toEqual({ id: "c", status: TRANSFER_STATUS.NOT_PROCESSED });
  });

  it("`stop` não começa o próximo, e o da vez termina", async () => {
    const { transfer, answer } = deferredTransfer();
    const runner = createTransferBatchRunner(transfer);
    const running = runner.run(batchOf(item("a"), item("b")));

    runner.stop();
    await answer("a");

    expect((await running).map(({ status }) => status)).toEqual([
      TRANSFER_STATUS.TRANSFERRED,
      TRANSFER_STATUS.NOT_PROCESSED,
    ]);
    expect(idsOf(transfer)).toEqual(["a"]);
  });
});

// Cenário 2.3: quem aceita a situação é o servidor. `LinkedUser` não a traz, e o
// lote não a filtra, se ela vier.
it.each(["active", "blocked", "registration_pending"])(
  "o colaborador em situação %s é enviado e transferido",
  async (status) => {
    const transfer = jest.fn().mockResolvedValue({ warnings: [] });
    const [selected] = toggleCollaborator([], {
      id: "a",
      status,
      sector: { id: "s1", name: "Recepção" },
      jobTitle: { id: "j1", name: "Recepcionista" },
    });

    const results = await createTransferBatchRunner(transfer).run(batchOf(selected));

    expect(idsOf(transfer)).toEqual(["a"]);
    expect(results[0].status).toBe(TRANSFER_STATUS.TRANSFERRED);
  },
);

describe("nova tentativa (D7)", () => {
  const SAME_DESTINATION = refusal(409, "TRANSFER_SAME_DESTINATION");

  /** O primeiro envio, com as respostas dadas, e a nova tentativa. */
  async function retryAfter(batch, first, second) {
    const transfer = jest.fn();
    for (const answer of [...first, ...second]) {
      if (answer instanceof Error) transfer.mockRejectedValueOnce(answer);
      else transfer.mockResolvedValueOnce({ warnings: [] });
    }
    const runner = createTransferBatchRunner(transfer);
    const firstResults = await runner.run(batch);
    transfer.mock.calls.length = 0;
    const onProgress = jest.fn();
    const results = await runner.run(batch, onProgress, resultsToRetry(firstResults));

    return { transfer, results, onProgress };
  }

  it("envia só os recusados e os não processados, e mantém os transferidos", async () => {
    const { transfer, results } = await retryAfter(
      batchOf(item("ok"), item("recusado"), item("sem-resposta"), item("nao-enviado")),
      ["ok", refusal(403, "FORBIDDEN"), refusal(0, "NETWORK_ERROR")],
      ["ok", "ok", "ok"],
    );

    expect(idsOf(transfer)).toEqual(["recusado", "nao-enviado", "sem-resposta"]);
    expect(results.map(({ id, status }) => [id, status])).toEqual(
      ["ok", "recusado", "sem-resposta", "nao-enviado"].map((id) => [id, TRANSFER_STATUS.TRANSFERRED]),
    );
  });

  it("quem ficou sem resposta e já está no destino conta como transferido", async () => {
    const { results } = await retryAfter(
      batchOf(item("sem-resposta"), item("nao-enviado")),
      [refusal(503, "SERVICE_UNAVAILABLE")],
      // O segundo nunca foi enviado: se já está lá, outra pessoa o transferiu.
      [SAME_DESTINATION, SAME_DESTINATION],
    );

    expect(results).toEqual([
      { id: "sem-resposta", status: TRANSFER_STATUS.TRANSFERRED, warnings: [] },
      { id: "nao-enviado", status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.ALREADY_THERE },
    ]);
  });

  it("quem parou o lote vai por último, e não barra os outros de novo", async () => {
    const { transfer, results } = await retryAfter(
      batchOf(item("falha-sempre"), item("b"), item("c")),
      [refusal(503, "SERVICE_UNAVAILABLE")],
      ["ok", "ok", refusal(503, "SERVICE_UNAVAILABLE")],
    );

    expect(idsOf(transfer)).toEqual(["b", "c", "falha-sempre"]);
    expect(results.map(({ status }) => status)).toEqual([
      TRANSFER_STATUS.NOT_PROCESSED,
      TRANSFER_STATUS.TRANSFERRED,
      TRANSFER_STATUS.TRANSFERRED,
    ]);
  });

  it("se a tentativa sem resposta ainda termina no servidor, ninguém é dado por recusado", async () => {
    const batch = batchOf(item("sem-resposta"), item("b"));
    const { results } = await retryAfter(
      batch,
      [refusal(0, "REQUEST_TIMEOUT")],
      ["ok", refusal(409, "USER_INVALID_STATE")],
    );
    expect(results[0]).toEqual({
      id: "sem-resposta",
      status: TRANSFER_STATUS.NOT_PROCESSED,
      unanswered: true,
      stillFinishing: true,
    });

    const transfer = jest.fn().mockRejectedValue(SAME_DESTINATION);
    const confirmed = await createTransferBatchRunner(transfer).run(
      batch,
      () => {},
      resultsToRetry(results),
    );
    expect(idsOf(transfer)).toEqual(["sem-resposta"]);
    expect(confirmed[0].status).toBe(TRANSFER_STATUS.TRANSFERRED);
  });

  it("a segunda resposta igual seguida vira recusa, e não fica sem motivo", async () => {
    const batch = batchOf(item("sem-resposta"));
    const { results } = await retryAfter(
      batch,
      [refusal(0, "REQUEST_TIMEOUT")],
      [refusal(409, "USER_INVALID_STATE")],
    );
    expect(results[0].status).toBe(TRANSFER_STATUS.NOT_PROCESSED);

    const transfer = jest.fn().mockRejectedValue(refusal(409, "USER_INVALID_STATE"));
    const again = await createTransferBatchRunner(transfer).run(
      batch,
      () => {},
      resultsToRetry(results),
    );

    expect(again[0]).toEqual({
      id: "sem-resposta",
      status: TRANSFER_STATUS.REFUSED,
      reason: TRANSFER_REASON.LINK_CHANGED,
    });
  });

  it("a marca de sem resposta continua se a nova tentativa também para", async () => {
    const { results } = await retryAfter(
      batchOf(item("recusado"), item("sem-resposta")),
      [refusal(403, "FORBIDDEN"), refusal(0, "NETWORK_ERROR")],
      [refusal(429, "RATE_LIMITED")],
    );

    expect(results).toEqual([
      { id: "recusado", status: TRANSFER_STATUS.NOT_PROCESSED, failure: { status: 429, code: "RATE_LIMITED" } },
      { id: "sem-resposta", status: TRANSFER_STATUS.NOT_PROCESSED, unanswered: true },
    ]);
  });

  it("nada é repetido sem o pedido de nova tentativa", async () => {
    const transfer = jest.fn().mockRejectedValue(refusal(0, "NETWORK_ERROR"));
    await createTransferBatchRunner(transfer).run(batchOf(item("a"), item("b")));
    await new Promise((done) => setTimeout(done, 20));

    expect(idsOf(transfer)).toEqual(["a"]);
  });
});
