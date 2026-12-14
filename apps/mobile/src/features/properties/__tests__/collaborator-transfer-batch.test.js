// Execução do lote em sequência (SPEC-018, T010; pesquisa D7), sem tela.
import { createTransferBatchRunner } from "../collaborator-transfer-batch";
import { JOB_TITLE_MISSING, TRANSFER_STATUS } from "../collaborator-transfer-model";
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
    [400, "VALIDATION_ERROR"],
    [403, "FORBIDDEN"],
    [404, "USER_NOT_FOUND"],
    [409, "USER_LINK_CHANGED"],
  ])("uma recusa (%i %s) não para os demais", async (status, code) => {
    const transfer = jest
      .fn()
      .mockRejectedValueOnce(refusal(status, code))
      .mockResolvedValue({ warnings: [] });

    const results = await createTransferBatchRunner(transfer).run(batchOf(item("a"), item("b")));

    expect(idsOf(transfer)).toEqual(["a", "b"]);
    expect(results[0]).toMatchObject({ status: TRANSFER_STATUS.REFUSED, error: { status, code } });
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
    expect(results[0]).toEqual({ id: "a", status: TRANSFER_STATUS.REFUSED, reason: JOB_TITLE_MISSING });
  });

  it.each([
    ["sem conexão", 0, true],
    ["serviço indisponível", 503, true],
    ["limite de requisições", 429, false],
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
    expect(results[1]).toMatchObject({ status: TRANSFER_STATUS.NOT_PROCESSED, unanswered });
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
