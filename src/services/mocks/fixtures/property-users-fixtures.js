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

/** Numero estavel de 0 a 999999 a partir do texto, para derivar dados fixos. */
function stableNumberOf(text) {
  let hash = 0;

  for (const char of text) {
    hash = (hash * 31 + char.charCodeAt(0)) % 1000000;
  }

  return hash;
}

function cpfCheckDigit(digits) {
  const weightStart = digits.length + 1;
  const sum = digits.reduce(
    (total, digit, index) => total + digit * (weightStart - index),
    0,
  );
  const rest = (sum * 10) % 11;

  return rest === 10 ? 0 : rest;
}

/**
 * CPF ficticio, mas com digitos verificadores corretos: uma validacao de CPF
 * no formulario ou no backend nao pode recusar os dados de desenvolvimento.
 *
 * A base junta a propriedade (seis digitos) e a posicao da pessoa (tres), entao
 * nao se repete dentro de uma mesma propriedade.
 */
export function buildMockCpf(propertyId, ordinal) {
  const base = String(stableNumberOf(propertyId) * 1000 + (ordinal % 1000))
    .padStart(9, "0")
    .split("")
    .map(Number);
  const first = cpfCheckDigit(base);
  const second = cpfCheckDigit([...base, first]);
  const digits = [...base, first, second].join("");

  return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9)}`;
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
      cpf: buildMockCpf(property.id, ordinal),
      email: `${emailSlugOf(firstName)}.${emailSlugOf(lastName)}.${ordinal}@redeandrade.com.br`,
      sector: sectors[index % sectors.length],
    });
  });
}
