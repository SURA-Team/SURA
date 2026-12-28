// Parte comum dos scripts do Suricato: as chaves e o envio.
// Usado por suricato-sync.mjs (importação) e suricato-pr.mjs (aviso de pull request).

import { createHash } from "node:crypto";
import path from "node:path";
import { pathToFileURL } from "node:url";

export const REPO = process.env.GITHUB_REPOSITORY || "SURA-Team/SURA";
/** O que vale é o que está na dev: os scripts leem o checkout dela, e os links apontam para ela. */
export const BRANCH = "dev";
/** As specs 001 a 041 ficam no formato antigo, sem partes, e fora do envio. */
export const FIRST_SPEC = 42;

/* ---------- Chaves ---------- */
// As mesmas regras de src/lib/github-keys.ts do Suricato, mais AJUSTE-000. O prefixo é sempre
// explícito: ADR-065 e DEC-127 não são tarefas.

const TASK_ID = /\btask-([a-z]+(?:-[a-z]+)*)-(\d+)/gi;
// O número da parte não tem zero à esquerda: "docs/SPEC-015-016-adrs" cita a spec 015, e não uma parte.
const SPEC_ID = /\bspec-(\d+)(?:-([1-9]\d?))?\b/gi;
const AJUSTE_ID = /(?<![\w-])ajuste-(\d+)\b/gi;
/** Só estes prefixos ligam uma branch a uma tarefa, como no Suricato. */
const BRANCH_PREFIX = /^(feat|fix|docs|chore)\//i;

/** Chaves citadas em um texto, em maiúsculas e sem repetição. */
export function keysIn(text) {
  const s = String(text ?? "");
  return [
    ...new Set([
      ...[...s.matchAll(TASK_ID)].map((m) => `TASK-${m[1]}-${m[2]}`.toUpperCase()),
      ...[...s.matchAll(SPEC_ID)].map((m) => (m[2] ? `SPEC-${m[1]}-${m[2]}` : `SPEC-${m[1]}`)),
      ...[...s.matchAll(AJUSTE_ID)].map((m) => `AJUSTE-${m[1]}`),
    ]),
  ];
}

/** Chaves de um pull request: só as do título e as da branch. */
export function prKeys(pr) {
  const branch = String(pr.head?.ref ?? "");
  return [...new Set([...keysIn(pr.title), ...(BRANCH_PREFIX.test(branch) ? keysIn(branch) : [])])];
}

/** SPEC-042-4 → { spec: "SPEC-042", number: "042", part: 4 }; null quando não é parte de spec. */
export function parsePart(key) {
  const m = String(key).match(/^SPEC-(\d{3,})-([1-9]\d?)$/);
  return m ? { spec: `SPEC-${m[1]}`, number: m[1], part: Number(m[2]) } : null;
}

export const isSyncedSpec = (number) => Number(number) >= FIRST_SPEC;

/**
 * Acrescenta o sha, que cobre tudo o que é enviado, e não só o arquivo: renomear a Task ou mudar
 * a conversão também precisa chegar ao Suricato.
 */
export const withSha = (item) => ({ ...item, sha: createHash("sha1").update(JSON.stringify(item)).digest("hex") });

/* ---------- Partes que toda spec tem ---------- */

/** Partes 1 e 2, enquanto não há tasks.md. A 2 nasce bloqueada pela 1. */
export function firstParts(spec, url) {
  const text = "As outras partes entram quando o <code>tasks.md</code> chegar à <code>dev</code>.";
  return [
    { key: `${spec}-1`, parent: spec, url, title: `${spec}-1 — Especificação`, html: `<p><strong>Quem:</strong> PO</p>\n`, blockers: [] },
    {
      key: `${spec}-2`,
      parent: spec,
      url,
      title: `${spec}-2 — Plano, contrato e tarefas`,
      html: `<p><strong>Quem:</strong> Tech Lead</p>\n<p>${text}</p>\n`,
      blockers: [`${spec}-1`],
    },
  ].map(withSha);
}

/* ---------- Envio ---------- */

export const warn = (message) => console.log(`::warning::${message}`);

/** Sem o segredo (PR de fork, por exemplo), avisa e devolve false: não é falha. */
export function canSend() {
  if (process.env.DRY_RUN || process.env.SURICATO_SYNC_KEY) return true;
  warn("O segredo SURICATO_SYNC_KEY não está disponível; nada foi enviado ao Suricato.");
  return false;
}

/** Resposta de um Suricato vazio, para o DRY_RUN mostrar também a criação da spec. */
function dryRun(fn, params) {
  console.log(`DRY_RUN: ${fn} não foi enviado:\n${JSON.stringify(params, null, 2)}`);
  const sent = new Set((params._items ?? []).map((i) => i.key));
  return { parents_not_found: (params._items ?? []).filter((i) => i.parent && !sent.has(i.parent)).map((i) => i.key) };
}

/** Chama uma função do Suricato. A chave só entra no corpo do pedido, nunca no log. */
export async function send(fn, params) {
  if (process.env.DRY_RUN) return dryRun(fn, params);
  const { SURICATO_URL, SURICATO_PUBLISHABLE_KEY, SURICATO_SYNC_KEY } = process.env;
  const res = await fetch(`${SURICATO_URL}/rest/v1/rpc/${fn}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: SURICATO_PUBLISHABLE_KEY,
      Authorization: `Bearer ${SURICATO_PUBLISHABLE_KEY}`,
    },
    body: JSON.stringify({ _repo: REPO, _key: SURICATO_SYNC_KEY, ...params }),
  });
  const body = (await res.text()).replaceAll(SURICATO_SYNC_KEY, "***");
  if (!res.ok) throw new Error(`O Suricato recusou ${fn} (${res.status}): ${body}`);
  // O pedido já foi aceito: uma resposta em formato inesperado vira aviso, não falha do job.
  try {
    return JSON.parse(body) ?? {};
  } catch {
    warn(`O Suricato aceitou ${fn}, mas respondeu em formato inesperado: ${body}`);
    return {};
  }
}

const list = (label, keys) => keys?.length && warn(`${label}: ${keys.join(", ")}.`);

export function logImport(r) {
  const n = (v) => v ?? "?";
  console.log(`Suricato: ${n(r.created)} novas, ${n(r.updated)} atualizadas, ${n(r.unchanged)} sem mudança, de ${n(r.total)}.`);
  list("Partes sem a spec no Suricato (parents_not_found)", r.parents_not_found);
  list("Dependências que não existem no Suricato (blockers_not_found)", r.blockers_not_found);
}

export function logPr(r) {
  const n = (v) => v ?? "?";
  console.log(`Suricato: ${n(r.linked)} vinculadas, ${n(r.moved)} movidas, ${n(r.closed)} concluídas.`);
  list("Chaves que não existem no Suricato (not_found)", r.not_found);
}

/** Roda main() só quando o arquivo é o programa, e não quando um teste o importa. */
export function runAsProgram(url, main) {
  if (!process.argv[1] || pathToFileURL(path.resolve(process.argv[1])).href !== url) return;
  main().catch((e) => {
    console.error(`::error::${e.message}`);
    process.exitCode = 1;
  });
}
