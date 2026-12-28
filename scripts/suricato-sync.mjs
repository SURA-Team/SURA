// Importa no Suricato as Tasks, as specs e as partes das specs que estão na dev.
//
// - Tasks: lê cada task-*.md de docs/09-tasks, extrai o bloco de propriedades, o título, as
//   dependências ("Bloqueada por") e converte o corpo em HTML. Só entram Tasks com status
//   aprovado ou obsoleto (esta vira Cancelado no Suricato).
// - Specs, da 042 em diante: specs/NNN-nome/spec.md vira a tarefa SPEC-NNN.
// - Partes: cada linha da tabela "## Partes" do tasks.md vira a subtarefa SPEC-NNN-P, com as
//   dependências da coluna "Usa". Sem tasks.md, entram as partes 1 e 2.
//
// Envia tudo para a função repo_import do Suricato, autenticada pela chave SURICATO_SYNC_KEY
// (segredo do repositório). O Suricato cria ou atualiza as tarefas e só altera as que mudaram.
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml
// Teste local sem enviar nada: DRY_RUN=1 node scripts/suricato-sync.mjs

import { existsSync } from "node:fs";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { marked } from "marked";
import { BRANCH, REPO, canSend, firstParts, isSyncedSpec, keysIn, logImport, parsePart, runAsProgram, send, warn, withSha } from "./suricato-comum.mjs";

const TASKS_DIR = "docs/09-tasks";
const SPECS_DIR = "specs";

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

const blobUrl = (file) => `https://github.com/${REPO}/blob/${BRANCH}/${encodeURI(file)}`;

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

/** Tasks de docs/09-tasks prontas para o envio. */
export async function buildTaskItems() {
  const files = (await walk(TASKS_DIR)).sort();
  const items = [];
  const skipped = [];
  for (const file of files) {
    const text = (await readFile(file, "utf8")).replace(/^\uFEFF/, "");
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
    items.push(
      withSha({
        key,
        path: file,
        url: blobUrl(file),
        title: title.startsWith(key) ? title : `${key} — ${title}`,
        html: toHtml(rest, file),
        area,
        module: props.modulo ? (MODULES[props.modulo] ?? titleCase(props.modulo)) : "",
        status: props.status,
        execucao: props.execucao ?? "",
        blockers: blockers(body, key),
      }),
    );
  }
  console.log(`${items.length} tasks encontradas em ${TASKS_DIR}.`);
  if (skipped.length) console.log(`${skipped.length} ignoradas por não estarem aprovadas: ${skipped.join(", ")}.`);
  return items;
}

/* ---------- Specs e partes ---------- */

const COLUMNS = ["parte", "entrega", "quem", "usa", "dificuldade", "risco"];

/** Lê o arquivo sem BOM, sem CRLF e sem comentários HTML (o modelo do tasks.md traz um longo). */
const readMarkdown = async (file) =>
  (await readFile(file, "utf8")).replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/<!--[\s\S]*?-->/g, "");

/** Seções de nível 2: [{ heading, body }]. Um "## " dentro de bloco de código não conta. */
function sections(text) {
  const out = [];
  let fence = null;
  for (const line of text.split("\n")) {
    const mark = line.match(/^ {0,3}(`{3,}|~{3,})/)?.[1];
    if (mark && !fence) fence = mark;
    else if (mark && mark[0] === fence[0] && mark.length >= fence.length) fence = null;
    const heading = !fence && line.match(/^##\s+(.+?)\s*$/);
    if (heading) out.push({ heading: heading[1], body: "" });
    else if (out.length) out.at(-1).body += `${line}\n`;
  }
  return out;
}

/** Texto da célula sem as marcas do Markdown. */
const plainText = (cell) => cell.replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[`*]/g, "").trim();
const isEmpty = (cell) => /^[—–-]?$/.test(plainText(cell));
const splitRow = (line) =>
  line.trim().replace(/^\|/, "").replace(/(?<!\\)\|$/, "").split(/(?<!\\)\|/).map((c) => c.replace(/\\\|/g, "|").trim());

/**
 * Partes da tabela "## Partes" do tasks.md. Uma linha pode faltar (a parte 3, das telas), mas
 * qualquer outro problema lança um erro: é melhor não enviar as partes do que enviar dados errados.
 */
export function parseParts(text, spec) {
  const all = sections(text);
  const table = all.find((s) => /^partes$/i.test(s.heading));
  if (!table) throw new Error('falta a seção "## Partes"');
  const lines = table.body.split("\n");
  const start = lines.findIndex((l) => l.trim().startsWith("|"));
  if (start < 0) throw new Error('a seção "## Partes" não tem tabela');
  const rows = [];
  for (const line of lines.slice(start)) {
    if (!line.trim()) break;
    if (!line.includes("|")) throw new Error(`linha fora da tabela: "${line.trim()}"`);
    rows.push(splitRow(line));
  }
  const header = rows[0].map((c) => plainText(c).toLowerCase());
  const missing = COLUMNS.filter((c) => !header.includes(c));
  if (missing.length) throw new Error(`falta na tabela a coluna: ${missing.join(", ")}`);
  if (!rows[1]?.every((c) => /^:?-+:?$/.test(c))) throw new Error("falta a linha de traços abaixo do cabeçalho da tabela");

  const parts = [];
  for (const cells of rows.slice(2)) {
    if (cells.length !== header.length) throw new Error(`a linha "${cells[0]}" tem ${cells.length} colunas, e o cabeçalho tem ${header.length}`);
    const row = Object.fromEntries(header.map((c, i) => [c, cells[i]]));
    const key = plainText(row.parte).toUpperCase();
    if (parsePart(key)?.spec !== spec) throw new Error(`"${row.parte}" não é uma parte de ${spec}`);
    const usedParts = (cell) => keysIn(plainText(cell)).filter((k) => parsePart(k) && k !== key);
    if (parts.some((p) => p.key === key)) throw new Error(`${key} aparece mais de uma vez`);
    if (isEmpty(row.entrega)) throw new Error(`${key} está sem a entrega`);
    parts.push({
      ...row,
      key,
      entrega: plainText(row.entrega),
      uses: usedParts(row.usa),
      // O que não cita outra parte: uma spec inteira, um texto ou uma chave digitada errada.
      ignored: isEmpty(row.usa) ? [] : plainText(row.usa).split(/,|;|\s+e\s+/).map((t) => t.trim()).filter((t) => t && !usedParts(t).length),
      body: all.find((s) => new RegExp(`^${key}(?!-?\\w)`, "i").test(s.heading))?.body.trim() ?? "",
    });
  }
  for (const n of [1, 2]) if (!parts.some((p) => p.key === `${spec}-${n}`)) throw new Error(`falta a parte ${spec}-${n}`);
  return parts;
}

/** Pastas de specs/ que entram no envio: da 042 em diante e com spec.md. */
export async function specFolders() {
  if (!existsSync(SPECS_DIR)) return [];
  const folders = (await readdir(SPECS_DIR))
    .map((name) => ({ name, number: name.match(/^(\d{3,})-/)?.[1] }))
    .filter(({ name, number }) => number && isSyncedSpec(number) && existsSync(path.posix.join(SPECS_DIR, name, "spec.md")))
    .map(({ name, number }) => ({ key: `SPEC-${number}`, dir: path.posix.join(SPECS_DIR, name) }));
  return folders.sort((a, b) => (a.dir < b.dir ? -1 : 1));
}

async function buildParts(spec, dir) {
  const file = path.posix.join(dir, "tasks.md");
  if (!existsSync(file)) return firstParts(spec, blobUrl(path.posix.join(dir, "spec.md")));
  let parts;
  try {
    parts = parseParts(await readMarkdown(file), spec);
  } catch (e) {
    warn(`${file}: ${e.message}. As partes de ${spec} não foram enviadas; corrija a tabela "## Partes".`);
    return [];
  }
  return parts.map((p) => {
    if (p.ignored.length) warn(`${file}: em "Usa" de ${p.key}, só entram partes, como SPEC-022-4. Ignorado: ${p.ignored.join(", ")}.`);
    const facts = [["Quem", p.quem], ["Dificuldade", p.dificuldade], ["Risco", p.risco]].filter(([, v]) => !isEmpty(v));
    const intro = facts.map(([label, v]) => `**${label}:** ${v}`).join(" · ");
    return withSha({
      key: p.key,
      parent: spec,
      path: file,
      url: blobUrl(file),
      title: `${p.key} — ${p.entrega}`,
      html: toHtml(`${intro}\n\n${p.body}`.trim(), file),
      blockers: p.uses,
    });
  });
}

/** Specs da 042 em diante e as partes de cada uma. */
export async function buildSpecItems() {
  const folders = await specFolders();
  const items = [];
  for (const { key, dir } of folders) {
    if (folders.filter((f) => f.key === key).length > 1) {
      warn(`${dir}: há mais de uma pasta com o número de ${key}. Nenhuma delas foi enviada.`);
      continue;
    }
    const file = path.posix.join(dir, "spec.md");
    // Campos e conversão iguais aos do leitor de specs do Suricato: enquanto o webhook existir,
    // os dois geram o mesmo sha, e um não desfaz o que o outro enviou.
    const text = (await readFile(file, "utf8")).replace(/^\uFEFF/, "");
    const h1 = text.match(/^#\s+(.+)$/m);
    const name = (h1 ? h1[1] : key).replace(/^especifica[çc][ãa]o( da funcionalidade)?\s*:\s*/i, "").trim();
    items.push(
      withSha({
        key,
        path: file,
        url: blobUrl(file),
        title: name.startsWith(key) ? name : `${key} — ${name}`,
        html: toHtml((h1 ? text.replace(h1[0], "") : text).trim(), file),
        area: "Specs",
        module: "",
        status: "aprovado",
        execucao: "",
      }),
      ...(await buildParts(key, dir)),
    );
  }
  console.log(`${folders.length} specs e ${items.filter((i) => i.parent).length} partes encontradas em ${SPECS_DIR} (da 042 em diante).`);
  return items;
}

/** Importa tudo o que está na dev e devolve os itens enviados. */
export async function importFromDev(sender = send) {
  const items = [...(await buildTaskItems()), ...(await buildSpecItems())];
  if (process.env.DRY_RUN) {
    // Fora do repositório, para a prévia nunca entrar num commit.
    const preview = path.join(tmpdir(), "suricato-sync-preview.json");
    await writeFile(preview, JSON.stringify(items, null, 2));
    console.log(`DRY_RUN: a importação não foi enviada; prévia em ${preview}.`);
    return items;
  }
  logImport(await sender("repo_import", { _items: items }));
  return items;
}

runAsProgram(import.meta.url, async () => {
  if (canSend()) await importFromDev();
});
