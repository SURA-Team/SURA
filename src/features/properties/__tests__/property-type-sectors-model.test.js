// Regras de tela dos setores do tipo de propriedade (seção 5.6 da especificação
// de UX/UI e seção 4.5 das Mensagens; ADR-017; TASK-ORG-006 e TASK-ORG-012).
import {
  buildSectorChoices,
  describeBlockedRemoval,
  describeTypeSectorChanges,
  formatAvailableCount,
  formatSelectionCounter,
  isSameSelection,
  typeSectorsErrorMessage,
} from "../property-type-sectors-model";
import {
  sectorRemovalBlockedDialog,
  typeSectorsConflictDialog,
  typeSectorsReachDialog,
} from "../property-dialogs";

describe("buildSectorChoices", () => {
  it("junta os ativos aos que já estão no tipo, sem repetir, por nome", () => {
    const choices = buildSectorChoices({
      available: [
        { id: "s-rec", name: "Recepção", status: "active" },
        { id: "s-copa", name: "Copa", status: "active" },
      ],
      current: [
        { id: "s-rec", name: "Recepção" },
        { id: "s-mkt", name: "Marketing" },
      ],
    });

    expect(choices).toEqual([
      { id: "s-copa", name: "Copa" },
      { id: "s-mkt", name: "Marketing" },
      { id: "s-rec", name: "Recepção" },
    ]);
  });
});

describe("contadores", () => {
  it("segue os frames: selecionados e disponíveis", () => {
    expect(formatSelectionCounter(0, 21)).toBe("0 de 21 selecionados");
    expect(formatSelectionCounter(1, 21)).toBe("1 de 21 selecionado");
    expect(formatAvailableCount(21)).toBe("21 setores disponíveis");
    expect(formatAvailableCount(1)).toBe("1 setor disponível");
  });
});

describe("isSameSelection", () => {
  it("compara como conjunto", () => {
    expect(isSameSelection(["a", "b"], ["b", "a"])).toBe(true);
    expect(isSameSelection(["a"], ["a", "b"])).toBe(false);
  });
});

describe("describeBlockedRemoval", () => {
  it("cita o setor e lista as propriedades com as contagens de `details`", () => {
    const text = describeBlockedRemoval(
      {
        sectors: [
          {
            id: "s-rec",
            name: "Recepção",
            properties: [
              { id: "p1", name: "Rede Andrade Manaus", linkedUsersCount: 12, pendingInvitationsCount: 1 },
              { id: "p2", name: "Rede Andrade Belém", linkedUsersCount: 1, pendingInvitationsCount: 0 },
            ],
          },
        ],
      },
      "Hotel",
    );

    expect(text).toBe(
      "Recepção tem usuários ativos ou convites pendentes em propriedades do tipo Hotel. Resolva esses vínculos antes de remover o setor do tipo.\n\n" +
        "Propriedades que impediram a retirada: Rede Andrade Manaus (12 usuários ativos e 1 convite pendente) e Rede Andrade Belém (1 usuário ativo).",
    );
  });

  it("nomeia só as 3 primeiras propriedades e resume as demais", () => {
    const properties = Array.from({ length: 20 }, (_, index) => ({
      id: `p${index}`,
      name: `Hotel ${index + 1}`,
      linkedUsersCount: 4,
      pendingInvitationsCount: 0,
    }));
    const text = describeBlockedRemoval({ sectors: [{ id: "s", name: "Recepção", properties }] }, "Hotel");

    expect(text).toMatch(
      /Propriedades que impediram a retirada: Hotel 1 \(4 usuários ativos\), Hotel 2 \(4 usuários ativos\), Hotel 3 \(4 usuários ativos\) e mais 17 propriedades\.$/,
    );
    expect(text).not.toContain("0 convites");
  });

  it("concorda com mais de um setor e soma a propriedade repetida", () => {
    const text = describeBlockedRemoval(
      {
        sectors: [
          { id: "a", name: "Recepção", properties: [{ id: "p1", name: "Sede X", linkedUsersCount: 2, pendingInvitationsCount: 0 }] },
          { id: "b", name: "Copa", properties: [{ id: "p1", name: "Sede X", linkedUsersCount: 3, pendingInvitationsCount: 1 }] },
        ],
      },
      "Sede",
    );

    expect(text).toContain("Recepção e Copa têm usuários ativos");
    expect(text).toContain("Sede X (5 usuários ativos e 1 convite pendente)");
  });
});

describe("describeTypeSectorChanges", () => {
  it("diz o que a outra pessoa incluiu e retirou", () => {
    expect(
      describeTypeSectorChanges(
        [{ id: "a", name: "Recepção" }, { id: "b", name: "Copa" }],
        [{ id: "a", name: "Recepção" }, { id: "c", name: "Qualidade" }],
      ),
    ).toBe("Setores incluídos: Qualidade; retirados: Copa. A tela já mostra a lista atual.");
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

describe("pop-ups", () => {
  it("avisa o alcance antes de salvar (PROP 06.1)", () => {
    const onApply = jest.fn();
    const dialog = typeSectorsReachDialog("Hotel", onApply);

    expect(dialog.title).toBe("Alterar o tipo Hotel?");
    expect(dialog.description).toBe(
      "Os setores marcados valem para todas as propriedades do tipo Hotel. Setores desmarcados deixam de ser oferecidos nelas.",
    );
    expect(dialog.primaryAction).toMatchObject({ label: "Aplicar a todas", closeOnPress: false });
    expect(dialog.secondaryAction.label).toBe("Cancelar");
  });

  it("troca o sujeito do conflito pela lista de setores do tipo", () => {
    expect(typeSectorsConflictDialog({ onShowChanges: () => {} }).description).toBe(
      "Outra pessoa atualizou a lista de setores deste tipo enquanto você editava. Suas alterações não foram salvas e nada foi sobrescrito.",
    );
  });

  it("bloqueia a retirada com \"Entendi\" (PROP 06.2)", () => {
    expect(sectorRemovalBlockedDialog("x")).toMatchObject({
      title: "Não é possível remover",
      primaryAction: { label: "Entendi" },
    });
  });
});
