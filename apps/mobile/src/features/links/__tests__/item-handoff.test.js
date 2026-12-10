// Passagem de itens entre cadastro, lista completa e seleção de Vínculos
// (SPEC-008, D6 revista pela DEC-045; seção 5 de
// contracts/regras-do-aplicativo.md).
import {
  HANDOFF_KINDS,
  getItemHandoffContext,
  handoffItem,
  offerItemHandoff,
  resetItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} from "../item-handoff";

const { SECTORS_TO_ADD, JOB_TITLES_TO_ADD, CREATED_SECTOR, CREATED_JOB_TITLE } = HANDOFF_KINDS;

afterEach(() => {
  resetItemHandoff();
});

describe("item-handoff", () => {
  it("entrega o valor a quem o esperava, uma única vez", () => {
    startItemHandoff(CREATED_SECTOR);

    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(true);
    expect(takeItemHandoff(CREATED_SECTOR)).toEqual({ id: "s-new", name: "Spa" });
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
  });

  it("ignora a oferta sem espera do mesmo tipo", () => {
    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();

    startItemHandoff(CREATED_JOB_TITLE);
    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
    expect(takeItemHandoff(CREATED_JOB_TITLE)).toBeNull();
  });

  it("encerra a espera ao voltar sem valor, como no cadastro cancelado", () => {
    startItemHandoff(CREATED_JOB_TITLE);

    expect(takeItemHandoff(CREATED_JOB_TITLE)).toBeNull();
    // Um cadastro concluído depois, por outro caminho, não marca nada.
    expect(offerItemHandoff(CREATED_JOB_TITLE, { id: "j-new", name: "Sommelier" })).toBe(false);
  });

  it("recomeça a espera a cada abertura", () => {
    startItemHandoff(CREATED_SECTOR);
    offerItemHandoff(CREATED_SECTOR, { id: "s-1", name: "Spa" });
    startItemHandoff(CREATED_SECTOR);

    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
  });

  it("guarda o contexto para a tela de destino até a espera acabar", () => {
    startItemHandoff(JOB_TITLES_TO_ADD, { lockedIds: ["j-1"], name: "Financeiro" });

    expect(getItemHandoffContext(JOB_TITLES_TO_ADD)).toEqual({
      lockedIds: ["j-1"],
      name: "Financeiro",
    });
    expect(getItemHandoffContext(SECTORS_TO_ADD)).toBeNull();

    takeItemHandoff(JOB_TITLES_TO_ADD);
    expect(getItemHandoffContext(JOB_TITLES_TO_ADD)).toBeNull();
  });

  it("mantém esperas de tipos diferentes abertas ao mesmo tempo", () => {
    // A seleção espera os setores escolhidos; a lista completa, o setor novo.
    startItemHandoff(SECTORS_TO_ADD, { lockedIds: ["s-1"] });
    startItemHandoff(CREATED_SECTOR);

    offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" });
    expect(takeItemHandoff(CREATED_SECTOR)).toEqual({ id: "s-new", name: "Spa" });
    expect(getItemHandoffContext(SECTORS_TO_ADD)).toEqual({ lockedIds: ["s-1"] });

    offerItemHandoff(SECTORS_TO_ADD, [{ id: "s-new", name: "Spa" }]);
    expect(takeItemHandoff(SECTORS_TO_ADD)).toEqual([{ id: "s-new", name: "Spa" }]);
  });

  it("leva só o id e o nome do item", () => {
    expect(handoffItem({ id: "s-1", name: "Spa", status: "active" })).toEqual({
      id: "s-1",
      name: "Spa",
    });
    expect(handoffItem(null)).toBeNull();
  });
});
