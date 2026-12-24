// Avisa o Suricato sobre um pull request que cita uma parte de spec, um ajuste ou uma Task.
//
// Partes (SPEC-042-4) e ajustes (AJUSTE-015) são reconhecidos no título e na branch. O Suricato
// decide o status: "Em andamento" com o PR aberto e "Concluído" com o merge. Quando o PR da
// especificação abre, a tarefa da spec e as partes 1 e 2 são criadas; as outras vêm do tasks.md,
// depois do merge do plano (suricato-sync.mjs). Só com SURICATO_PARTES=sim.
//
// As Tasks são reconhecidas pelo identificador (TASK-ARQ-001, task-arq-001…) no título do PR,
// no nome da branch e nos arquivos de Task alterados. O Suricato guarda o link do PR na
// tarefa e, enquanto ele está aberto e pronto para revisão, move a tarefa para o status de
// revisão, mas só se todos os critérios de aceite da Task estiverem marcados. Os critérios
// são lidos do arquivo da Task como está no PR (quando o PR altera o arquivo) ou na dev.
// Rascunho, merge e PR fechado só atualizam o link: a conclusão continua vindo do arquivo
// da Task na dev (suricato-sync.mjs), depois do merge.
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml (evento pull_request)
// Teste local sem enviar nada: DRY_RUN=1 GITHUB_EVENT_PATH=evento.json node scripts/suricato-pr.mjs

import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { COM_PARTES, REPO, chamar, tarefaDaSpec } from "./suricato-comum.mjs";

const TASKS_DIR = "docs/09-tasks";
const API = process.env.GITHUB_API_URL || "https://api.github.com";
const DRY_RUN = !!process.env.DRY_RUN;
const TASK_ID = /\btask-([a-z]+(?:-[a-z]+)*)-(\d+)/gi;
// O mesmo formato de CHAVE, em partes.py.
const SPEC_OU_AJUSTE = /\b(?:spec-\d{3,}(?:-\d{1,2}(?![0-9a-z]))?|ajuste-\d+)/gi;

/** Identificadores citados em um texto, no formato TASK-ARQ-001. */
function taskIds(text) {
  return [...String(text ?? "").matchAll(TASK_ID)].map((m) => `TASK-${m[1]}-${m[2]}`.toUpperCase());
}

/** Partes, specs e ajustes citados. A chave da spec sai quando a de uma parte dela aparece. */
function chavesDoProcesso(text) {
  const citadas = [...String(text ?? "").matchAll(SPEC_OU_AJUSTE)].map((m) => m[0].toUpperCase());
  return [...new Set(citadas)].filter((c) => !citadas.some((outra) => outra.startsWith(`${c}-`)));
}

/** A tarefa da spec e as partes 1 e 2, criadas quando o PR da especificação (parte) abre. */
async function tarefasDaEspecificacao(parte, pr, files) {
  const spec = parte.replace(/-1$/, "");
  const pasta = `specs/${spec.slice("SPEC-".length)}-`;
  const arquivo = files.find((f) => f.startsWith(pasta) && f.endsWith("/spec.md"));
  let nome = pr.title.replace(/^.*?SPEC-\d+(-\d+)?\s*[—–:-]?\s*/i, "").trim() || "Especificação";
  if (arquivo) {
    const res = await github(`/repos/${REPO}/contents/${encodeURI(arquivo)}?ref=${pr.head.sha}`, "application/vnd.github.raw");
    const titulo = res && (await res.text()).match(/^#[ \t]+(.+)$/m);
    if (titulo) nome = titulo[1].replace(/^[^:]*:/, "").trim();
  }
  // O arquivo ainda não está na dev: até o merge, o link da tarefa é o do PR.
  const comum = { path: arquivo ?? "specs", url: pr.html_url };
  const html = `<p>Especificação em andamento no PR #${pr.number}.</p>`;
  const espera = "<p>Começa quando a especificação entra na dev.</p>";
  return [
    tarefaDaSpec({ ...comum, key: spec, title: nome, html }),
    tarefaDaSpec({ ...comum, key: `${spec}-1`, parent: spec, title: "Especificação", html }),
    tarefaDaSpec({
      ...comum,
      key: `${spec}-2`,
      parent: spec,
      title: "Plano, contrato e tarefas",
      html: espera,
      blockers: [`${spec}-1`],
    }),
  ];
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

/** Arquivos alterados no PR (caminhos), pela API do GitHub. */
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
  return files;
}

/** Arquivos de Task da dev (checkout do workflow), por identificador. */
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

/** Critérios de aceite de cada Task, lidos do PR quando ele altera o arquivo, senão da dev. */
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
  const changed = await changedFiles(pr.number);
  const files = changed.filter((f) => f.startsWith(`${TASKS_DIR}/`) && f.endsWith(".md"));
  const tasks = [...new Set([...taskIds(pr.title), ...taskIds(pr.head?.ref), ...files.flatMap((f) => taskIds(path.basename(f)))])];
  const doProcesso = COM_PARTES ? chavesDoProcesso(`${pr.title} ${pr.head?.ref}`) : [];
  const keys = [...doProcesso, ...tasks];

  console.log(`PR #${pr.number} (${state}): ${keys.length ? keys.join(", ") : "nenhuma chave citada"}`);
  if (!keys.length) return;

  const especificacao = doProcesso.find((key) => /^SPEC-\d+-1$/.test(key));
  const novas = especificacao && state !== "closed" ? await tarefasDaEspecificacao(especificacao, pr, changed) : [];
  const criteria = await criteriaByKey(tasks, files, pr.head?.sha);
  for (const key of tasks) console.log(`  ${key}: critérios de aceite ${criteria[key] ? "todos marcados" : "pendentes"}`);

  const payload = { url: pr.html_url, number: pr.number, title: pr.title, state };
  if (DRY_RUN) {
    console.log(JSON.stringify({ keys, criteria, pr: payload, novas }, null, 2));
    return;
  }

  if (novas.length) await chamar("repo_import", { _items: novas });
  const r = await chamar("repo_pr", { _keys: keys, _pr: payload, _criteria: criteria });
  if (!r) return;
  console.log(`Suricato: ${r.linked} tarefa(s) vinculada(s), ${r.moved} movida(s), ${r.closed ?? 0} concluída(s).`);
  const semTarefa = r.not_found ?? [];
  if (semTarefa.length) console.log(`::warning::Sem tarefa no Suricato: ${semTarefa.join(", ")}.`);
}

main().catch((e) => {
  console.error(`::error::${e.message}`);
  process.exit(1);
});
