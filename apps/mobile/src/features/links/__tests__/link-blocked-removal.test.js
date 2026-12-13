// Textos das retiradas bloqueadas de Vínculos (VINC 08.20 e 08.41; D8 e D16 da
// pesquisa da SPEC-008; TASK-DOC-066). Os convites pendentes não impedem a
// retirada: ficam fora das linhas e só aparecem na nota fixa do pop-up.
import {
  describeBlockedJobTitles,
  describeBlockedRemoval,
  typeSectorsErrorMessage,
} from "../link-blocked-removal";

function property(id, name, linkedUsersCount, pendingInvitationsCount = 0) {
  return { id, name, linkedUsersCount, effects: { pendingInvitationsCount } };
}

describe("describeBlockedRemoval (VINC 08.20)", () => {
  it("cita o setor e traz uma linha por propriedade com as pessoas ativas", () => {
    expect(
      describeBlockedRemoval({
        sectors: [
          {
            id: "s-gov",
            name: "Governança",
            properties: [
              property("p1", "Hotel Centro — Curitiba", 3, 1),
              property("p2", "Hotel Batel — Curitiba", 1),
            ],
          },
        ],
        effects: { pendingInvitationsCount: 4 },
      }),
    ).toEqual({
      title: "Não é possível retirar o setor",
      description:
        "Governança tem pessoas ativas nestas propriedades. Transfira as pessoas antes de retirar o setor. Nada foi alterado.",
      items: [
        { key: "p1", title: "Hotel Centro — Curitiba", detail: "3 pessoas" },
        { key: "p2", title: "Hotel Batel — Curitiba", detail: "1 pessoa" },
      ],
      more: null,
    });
  });

  it("mostra só as 3 primeiras propriedades e resume as demais", () => {
    const properties = Array.from({ length: 20 }, (_, index) =>
      property(`p${index}`, `Hotel ${index + 1}`, 4),
    );
    const blocked = describeBlockedRemoval({ sectors: [{ id: "s", name: "Recepção", properties }] });

    expect(blocked.items.map((item) => item.title)).toEqual(["Hotel 1", "Hotel 2", "Hotel 3"]);
    expect(blocked.more).toBe("E mais 17 propriedades.");
    expect(
      describeBlockedRemoval({
        sectors: [{ id: "s", name: "Recepção", properties: properties.slice(0, 4) }],
      }).more,
    ).toBe("E mais 1 propriedade.");
  });

  it("concorda com mais de um setor e soma a propriedade repetida", () => {
    const blocked = describeBlockedRemoval({
      sectors: [
        { id: "a", name: "Recepção", properties: [property("p1", "Sede X", 2)] },
        { id: "b", name: "Copa", properties: [property("p1", "Sede X", 3, 1)] },
      ],
    });

    expect(blocked.title).toBe("Não é possível retirar os setores");
    expect(blocked.description).toMatch(/^Recepção e Copa têm pessoas ativas/);
    expect(blocked.items).toEqual([{ key: "p1", title: "Sede X", detail: "5 pessoas" }]);
  });

  it("não lista propriedade sem pessoas ativas e aceita a recusa sem detalhes", () => {
    const properties = [property("p1", "Sede X", 2), property("p2", "Sede Y", 0, 4)];

    expect(
      describeBlockedRemoval({ sectors: [{ id: "s", name: "Recepção", properties }] }).items,
    ).toEqual([{ key: "p1", title: "Sede X", detail: "2 pessoas" }]);
    expect(describeBlockedRemoval(undefined)).toMatchObject({ items: [], more: null });
  });
});

describe("typeSectorsErrorMessage", () => {
  it("usa os textos da seção 4.5 das Mensagens", () => {
    expect(typeSectorsErrorMessage({ status: 400, code: "VALIDATION_ERROR" })).toMatch(
      /^Um dos setores selecionados não existe mais/,
    );
    expect(typeSectorsErrorMessage({ status: 403, code: "FORBIDDEN" })).toMatch(
      /^Você não tem permissão para um dos setores selecionados/,
    );
    expect(typeSectorsErrorMessage({ status: 500 })).toBe(
      "Não foi possível salvar os setores do tipo. Tente novamente em instantes.",
    );
  });
});

describe("describeBlockedJobTitles (VINC 08.41)", () => {
  it("traz uma linha por cargo com as pessoas ativas, com o nome do setor", () => {
    expect(
      describeBlockedJobTitles(
        { jobTitles: [{ id: "a", name: "Auxiliar Financeiro", linkedUsersCount: 4 }] },
        "Financeiro",
      ),
    ).toEqual({
      title: "Não é possível retirar o cargo",
      description:
        "Estes cargos têm pessoas ativas no setor Financeiro. Transfira as pessoas antes de retirar. Nada foi alterado.",
      items: [{ key: "a", title: "Auxiliar Financeiro", detail: "4 pessoas ativas" }],
      more: null,
    });
  });

  it("concorda com vários cargos", () => {
    const blocked = describeBlockedJobTitles({
      jobTitles: [
        { id: "a", name: "Recepcionista", linkedUsersCount: 1 },
        { id: "b", name: "Camareira", linkedUsersCount: 12 },
      ],
    });

    expect(blocked.title).toBe("Não é possível retirar os cargos");
    expect(blocked.description).toMatch(/^Estes cargos têm pessoas ativas neste setor\./);
    expect(blocked.items.map((item) => item.detail)).toEqual(["1 pessoa ativa", "12 pessoas ativas"]);
  });
});
