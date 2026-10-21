// Sincroniza as Tasks de docs/09-tasks com o Suricato.
//
// Lê cada arquivo task-*.md, extrai o bloco de propriedades, o título, as dependências
// ("Bloqueada por") e converte o corpo em HTML. Só entram Tasks com status aprovado ou
// obsoleto (esta vira Cancelado no Suricato). Envia tudo para a função repo_import do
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

// Tasks em-revisao ou rascunho ainda não foram validadas e ficam de fora.
const SYNCED_STATUS = new Set(["aprovado", "obsoleto"]);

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

const escapeHtml = (text) =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** decodeURI que mantém o caminho original quando um `%` malformado num link faria o envio todo falhar. */
function decodePath(p) {
  try {
    return decodeURI(p);
  } catch {
    return p;
  }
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
      const target = p ? path.posix.normalize(path.posix.join(dir, decodePath(p))) : file;
      token.href = `https://github.com/${REPO}/blob/${BRANCH}/${encodeURI(target)}${hash ? `#${hash}` : ""}`;
    }
    return link(token);
  };
  // Listas de verificação no formato do editor (critérios de aceite). O item é montado aqui, sem o
  // <input> do marked, para valer também nas listas com linha em branco entre os itens.
  const list = renderer.list.bind(renderer);
  renderer.list = (token) => {
    const html = list(token);
    return !token.ordered && token.items[0]?.task ? html.replace(/^<ul>/, '<ul data-type="taskList">') : html;
  };
  const listitem = renderer.listitem.bind(renderer);
  renderer.listitem = (item) =>
    item.task
      ? `<li data-type="taskItem" data-checked="${!!item.checked}">${renderer.parser.parse(item.tokens, !!item.loose)}</li>\n`
      : listitem(item);
  // HTML escrito direto no Markdown chega como texto: o Suricato só recebe o HTML gerado aqui.
  renderer.html = ({ text, block }) => {
    const plain = escapeHtml(text.replace(/<!--[\s\S]*?-->/g, ""));
    if (!block) return plain;
    return plain.trim() ? `<p>${plain.trim()}</p>\n` : "";
  };
  return marked.parse(md, { gfm: true, renderer, async: false });
}

async function main() {
  const files = (await walk(TASKS_DIR)).sort();
  const items = [];
  const skipped = [];
  for (const file of files) {
    const text = (await readFile(file, "utf8")).replace(/^﻿/, "");
    const { props, body } = frontmatter(text);
    const key = props.identificador;
    if (props.tipo !== "task" || !key || !/^TASK-/i.test(key)) continue;
    if (!SYNCED_STATUS.has(props.status)) {
      skipped.push(`${key} (${props.status || "sem status"})`);
      continue;
    }
    const h1 = body.match(/^#\s+(.+)$/m);
    const title = (h1 ? h1[1] : key).trim();
    const rest = h1 ? body.replace(h1[0], "").trim() : body.trim();
    const area = AREAS[props.area] ?? (props.area ? titleCase(props.area) : "Outras");
    const item = {
      key,
      path: file,
      url: `https://github.com/${REPO}/blob/${BRANCH}/${encodeURI(file)}`,
      title: title.startsWith(key) ? title : `${key} — ${title}`,
      html: toHtml(rest, file),
      area,
      module: props.modulo ? (MODULES[props.modulo] ?? titleCase(props.modulo)) : "",
      status: props.status,
      execucao: props.execucao ?? "",
      blockers: blockers(body, key),
    };
    // O sha cobre tudo o que é enviado, e não só o arquivo: renomear a Task ou mudar este script
    // (conversão, áreas, módulos) também precisa chegar ao Suricato.
    items.push({ ...item, sha: createHash("sha1").update(JSON.stringify(item)).digest("hex") });
  }

  console.log(`${items.length} tasks encontradas em ${TASKS_DIR}.`);
  if (skipped.length) console.log(`${skipped.length} ignoradas por não estarem aprovadas: ${skipped.join(", ")}.`);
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
  // A importação já foi aceita: uma resposta em formato inesperado vira aviso, não falha do job.
  let r = null;
  try {
    r = JSON.parse(out);
  } catch {}
  if ([r?.created, r?.updated, r?.unchanged].every(Number.isFinite)) {
    console.log(`Suricato: ${r.created} novas, ${r.updated} atualizadas, ${r.unchanged} sem mudança.`);
  } else {
    console.log(`::warning::O Suricato aceitou a sincronização (${res.status}), mas respondeu em formato inesperado: ${out}`);
  }
}

main().catch((e) => {
  console.error(`::error::${e.stack || e}`);
  process.exit(1);
});
