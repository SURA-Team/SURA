// Avisa o Suricato sobre um pull request que cita Tasks.
//
// As Tasks são reconhecidas pelo identificador (TASK-ARQ-001, task-arq-001…) no título do PR,
// no nome da branch e nos arquivos de Task alterados. O Suricato guarda o link do PR na
// tarefa e, enquanto ele está aberto e pronto para revisão, move a tarefa para o status de
// revisão. Rascunho, merge e PR fechado só atualizam o link: a conclusão continua vindo do
// arquivo da Task na main (suricato-sync.mjs).
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml (evento pull_request)
// Teste local sem enviar nada: DRY_RUN=1 GITHUB_EVENT_PATH=evento.json node scripts/suricato-pr.mjs

import { readFile } from "node:fs/promises";

const REPO = process.env.GITHUB_REPOSITORY || "SURA-Team/docs-sura";
const DRY_RUN = !!process.env.DRY_RUN;
const TASK_ID = /\btask-([a-z]+(?:-[a-z]+)*)-(\d+)/gi;

/** Identificadores citados em um texto, no formato TASK-ARQ-001. */
function taskIds(text) {
  return [...String(text ?? "").matchAll(TASK_ID)].map((m) => `TASK-${m[1]}-${m[2]}`.toUpperCase());
}

/** Arquivos alterados no PR (só os nomes), pela API do GitHub. */
async function changedFiles(number) {
  const token = process.env.GITHUB_TOKEN;
  if (!token) return [];
  const api = process.env.GITHUB_API_URL || "https://api.github.com";
  const files = [];
  for (let page = 1; page <= 10; page++) {
    const res = await fetch(`${api}/repos/${REPO}/pulls/${number}/files?per_page=100&page=${page}`, {
      headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json" },
    });
    if (!res.ok) {
      console.log(`::warning::Não foi possível listar os arquivos do PR (${res.status}); usando só o título e a branch.`);
      break;
    }
    const batch = await res.json();
    files.push(...batch.map((f) => f.filename));
    if (batch.length < 100) break;
  }
  return files.filter((f) => f.startsWith("docs/09-tasks/"));
}

async function main() {
  const event = JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH, "utf8"));
  const pr = event.pull_request;
  if (!pr) throw new Error("Este script roda só no evento pull_request.");

  const state = pr.merged ? "merged" : pr.state === "closed" ? "closed" : pr.draft ? "draft" : "open";
  const files = await changedFiles(pr.number);
  const keys = [...new Set([...taskIds(pr.title), ...taskIds(pr.head?.ref), ...files.flatMap((f) => taskIds(f.split("/").pop()))])];

  console.log(`PR #${pr.number} (${state}): ${keys.length ? keys.join(", ") : "nenhuma Task citada"}`);
  if (!keys.length) return;

  const payload = { url: pr.html_url, number: pr.number, title: pr.title, state };
  if (DRY_RUN) {
    console.log(JSON.stringify({ keys, pr: payload }, null, 2));
    return;
  }

  const { SURICATO_URL, SURICATO_PUBLISHABLE_KEY, SURICATO_SYNC_KEY } = process.env;
  if (!SURICATO_SYNC_KEY) {
    console.log("::warning::O segredo SURICATO_SYNC_KEY não está disponível; nada foi enviado ao Suricato.");
    return;
  }
  const res = await fetch(`${SURICATO_URL}/rest/v1/rpc/repo_pr`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: SURICATO_PUBLISHABLE_KEY,
      Authorization: `Bearer ${SURICATO_PUBLISHABLE_KEY}`,
    },
    body: JSON.stringify({ _repo: REPO, _key: SURICATO_SYNC_KEY, _keys: keys, _pr: payload }),
  });
  const body = await res.text();
  if (!res.ok) throw new Error(`Suricato respondeu ${res.status}: ${body}`);
  const r = JSON.parse(body);
  console.log(`Suricato: ${r.linked} tarefa(s) vinculada(s), ${r.moved} movida(s) para revisão.`);
}

main().catch((e) => {
  console.error(`::error::${e.message}`);
  process.exit(1);
});
