// Equipe simulada de um setor dentro de uma propriedade (frames PROP 05 e 05.1).
// O contrato ainda não tem essas operações (pendência da seção 5.7 da
// especificação de UX/UI de Estrutura Organizacional); os dados são gerados de
// forma determinística a partir do setor e da propriedade.

const PEOPLE = Object.freeze([
  "Julio Souza",
  "Camila Ferreira",
  "Lucas Pereira",
  "Mariana Ribeiro",
  "Thiago Santos",
  "Bianca Volpato",
  "Paulo Mendes",
  "Renata Lopes",
  "Felipe Araújo",
  "Larissa Costa",
  "Gustavo Lima",
  "Aline Duarte",
]);

const LEVELS = Object.freeze(["Sênior", "Pleno", "Júnior", "Auxiliar", "Analista"]);

function hashOf(text) {
  return [...text].reduce((hash, char) => (hash * 31 + char.charCodeAt(0)) % 9973, 7);
}

/** Pessoas do setor na propriedade: a primeira é a gerente do setor. */
export function buildSectorTeam(propertyId, sector, size) {
  const offset = hashOf(`${propertyId}:${sector.id}`) % PEOPLE.length;

  return Array.from({ length: Math.min(size, PEOPLE.length) }, (_, index) => {
    const name = PEOPLE[(offset + index) % PEOPLE.length];
    const jobTitle =
      index === 0
        ? `Gerente ${sector.name}`
        : `${LEVELS[(offset + index) % LEVELS.length]} ${sector.name}`;

    return Object.freeze({
      id: `user-${(offset + index) % PEOPLE.length}-${sector.id}`,
      name,
      jobTitle,
    });
  });
}
