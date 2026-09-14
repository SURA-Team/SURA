// Usuarios vinculados a cada propriedade.
//
// A fixture de propriedades so guarda quantos colaboradores cada uma tem. A
// inativacao precisa de pessoas de verdade para listar, mover e inativar, entao
// elas sao geradas aqui a partir dessa contagem: o mesmo indice sempre produz a
// mesma pessoa, e a quantidade bate com `collaboratorsCount`.

const FIRST_NAMES = Object.freeze([
  "Adriana",
  "Beatriz",
  "Carlos",
  "Daniela",
  "Eduardo",
  "Fernanda",
  "Gabriel",
  "Isabela",
  "João",
  "Larissa",
  "Marcelo",
  "Natália",
  "Otávio",
  "Patrícia",
  "Rafael",
  "Sabrina",
  "Tiago",
  "Vanessa",
]);

const LAST_NAMES = Object.freeze([
  "Almeida",
  "Barbosa",
  "Cardoso",
  "Duarte",
  "Esteves",
  "Figueiredo",
  "Gonçalves",
  "Lacerda",
  "Moreira",
  "Nogueira",
  "Pereira",
  "Queiroz",
  "Ribeiro",
  "Teixeira",
]);

function emailSlugOf(value) {
  return value
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase();
}

/**
 * Usuarios vinculados de uma propriedade, na quantidade que ela declara.
 *
 * Os identificadores levam o id da propriedade de origem, e continuam os mesmos
 * se a pessoa for movida: e o que permite reconhecer alguem depois da mudanca.
 */
export function buildLinkedUsers(property) {
  const count = Math.max(0, Math.trunc(property.collaboratorsCount ?? 0));
  const sectors = property.sectors?.length ? property.sectors : ["Geral"];

  return Array.from({ length: count }, (_, index) => {
    const firstName = FIRST_NAMES[index % FIRST_NAMES.length];
    // Passo diferente do primeiro nome, para nao repetir sempre o mesmo par.
    const lastName = LAST_NAMES[(index * 5) % LAST_NAMES.length];
    const ordinal = index + 1;

    return Object.freeze({
      id: `${property.id}-user-${ordinal}`,
      name: `${firstName} ${lastName}`,
      email: `${emailSlugOf(firstName)}.${emailSlugOf(lastName)}.${ordinal}@redeandrade.com.br`,
      sector: sectors[index % sectors.length],
    });
  });
}
