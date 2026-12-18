import { msUntilAccessExpires } from "./file-preview-model";

// Máximo de arquivos por chamada do contrato (`getFileReadUrls`).
export const READ_URLS_BATCH = 100;
// Antecedência com que a URL é pedida de novo, para a foto não sumir na troca.
export const READ_URL_RENEW_MARGIN_MS = 60 * 1000;

/**
 * URLs de leitura dos arquivos de uma lista, só em memória (ADR-049 e ADR-015).
 *
 * Cada página nova da lista gera uma chamada, só com os arquivos que ela trouxe.
 * Perto do fim da validade, a URL é pedida de novo; sem resposta, ela sai em
 * `expiresAt`. Um arquivo que o servidor não devolve, como a foto sem vínculo
 * vigente, fica sem URL e não é pedido outra vez.
 *
 * @param {{ request: (fileIds: string[]) => Promise<{ fileId: string, url: string,
 *   expiresAt: string }[]>, onChange: (urls: Record<string, string>) => void }} options
 */
export function createFileReadUrls({ request, onChange }) {
  const entries = new Map();
  const pending = new Set();
  const refused = new Set();
  let ids = [];
  let timeoutId = null;
  let isDisposed = false;

  function publish() {
    onChange(
      Object.fromEntries(
        ids.filter((id) => entries.has(id)).map((id) => [id, entries.get(id).url]),
      ),
    );
  }

  function schedule() {
    clearTimeout(timeoutId);
    const now = Date.now();
    let next = Infinity;
    for (const id of ids) {
      const entry = entries.get(id);
      if (!entry) continue;
      const renewAt = entry.expiresAt - READ_URL_RENEW_MARGIN_MS;
      next = Math.min(next, renewAt > now ? renewAt : entry.expiresAt);
    }
    if (Number.isFinite(next)) timeoutId = setTimeout(renew, Math.max(0, next - now));
  }

  function renew() {
    const now = Date.now();
    const due = ids.filter(
      (id) => entries.has(id) && entries.get(id).expiresAt - now <= READ_URL_RENEW_MARGIN_MS,
    );
    const expired = due.filter((id) => entries.get(id).expiresAt <= now);
    expired.forEach((id) => entries.delete(id));
    if (expired.length > 0) publish();
    load(due);
    schedule();
  }

  async function loadBatch(batch) {
    batch.forEach((id) => pending.add(id));
    try {
      const items = await request(batch);
      const now = Date.now();
      const received = new Set();
      for (const { fileId, url, expiresAt } of items) {
        received.add(fileId);
        const validity = msUntilAccessExpires(expiresAt, now);
        if (validity > 0) entries.set(fileId, { url, expiresAt: now + validity });
      }
      batch.filter((id) => !received.has(id)).forEach((id) => refused.add(id));
    } catch {
      // Sem resposta, a lista segue com as iniciais (ADR-049).
    } finally {
      batch.forEach((id) => pending.delete(id));
    }
    if (isDisposed) return;
    publish();
    schedule();
  }

  function load(wanted) {
    const missing = wanted.filter((id) => !pending.has(id) && !refused.has(id));
    for (let start = 0; start < missing.length; start += READ_URLS_BATCH) {
      loadBatch(missing.slice(start, start + READ_URLS_BATCH));
    }
  }

  return {
    setIds(nextIds) {
      ids = [...new Set(nextIds)];
      for (const id of [...entries.keys()]) if (!ids.includes(id)) entries.delete(id);
      publish();
      load(ids.filter((id) => !entries.has(id)));
      schedule();
    },
    dispose() {
      isDisposed = true;
      clearTimeout(timeoutId);
      entries.clear();
    },
  };
}
