// Avisa o Suricato sobre um pull request que cita Tasks.
//
// As Tasks são reconhecidas pelo identificador (TASK-ARQ-001, task-arq-001…) no título do PR,
// no nome da branch e nos arquivos de Task alterados. O Suricato guarda o link do PR na
// tarefa e, enquanto ele está aberto e pronto para revisão, move a tarefa para o status de
// revisão, mas só se todos os critérios de aceite da Task estiverem marcados. Os critérios
// são lidos do arquivo da Task como está no PR (quando o PR altera o arquivo) ou na main.
// Rascunho, merge e PR fechado só atualizam o link: a conclusão continua vindo do arquivo
// da Task na main (suricato-sync.mjs), depois do merge.
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml (evento pull_request)
// Teste local sem enviar nada: DRY_RUN=1 GITHUB_EVENT_PATH=evento.json node scripts/suricato-pr.mjs

import { readdir, readFile } from "node:fs/promises";
import path from "node:path";

const TASKS_DIR = "docs/09-tasks";
const REPO = process.env.GITHUB_REPOSITORY || "SURA-Team/docs-sura";
const API = process.env.GITHUB_API_URL || "https://api.github.com";
const DRY_RUN = !!process.env.DRY_RUN;
const TASK_ID = /\btask-([a-z]+(?:-[a-z]+)*)-(\d+)/gi;

/** Identificadores citados em um texto, no formato TASK-ARQ-001. */
function taskIds(text) {
  return [...String(text ?? "").matchAll(TASK_ID)].map((m) => `TASK-${m[1]}-${m[2]}`.toUpperCase());
}

/**
 * Critérios de aceite da Task: true quando a seção "Critérios de aceite" tem caixas de
 * seleção e todas estão marcadas; false quando falta marcar alguma ou não há nenhuma.
 */
function criteriaDone(markdown) {
  let inside = false;
  let checked = 0;
  let pending = 0;
  for (const line of String(markdown).split(/\r?\n/)) {
    if (/^##\s/.test(line)) {
      inside = /^##\s+crit[ée]rios de aceite/i.test(line);
      continue;
    }
    const box = inside && line.match(/^\s*[-*+]\s+\[([ xX])\]/);
    if (box) box[1] === " " ? pending++ : checked++;
  }
  return checked > 0 && pending === 0;
}

async function github(url, accept = "application/vnd.github+json") {
  const token = process.env.GITHUB_TOKEN;
  if (!token) return null;
  const res = await fetch(`${API}${url}`, { headers: { Authorization: `Bearer ${token}`, Accept: accept } });
  return res.ok ? res : null;
}

/** Arquivos de Task alterados no PR (caminhos), pela API do GitHub. */
async function changedFiles(number) {
  const files = [];
  for (let page = 1; page <= 10; page++) {
    const res = await github(`/repos/${REPO}/pulls/${number}/files?per_page=100&page=${page}`);
    if (!res) {
      console.log("::warning::Não foi possível listar os arquivos do PR; usando só o título e a branch.");
      break;
    }
    const batch = await res.json();
    files.push(...batch.filter((f) => f.status !== "removed").map((f) => f.filename));
    if (batch.length < 100) break;
  }
  return files.filter((f) => f.startsWith(`${TASKS_DIR}/`) && f.endsWith(".md"));
}

/** Arquivos de Task da main (checkout do workflow), por identificador. */
async function mainTaskFiles() {
  const byKey = new Map();
  try {
    for (const rel of await readdir(TASKS_DIR, { recursive: true })) {
      const key = taskIds(path.basename(rel))[0];
      if (key && rel.endsWith(".md")) byKey.set(key, path.join(TASKS_DIR, rel));
    }
  } catch {
    // Sem a pasta no checkout: os critérios contam como não marcados.
  }
  return byKey;
}

/** Critérios de aceite de cada Task, lidos do PR quando ele altera o arquivo, senão da main. */
async function criteriaByKey(keys, files, headSha) {
  const inPr = new Map(files.map((f) => [taskIds(path.basename(f))[0], f]));
  const onMain = await mainTaskFiles();
  const out = {};
  for (const key of keys) {
    let text = null;
    const prFile = inPr.get(key);
    if (prFile) {
      const res = await github(`/repos/${REPO}/contents/${encodeURI(prFile)}?ref=${headSha}`, "application/vnd.github.raw");
      text = res ? await res.text() : null;
    }
    if (text === null && onMain.has(key)) text = await readFile(onMain.get(key), "utf8");
    out[key] = text !== null && criteriaDone(text);
  }
  return out;
}

async function main() {
  const event = JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH, "utf8"));
  const pr = event.pull_request;
  if (!pr) throw new Error("Este script roda só no evento pull_request.");

  const state = pr.merged ? "merged" : pr.state === "closed" ? "closed" : pr.draft ? "draft" : "open";
  const files = await changedFiles(pr.number);
  const keys = [...new Set([...taskIds(pr.title), ...taskIds(pr.head?.ref), ...files.flatMap((f) => taskIds(path.basename(f)))])];

  console.log(`PR #${pr.number} (${state}): ${keys.length ? keys.join(", ") : "nenhuma Task citada"}`);
  if (!keys.length) return;

  const criteria = await criteriaByKey(keys, files, pr.head?.sha);
  for (const key of keys) console.log(`  ${key}: critérios de aceite ${criteria[key] ? "todos marcados" : "pendentes"}`);

  const payload = { url: pr.html_url, number: pr.number, title: pr.title, state };
  if (DRY_RUN) {
    console.log(JSON.stringify({ keys, criteria, pr: payload }, null, 2));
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
    body: JSON.stringify({ _repo: REPO, _key: SURICATO_SYNC_KEY, _keys: keys, _pr: payload, _criteria: criteria }),
  });
  const body = await res.text();
  if (!res.ok) throw new Error(`Suricato respondeu ${res.status}: ${body}`);
  const r = JSON.parse(body);
  console.log(`Suricato: ${r.linked} tarefa(s) vinculada(s), ${r.moved} movida(s) para revisão, ${r.closed ?? 0} concluída(s).`);
}

main().catch((e) => {
  console.error(`::error::${e.message}`);
  process.exit(1);
});
