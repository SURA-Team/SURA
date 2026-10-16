// Sincroniza as Tasks de docs/09-tasks com o Suricato.
//
// Lê cada arquivo task-*.md, extrai o bloco de propriedades, o título, as dependências
// ("Bloqueada por") e converte o corpo em HTML. Envia tudo para a função repo_import do
// Suricato, autenticada pela chave SURICATO_SYNC_KEY (segredo do repositório). O Suricato
// cria ou atualiza as tarefas e só altera as que mudaram.
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml
// Teste local sem enviar nada: DRY_RUN=1 node scripts/suricato-sync.mjs

import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { marked } from "marked";

const TASKS_DIR = "docs/09-tasks";
const REPO = process.env.GITHUB_REPOSITORY || "SURA-Team/docs-sura";
const BRANCH = process.env.GITHUB_REF_NAME || "main";
const DRY_RUN = !!process.env.DRY_RUN;

const AREAS = {
  backend: "Backend",
  frontend: "Frontend",
  infraestrutura: "Infraestrutura",
  "ux-ui": "UX/UI",
  documentacao: "Documentação",
  testes: "Testes",
};

const MODULES = {
  "autenticacao-e-acessos": "Autenticação e Acessos",
  "estrutura-organizacional": "Estrutura Organizacional",
  arquivos: "Arquivos",
  usuarios: "Usuários",
};

const titleCase = (slug) => slug.split("-").map((w) => (w.length > 2 ? w[0].toUpperCase() + w.slice(1) : w)).join(" ");

async function walk(dir) {
  const out = [];
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = path.posix.join(dir, e.name);
    if (e.isDirectory()) out.push(...(await walk(p)));
    else if (/^task-.*\.md$/i.test(e.name)) out.push(p);
  }
  return out;
}

/** Bloco de propriedades: só as chaves simples (chave: valor). */
function frontmatter(text) {
  const m = text.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?/);
  if (!m) return { props: {}, body: text };
  const props = {};
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([a-z_]+):\s*(.*)$/);
    if (kv && kv[2]) props[kv[1]] = kv[2].trim().replace(/^["']|["']$/g, "");
  }
  return { props, body: text.slice(m[0].length) };
}

/**
 * Identificadores do rótulo "Bloqueada por:" — tanto na própria linha do rótulo quanto nos
 * itens de lista logo abaixo. Só o rótulo no início da linha conta, para que frases como
 * "tentativa bloqueada por regra" nos critérios de aceite não virem dependência.
 */
function blockers(body, self) {
  const lines = body.split(/\r?\n/);
  const ids = new Set();
  const collect = (text) => {
    for (const id of text.match(/TASK-[A-Z]+-\d+/g) ?? []) if (id !== self) ids.add(id);
  };
  let on = false;
  for (const line of lines) {
    if (/^##\s/.test(line) && on) break;
    const head = line.match(/^\s*bloquead[ao] por:(.*)$/i);
    if (head) {
      on = true;
      collect(head[1]);
      continue;
    }
    if (!on) continue;
    if (!line.trim()) continue;
    if (!/^\s*[-*]\s/.test(line)) break;
    collect(line);
  }
  return [...ids];
}

/** Markdown → HTML compatível com o editor do Suricato; links relativos apontam para o GitHub. */
function toHtml(md, file) {
  const dir = path.posix.dirname(file);
  const renderer = new marked.Renderer();
  const link = renderer.link.bind(renderer);
  renderer.link = (token) => {
    const href = token.href ?? "";
    if (href && !/^(https?:|mailto:)/i.test(href)) {
      const [p, hash] = href.split("#");
      const target = p ? path.posix.normalize(path.posix.join(dir, decodeURI(p))) : file;
      token.href = `https://github.com/${REPO}/blob/${BRANCH}/${encodeURI(target)}${hash ? `#${hash}` : ""}`;
    }
    return link(token);
  };
  let html = marked.parse(md, { gfm: true, renderer, async: false });
  // Listas de verificação no formato do editor (critérios de aceite).
  html = html
    .replace(/<li><input checked="" disabled="" type="checkbox">\s?/g, '<li data-type="taskItem" data-checked="true">')
    .replace(/<li><input disabled="" type="checkbox">\s?/g, '<li data-type="taskItem" data-checked="false">')
    .replace(/<ul>\s*(?=<li data-type="taskItem")/g, '<ul data-type="taskList">');
  return html;
}

async function main() {
  const files = (await walk(TASKS_DIR)).sort();
  const items = [];
  for (const file of files) {
    const text = (await readFile(file, "utf8")).replace(/^﻿/, "");
    const { props, body } = frontmatter(text);
    const key = props.identificador;
    if (props.tipo !== "task" || !key || !/^TASK-/i.test(key)) continue;
    const h1 = body.match(/^#\s+(.+)$/m);
    const title = (h1 ? h1[1] : key).trim();
    const rest = h1 ? body.replace(h1[0], "").trim() : body.trim();
    const area = AREAS[props.area] ?? (props.area ? titleCase(props.area) : "Outras");
    items.push({
      key,
      path: file,
      url: `https://github.com/${REPO}/blob/${BRANCH}/${encodeURI(file)}`,
      sha: createHash("sha1").update(text).digest("hex"),
      title: title.startsWith(key) ? title : `${key} — ${title}`,
      html: toHtml(rest, file),
      area,
      module: props.modulo ? (MODULES[props.modulo] ?? titleCase(props.modulo)) : "",
      status: props.status ?? "",
      execucao: props.execucao ?? "",
      blockers: blockers(body, key),
    });
  }

  console.log(`${items.length} tasks encontradas em ${TASKS_DIR}.`);
  if (DRY_RUN) {
    // Fora do repositório, para a prévia nunca entrar num commit.
    const preview = path.join(tmpdir(), "suricato-sync-preview.json");
    await writeFile(preview, JSON.stringify(items, null, 2));
    console.log(`DRY_RUN: nada foi enviado; prévia em ${preview}.`);
    return;
  }

  const { SURICATO_URL, SURICATO_PUBLISHABLE_KEY, SURICATO_SYNC_KEY } = process.env;
  if (!SURICATO_SYNC_KEY) {
    console.log("::warning::O segredo SURICATO_SYNC_KEY não está configurado; nada foi enviado ao Suricato.");
    return;
  }
  const res = await fetch(`${SURICATO_URL}/rest/v1/rpc/repo_import`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: SURICATO_PUBLISHABLE_KEY,
      Authorization: `Bearer ${SURICATO_PUBLISHABLE_KEY}`,
    },
    body: JSON.stringify({ _repo: REPO, _key: SURICATO_SYNC_KEY, _items: items }),
  });
  const out = await res.text();
  if (!res.ok) {
    console.error(`::error::O Suricato recusou a sincronização (${res.status}): ${out}`);
    process.exit(1);
  }
  const r = JSON.parse(out);
  console.log(`Suricato: ${r.created} novas, ${r.updated} atualizadas, ${r.unchanged} sem mudança.`);
}

main().catch((e) => {
  console.error(`::error::${e.stack || e}`);
  process.exit(1);
});
