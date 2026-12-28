// Regras do lote de transferências (SPEC-018, T009), sem tela.
import {
  BATCH_CONCLUSION,
  TRANSFER_STATUS,
  concludeBatch,
  nextLinkedTotal,
  selectionAfterBatch,
  toBatchTransferInput,
  toggleCollaborator,
} from "../collaborator-transfer-model";
import { TRANSFER_REASON } from "../collaborator-transfer-reasons";

function linkedUser(id, overrides = {}) {
  return {
    id,
    name: `Pessoa ${id}`,
    email: `${id}@redeandrade.com.br`,
    sector: { id: "sector-recepcao", name: "Recepção" },
    jobTitle: { id: "job-title-recepcionista", name: "Recepcionista" },
    ...overrides,
  };
}

describe("seleção", () => {
  it("guarda, por id, o nome, o setor e o cargo mostrados, sem o e-mail", () => {
    expect(toggleCollaborator([], linkedUser("u1"))).toEqual([
      {
        id: "u1",
        name: "Pessoa u1",
        sectorId: "sector-recepcao",
        sectorName: "Recepção",
        jobTitleId: "job-title-recepcionista",
        jobTitleName: "Recepcionista",
      },
    ]);
  });

  it("continua ao marcar pessoas de outra página ou de outra busca, na ordem da escolha", () => {
    const fromFirstPage = toggleCollaborator([], linkedUser("u9"));
    const fromSecondPage = toggleCollaborator(fromFirstPage, linkedUser("u2"));
    const fromSearch = toggleCollaborator(fromSecondPage, linkedUser("u5"));

    expect(fromSearch.map(({ id }) => id)).toEqual(["u9", "u2", "u5"]);
    // O mesmo colaborador, vindo de outra consulta, é desmarcado, e não repetido.
    expect(toggleCollaborator(fromSearch, linkedUser("u2")).map(({ id }) => id)).toEqual(["u9", "u5"]);
  });

  it("aceita quem não tem nome nem cargo", () => {
    const [item] = toggleCollaborator([], linkedUser("u1", { name: undefined, jobTitle: undefined }));

    expect(item).toMatchObject({ id: "u1", name: undefined, jobTitleId: undefined });
  });

  it("\"M\" é o total da consulta sem busca; a busca não o altera", () => {
    expect(nextLinkedTotal(null, { search: "", totalItems: 12 })).toBe(12);
    expect(nextLinkedTotal(12, { search: "ana", totalItems: 2 })).toBe(12);
    expect(nextLinkedTotal(12, { search: "", totalItems: 11 })).toBe(11);
  });
});

describe("corpo da transferência", () => {
  it("leva o setor e o cargo do colaborador e o vínculo da origem, sem perfis nem principal", () => {
    const [item] = toggleCollaborator([], linkedUser("u1"));

    expect(toBatchTransferInput("property-4", "property-5", item)).toEqual({
      propertyId: "property-5",
      sectorId: "sector-recepcao",
      jobTitleId: "job-title-recepcionista",
      expectedLink: {
        propertyId: "property-4",
        sectorId: "sector-recepcao",
        jobTitleId: "job-title-recepcionista",
      },
    });
  });
});

describe("conclusão do lote", () => {
  const { TRANSFERRED, REFUSED, NOT_PROCESSED, PENDING } = TRANSFER_STATUS;

  it.each([
    [[TRANSFERRED, TRANSFERRED], BATCH_CONCLUSION.COMPLETED],
    [[TRANSFERRED, REFUSED], BATCH_CONCLUSION.PARTIAL],
    [[REFUSED, REFUSED], BATCH_CONCLUSION.REFUSED],
    [[TRANSFERRED, NOT_PROCESSED], BATCH_CONCLUSION.INTERRUPTED],
    [[TRANSFERRED, REFUSED, NOT_PROCESSED], BATCH_CONCLUSION.INTERRUPTED],
    [[NOT_PROCESSED, NOT_PROCESSED], BATCH_CONCLUSION.INTERRUPTED],
    // Sem resultado, nada pode ser afirmado.
    [[TRANSFERRED, PENDING], BATCH_CONCLUSION.INTERRUPTED],
  ])("%j é %s", (statuses, conclusion) => {
    expect(concludeBatch(statuses.map((status, index) => ({ id: `u${index}`, status })))).toBe(conclusion);
  });
});

describe("seleção depois do lote", () => {
  it("tira os transferidos e quem pode não estar mais na propriedade", () => {
    const items = ["ok", "setor", "mudou", "inativo", "sem-resposta", "nao-enviado"].map((id) => ({ id }));
    const results = [
      { id: "ok", status: TRANSFER_STATUS.TRANSFERRED },
      { id: "setor", status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.SECTOR_MISSING },
      { id: "mudou", status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.LINK_CHANGED },
      { id: "inativo", status: TRANSFER_STATUS.REFUSED, reason: TRANSFER_REASON.NOT_AVAILABLE },
      { id: "sem-resposta", status: TRANSFER_STATUS.NOT_PROCESSED, unanswered: true },
      { id: "nao-enviado", status: TRANSFER_STATUS.NOT_PROCESSED },
    ];

    expect(selectionAfterBatch(items, results).map(({ id }) => id)).toEqual(["setor", "nao-enviado"]);
  });
});
