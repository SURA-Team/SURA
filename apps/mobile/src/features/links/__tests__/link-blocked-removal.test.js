// Textos das retiradas bloqueadas de Vínculos (VINC 12.1 e 12.2): seção 4.5 do
// Conteúdo e Mensagens — Estrutura Organizacional, seção 5.1 do Conteúdo e
// Mensagens — Vínculos, TASK-DOC-066 e DEC-033 q4 (SPEC-008, D8). Os convites
// pendentes não impedem a retirada e só aparecem no complemento.
import {
  collaboratorsFilterOf,
  describeBlockedJobTitles,
  describeBlockedRemoval,
  typeSectorsErrorMessage,
} from "../link-blocked-removal";

function property(id, name, linkedUsersCount, pendingInvitationsCount = 0) {
  return { id, name, linkedUsersCount, effects: { pendingInvitationsCount } };
}

describe("describeBlockedRemoval (VINC 12.1)", () => {
  it("cita o setor e lista as propriedades com os usuários ativos, sem convites como impedimento", () => {
    const text = describeBlockedRemoval(
      {
        sectors: [
          {
            id: "s-rec",
            name: "Recepção",
            properties: [
              property("p1", "Rede Andrade Manaus", 12, 1),
              property("p2", "Rede Andrade Belém", 1),
            ],
          },
        ],
        effects: { pendingInvitationsCount: 0 },
      },
      "Hotéis",
    );

    expect(text).toBe(
      "Recepção tem usuários ativos em propriedades do tipo Hotéis. Transfira ou inative esses usuários antes de remover o setor do tipo.\n\n" +
        "Propriedades que impediram a retirada: Rede Andrade Manaus (12 usuários ativos) e Rede Andrade Belém (1 usuário ativo).",
    );
    expect(text).not.toMatch(/convite/);
  });

  it("acrescenta o complemento dos convites só com `details.effects` maior que zero, no singular e no plural", () => {
    const sectors = [{ id: "s", name: "Recepção", properties: [property("p1", "Sede X", 2)] }];

    expect(describeBlockedRemoval({ sectors, effects: { pendingInvitationsCount: 0 } }, "Hotéis")).not.toMatch(
      /convite/,
    );
    expect(describeBlockedRemoval({ sectors, effects: { pendingInvitationsCount: 1 } }, "Hotéis")).toMatch(
      /\n\nAo remover o setor do tipo, 1 convite pendente será cancelado\.$/,
    );

    const plural = describeBlockedRemoval({ sectors, effects: { pendingInvitationsCount: 3 } }, "Hotéis");
    expect(plural).toMatch(
      /\n\nAo remover o setor do tipo, 3 convites pendentes nas propriedades do tipo Hotéis serão cancelados\.$/,
    );
    // DEC-033 q4: sem o aviso a quem enviou, até a SPEC-028.
    expect(plural).not.toMatch(/avisad/);
  });

  it("nomeia só as 3 primeiras propriedades e resume as demais", () => {
    const properties = Array.from({ length: 20 }, (_, index) =>
      property(`p${index}`, `Hotel ${index + 1}`, 4),
    );
    const text = describeBlockedRemoval({ sectors: [{ id: "s", name: "Recepção", properties }] }, "Hotéis");

    expect(text).toMatch(
      /Propriedades que impediram a retirada: Hotel 1 \(4 usuários ativos\), Hotel 2 \(4 usuários ativos\), Hotel 3 \(4 usuários ativos\) e mais 17 propriedades\.$/,
    );
  });

  it("concorda com mais de um setor e soma a propriedade repetida", () => {
    const text = describeBlockedRemoval(
      {
        sectors: [
          { id: "a", name: "Recepção", properties: [property("p1", "Sede X", 2)] },
          { id: "b", name: "Copa", properties: [property("p1", "Sede X", 3, 1)] },
        ],
      },
      "Sede",
    );

    expect(text).toContain("Recepção e Copa têm usuários ativos");
    expect(text).toContain("Sede X (5 usuários ativos)");
  });

  it("não lista propriedade sem usuários ativos", () => {
    const text = describeBlockedRemoval(
      {
        sectors: [
          { id: "s", name: "Recepção", properties: [property("p1", "Sede X", 2), property("p2", "Sede Y", 0, 4)] },
        ],
      },
      "Sede",
    );

    expect(text).toContain("Propriedades que impediram a retirada: Sede X (2 usuários ativos).");
    expect(text).not.toContain("Sede Y");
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
    expect(typeSectorsErrorMessage({ status: 503, code: "SERVICE_UNAVAILABLE" })).toBe(
      "Não foi possível salvar os setores do tipo. Tente novamente em instantes.",
    );
  });
});

describe("describeBlockedJobTitles (VINC 12.2)", () => {
  function jobTitle(id, name, linkedUsersCount, pendingInvitationsCount = 0) {
    return { id, name, linkedUsersCount, effects: { pendingInvitationsCount } };
  }

  it("nomeia o cargo bloqueado, sem convites como impedimento", () => {
    expect(
      describeBlockedJobTitles({
        jobTitles: [jobTitle("c", "Concierge", 4)],
        effects: { pendingInvitationsCount: 0 },
      }),
    ).toEqual({
      title: "Não é possível retirar o cargo",
      description:
        "Concierge tem 4 ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.",
    });
    expect(describeBlockedJobTitles({ jobTitles: [jobTitle("r", "Recepcionista", 1)] }).description).toMatch(
      /^Recepcionista tem 1 ocupante neste setor\./,
    );
  });

  it("lista os cargos quando há vários, com os ocupantes", () => {
    const { title, description } = describeBlockedJobTitles({
      jobTitles: [jobTitle("a", "Recepcionista", 1, 1), jobTitle("b", "Camareira", 12)],
    });

    expect(title).toBe("Não é possível retirar os cargos");
    expect(description).toBe(
      "Alguns cargos têm ocupantes neste setor. Transfira os ocupantes antes de retirar. Nenhuma alteração foi feita.\n\n" +
        "Recepcionista: 1 ocupante\nCamareira: 12 ocupantes",
    );
  });

  it("acrescenta o complemento dos convites só com `details.effects` maior que zero", () => {
    const jobTitles = [jobTitle("c", "Concierge", 4)];

    expect(
      describeBlockedJobTitles({ jobTitles, effects: { pendingInvitationsCount: 1 } }).description,
    ).toMatch(/\n\nAo retirar, 1 convite pendente será cancelado\.$/);
    const plural = describeBlockedJobTitles({ jobTitles, effects: { pendingInvitationsCount: 3 } });
    expect(plural.description).toMatch(
      /\n\nAo retirar, 3 convites pendentes para os cargos retirados neste setor serão cancelados\.$/,
    );
    expect(plural.description).not.toMatch(/avisad/);
  });
});

describe("collaboratorsFilterOf (DOC-066 b6 a b8)", () => {
  it("filtra pelo primeiro setor ou pelo primeiro cargo bloqueado", () => {
    expect(collaboratorsFilterOf({ sectors: [{ id: "s1" }, { id: "s2" }] })).toEqual({ sectorId: "s1" });
    expect(collaboratorsFilterOf({ jobTitles: [{ id: "j1" }, { id: "j2" }] })).toEqual({ jobTitleId: "j1" });
    expect(collaboratorsFilterOf({})).toBeNull();
    expect(collaboratorsFilterOf(undefined)).toBeNull();
  });
});
