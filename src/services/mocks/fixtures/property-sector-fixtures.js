// Equipe simulada de um setor dentro de uma propriedade (frames PROP 05, 05.1 e
// 05.2). O contrato ainda não tem essas operações (pendência da seção 5.7 da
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

/** Tipos de alteração do filtro do histórico (PROP 05.2). */
export const SECTOR_HISTORY_CHANGE_TYPES = Object.freeze([
  Object.freeze({ label: "Todos", value: "" }),
  Object.freeze({ label: "Responsável", value: "manager" }),
  Object.freeze({ label: "Colaboradores", value: "collaborator" }),
  Object.freeze({ label: "Cargos", value: "jobTitle" }),
  Object.freeze({ label: "Dados gerais", value: "general" }),
]);

/** Períodos do filtro do histórico, em dias. */
export const SECTOR_HISTORY_PERIODS = Object.freeze([
  Object.freeze({ label: "Últimos 7 dias", value: "7" }),
  Object.freeze({ label: "Últimos 30 dias", value: "30" }),
  Object.freeze({ label: "Últimos 90 dias", value: "90" }),
]);

/** Histórico inicial do setor na propriedade, relativo a `now`. */
export function buildSectorHistory(team, now = new Date()) {
  const daysAgo = (days, hour) => {
    const date = new Date(now);
    date.setUTCDate(date.getUTCDate() - days);
    date.setUTCHours(hour, 0, 0, 0);
    return date.toISOString();
  };
  const [first, second, third] = team;
  const actor = (index) => team[index % team.length]?.name ?? "Sistema";

  return [
    {
      occurredAt: daysAgo(0, 17),
      changeType: "manager",
      actorName: actor(1),
      title: `${actor(1)} alterou o responsável`,
      description: `${first?.name ?? "—"} → ${second?.name ?? "—"}`,
    },
    {
      occurredAt: daysAgo(0, 13),
      changeType: "collaborator",
      actorName: actor(0),
      title: `${actor(0)} adicionou um colaborador`,
      description: third?.name ?? "—",
    },
    {
      occurredAt: daysAgo(1, 19),
      changeType: "jobTitle",
      actorName: "Bianca Volpato",
      title: "Bianca Volpato criou um cargo",
      description: second?.jobTitle ?? "—",
    },
    {
      occurredAt: daysAgo(9, 12),
      changeType: "general",
      actorName: actor(0),
      title: `${actor(0)} editou os dados gerais`,
      description: "Centro de custo atualizado",
    },
    {
      occurredAt: daysAgo(10, 14),
      changeType: "collaborator",
      actorName: actor(1),
      title: `${actor(1)} removeu um vínculo`,
      description: "Paulo Mendes",
    },
    {
      occurredAt: daysAgo(60, 12),
      changeType: "general",
      actorName: "Ana Rocha",
      title: "Ana Rocha criou o setor",
      description: "Setor vinculado à propriedade",
    },
  ];
}
