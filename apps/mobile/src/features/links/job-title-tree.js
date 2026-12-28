function byName(a, b) {
  return a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
}

/**
 * Linhas do bloco "Árvore de cargos" (VINC 08.50 e 08.53; D16 da pesquisa da
 * SPEC-008): os cargos acima, do topo para baixo, o próprio cargo ("Este
 * cargo") e os cargos logo abaixo dele, por nome. Montada com o
 * `parentJobTitleId` dos cargos que a tela já leu, sem leitura nova. A árvore
 * mostra a escolha em andamento: `parentId` é o cargo superior escolhido, e
 * não o gravado.
 *
 * @param {{ id: string, name: string, parentJobTitleId?: string | null }[]} jobTitles
 *   cargos conhecidos (os ativos e, se inativo, o cargo superior atual).
 * @param {{ id: string, name: string }} jobTitle o cargo da tela.
 * @param {string | null} parentId cargo superior escolhido; `null` deixa o
 *   cargo no topo.
 * @returns {{ id: string, name: string, depth: number, isCurrent: boolean }[]}
 */
export function buildJobTitleTree(jobTitles = [], jobTitle, parentId) {
  if (!jobTitle) return [];

  const byId = new Map(jobTitles.map((item) => [item.id, item]));
  const ancestors = [];
  // O conjunto evita laço infinito se a árvore lida tiver ciclo.
  const visited = new Set([jobTitle.id]);
  let currentId = parentId ?? null;

  while (currentId && !visited.has(currentId) && byId.has(currentId)) {
    const ancestor = byId.get(currentId);
    visited.add(currentId);
    ancestors.unshift(ancestor);
    currentId = ancestor.parentJobTitleId ?? null;
  }

  const children = jobTitles
    .filter((item) => item.parentJobTitleId === jobTitle.id && item.id !== jobTitle.id)
    .sort(byName);

  return [
    ...ancestors.map((item, index) => ({
      id: item.id,
      name: item.name,
      depth: index,
      isCurrent: false,
    })),
    { id: jobTitle.id, name: jobTitle.name, depth: ancestors.length, isCurrent: true },
    ...children.map((item) => ({
      id: item.id,
      name: item.name,
      depth: ancestors.length + 1,
      isCurrent: false,
    })),
  ];
}
