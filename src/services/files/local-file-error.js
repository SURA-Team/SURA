import { ApiRequestError } from "../http/errors";

// Erro único da leitura do arquivo local, no Android, no iOS e na web
// (TASK-ARQ-007): a leitura que falha nunca chega ao `createFile` nem ao envio.
export function localFileReadError(cause) {
  return new ApiRequestError("Não foi possível ler o arquivo.", {
    status: 0,
    code: "FILE_READ_FAILED",
    ...(cause ? { cause } : {}),
  });
}
