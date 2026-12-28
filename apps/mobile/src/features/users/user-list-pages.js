// Carregamento acumulado da lista de usuários (SPEC-015, research D8; USR 15.01
// e 15.05): a regra das páginas é a da lista de propriedades, também de 10 em
// 10; aqui ficam só os textos de usuários.

import {
  PROPERTY_LIST_PAGE_SIZE,
  formatLoadMoreLabel,
  hasMoreProperties,
  mergePropertyPages,
} from "@/features/properties/property-list-pages";

export const USER_LIST_PAGE_SIZE = PROPERTY_LIST_PAGE_SIZE;

/** Junta as páginas carregadas, sem repetir usuários. */
export const mergeUserPages = mergePropertyPages;

/** Há página seguinte enquanto a última carregada não é a última do contrato. */
export const hasMoreUsers = hasMoreProperties;

/** "Mostrar mais N": os que a próxima página traz, até 10. */
export { formatLoadMoreLabel };

/** Total acima da lista: "122 usuários". */
export function formatUserTotal(totalItems) {
  return `${totalItems} ${totalItems === 1 ? "usuário" : "usuários"}`;
}

/**
 * Contagem acumulada: "Mostrando 10 de 122 usuários". O plural fica também com
 * um só, como no USR 15.09.
 */
export function formatLoadedUsers(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} usuários`;
}
