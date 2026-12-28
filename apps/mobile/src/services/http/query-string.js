/**
 * `?a=1&b=2`, sem os parâmetros vazios; `""` quando não sobra nenhum. A lista
 * repete o nome a cada valor (`?status=todo&status=done`), como os parâmetros
 * `explode: true` do contrato.
 */
export function toQueryString(params) {
  const isPresent = (value) => value !== undefined && value !== null && value !== "";
  const query = Object.entries(params)
    .flatMap(([key, value]) =>
      (Array.isArray(value) ? value : [value]).filter(isPresent).map((item) => [key, item]),
    )
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join("&");

  return query ? `?${query}` : "";
}
