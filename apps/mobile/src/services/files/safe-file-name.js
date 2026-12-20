const FALLBACK_FILE_NAME = "arquivo";

/**
 * Nome vindo do servidor reduzido ao último segmento, sem separadores de pasta
 * nem caracteres que o sistema de arquivos recusa.
 */
export function safeFileName(fileName) {
  const lastSegment = String(fileName ?? "").split(/[\\/]/).pop() ?? "";
  const cleaned = lastSegment
    .replace(/[\u0000-\u001f<>:"|?*]/g, "")
    .replace(/^\.+/, "")
    .trim();

  return cleaned || FALLBACK_FILE_NAME;
}
