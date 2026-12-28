// Contas da equipe nos testes do Painel da equipe (SPEC-038), das fixtures do Chat e dos
// usuários: `gestor@sura.test` responde por quatro setores da property-4 e pela Recepção
// da property-8, e `gestor-setor@sura.test`, por um setor só.
const { MOCK_CHAT_ACCOUNT_IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { buildInitialUsers } = require("@/services/mocks/fixtures/users-fixtures");
const { ROLES } = require("@/services/permissions/roles");

const users = new Map(buildInitialUsers().map((user) => [user.id, user]));
const employee = (id) => Object.freeze({ id, roles: [ROLES.EMPLOYEE], name: users.get(id).name });

const MANAGER = Object.freeze({ id: MOCK_CHAT_ACCOUNT_IDS.manager, roles: [ROLES.MANAGER] });
const SECTOR_MANAGER = Object.freeze({
  id: MOCK_CHAT_ACCOUNT_IDS.sectorManager,
  roles: [ROLES.MANAGER],
});
// Da property-4, a do gestor: Recepção, Governança e Copa.
const CARLOS = employee("user-2");
const FERNANDA = employee("user-3");
// Da Recepção da property-8, onde o gestor não atribui.
const BEATRIZ = employee("user-7");

const linkOf = (person) => users.get(person.id).officialLink;

/** `YYYY-MM-DD` de hoje mais `offset` dias, pela data do aparelho. */
function day(offset) {
  const date = new Date();
  date.setDate(date.getDate() + offset);
  const pad = (number) => String(number).padStart(2, "0");

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

module.exports = { BEATRIZ, CARLOS, day, FERNANDA, linkOf, MANAGER, SECTOR_MANAGER };
