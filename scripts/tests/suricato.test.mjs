// Testes dos scripts do Suricato, sem rede: o envio é trocado por uma função que anota as chamadas.
// Rodar: npm install --no-save --no-package-lock marked@14.1.4 && node --test scripts/tests/suricato.test.mjs

import assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { afterEach, beforeEach, test } from "node:test";
import { canSend, keysIn, prKeys, send } from "../suricato-comum.mjs";
import { handlePr, provisionalName } from "../suricato-pr.mjs";
import { buildSpecItems, buildTaskItems, importFromDev, parseParts } from "../suricato-sync.mjs";

const cwd = process.cwd();
const realFetch = globalThis.fetch;
const realLog = console.log;
let dir;
let log;

beforeEach(async () => {
  dir = await mkdtemp(path.join(tmpdir(), "suricato-"));
  process.chdir(dir);
  await mkdir("docs/09-tasks", { recursive: true });
  delete process.env.DRY_RUN;
  delete process.env.SURICATO_SYNC_KEY;
  globalThis.fetch = () => assert.fail("os testes não usam a rede");
  log = [];
  console.log = (...args) => log.push(args.join(" "));
});

afterEach(async () => {
  console.log = realLog;
  globalThis.fetch = realFetch;
  delete process.env.SURICATO_SYNC_KEY;
  process.chdir(cwd);
  await rm(dir, { recursive: true, force: true });
});

async function write(file, text) {
  await mkdir(path.dirname(file), { recursive: true });
  await writeFile(file, text);
}

const HEADER = `| Parte | Entrega | Quem | Usa | Dificuldade | Risco |
| --- | --- | --- | --- | --- | --- |`;

/** O modelo de tasks.md do AGENTS.md novo, preenchido. */
const TASKS = `---

description: "Modelo da lista de tarefas, dividida em partes"
---

# Tarefas: Conversas

**Chave**: SPEC-042 | **Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

<!--
  Comentário do modelo.
## Partes
  5. "Usa" lista as PARTES.
-->

## Partes

${HEADER}
| SPEC-042-1 | Especificação | PO | — | — | — |
| SPEC-042-2 | Plano, contrato e tarefas | Tech Lead | SPEC-042-1 | — | — |
| SPEC-042-3 | Telas no Figma | Designer | SPEC-042-2 | — | — |
| SPEC-042-4 | Servidor | Dev | SPEC-042-2, SPEC-022-4 | média | alto |
| SPEC-042-5 | App: lista | Dev | SPEC-042-3, SPEC-042-4 | fácil | normal |

## SPEC-042-3: Telas no Figma

| Tela | O que mostra e permite | História | Frame |
| --- | --- | --- | --- |
| Lista | Conversas por data | US1 | |

## SPEC-042-4: Servidor

**Entrega**: as rotas de [conversas](spec.md)

- [ ] T001 Migração
- [x] T002 [US1] Rota

\`\`\`bash
## comentário no exemplo
\`\`\`

## SPEC-042-5: App: lista

- [ ] T010 [US1] Tela
`;

const writeSpec = async (tasks) => {
  await write("specs/042-conversas/spec.md", "# Especificação da funcionalidade: Conversas\n\nTexto\n");
  if (tasks) await write("specs/042-conversas/tasks.md", tasks);
};

const prEvent = (action, title, ref, over = {}) => ({
  action,
  pull_request: {
    number: 300,
    html_url: "https://github.com/SURA-Team/SURA/pull/300",
    title,
    head: { ref },
    state: "open",
    draft: true,
    merged: false,
    updated_at: "2026-12-24T12:00:00Z",
    ...over,
  },
});
const MERGED = { state: "closed", draft: false, merged: true };

/** Suricato de mentira: anota as chamadas e conhece as chaves de `known`. */
function fake(known = []) {
  const calls = [];
  const keys = new Set(known);
  const sender = async (fn, params) => {
    calls.push({ fn, ...params });
    if (fn === "repo_pr") return { linked: 1, moved: 1, closed: 0, not_found: params._keys.filter((k) => !keys.has(k)) };
    const parents_not_found = [];
    for (const i of [...params._items].sort((a, b) => !!a.parent - !!b.parent)) {
      if (i.parent && !keys.has(i.parent)) parents_not_found.push(i.key);
      else keys.add(i.key);
    }
    return { created: 1, updated: 0, unchanged: 0, parents_not_found, blockers_not_found: [], total: params._items.length };
  };
  return { calls, sender, fns: () => calls.map((c) => c.fn) };
}

/* ---------- Chaves ---------- */

test("reconhece as chaves, sem diferenciar maiúsculas", () => {
  assert.deepEqual(keysIn("task-org-053 e TASK-ORG-053; Spec-042; spec-042-4; ajuste-015"), ["TASK-ORG-053", "SPEC-042", "SPEC-042-4", "AJUSTE-015"]);
  assert.deepEqual(keysIn("feat/SPEC-042-12-app-lista"), ["SPEC-042-12"]);
});

test("não confunde outros identificadores com chaves", () => {
  assert.deepEqual(keysIn("ADR-065, DEC-127, RN-AUTH-12, reajuste-015, PRE-AJUSTE-015, AJUSTES-015"), []);
  assert.deepEqual(keysIn("docs/SPEC-015-016-adrs"), ["SPEC-015"]);
  assert.deepEqual(keysIn("docs/SPEC-015-016-017-adrs"), ["SPEC-015"]);
  assert.deepEqual(keysIn("SPEC-042-2026 e SPEC-027-3d"), ["SPEC-042", "SPEC-027"]);
});

test("lê as chaves do PR no título e nas branches com prefixo aceito", () => {
  assert.deepEqual(prKeys({ title: "Texto", head: { ref: "fix/AJUSTE-015-texto" } }), ["AJUSTE-015"]);
  assert.deepEqual(prKeys({ title: "SPEC-042-4 — Servidor", head: { ref: "wip/AJUSTE-015" } }), ["SPEC-042-4"]);
});

/* ---------- Tabela de partes ---------- */

test("lê o modelo preenchido", async () => {
  await writeSpec(TASKS);
  const items = await buildSpecItems();
  assert.deepEqual(items.map((i) => i.title), [
    "SPEC-042 — Conversas",
    "SPEC-042-1 — Especificação",
    "SPEC-042-2 — Plano, contrato e tarefas",
    "SPEC-042-3 — Telas no Figma",
    "SPEC-042-4 — Servidor",
    "SPEC-042-5 — App: lista",
  ]);
  const server = items[4];
  assert.equal(server.parent, "SPEC-042");
  assert.deepEqual(server.blockers, ["SPEC-042-2", "SPEC-022-4"]);
  assert.equal(server.url, "https://github.com/SURA-Team/SURA/blob/dev/specs/042-conversas/tasks.md");
  assert.match(server.html, /<strong>Quem:<\/strong> Dev · <strong>Dificuldade:<\/strong> média · <strong>Risco:<\/strong> alto/);
  assert.match(server.html, /blob\/dev\/specs\/042-conversas\/spec\.md/);
  assert.match(server.html, /comentário no exemplo/);
  assert.doesNotMatch(server.html, /T010/);
  assert.deepEqual(items[1].blockers, []);
  assert.ok(!("blockers" in items[0]), "a spec não mexe nas dependências");
});

test("aceita CRLF e a falta da parte 3", async () => {
  const text = TASKS.replace(/^\| SPEC-042-3 \|.*\n/m, "").replace("SPEC-042-3, SPEC-042-4", "SPEC-042-4");
  await writeSpec(text.replace(/\n/g, "\r\n"));
  const items = await buildSpecItems();
  assert.deepEqual(items.map((i) => i.key), ["SPEC-042", "SPEC-042-1", "SPEC-042-2", "SPEC-042-4", "SPEC-042-5"]);
  assert.ok(!log.some((l) => l.startsWith("::warning::")));
});

test("em Usa, avisa sobre o que não é parte", async () => {
  await writeSpec(TASKS.replace("SPEC-022-4 |", "SPEC-022 |"));
  const items = await buildSpecItems();
  assert.deepEqual(items.find((i) => i.key === "SPEC-042-4").blockers, ["SPEC-042-2"]);
  assert.ok(log.some((l) => l.startsWith("::warning::") && l.includes("Ignorado: SPEC-022.")));
});

test("tabela malformada gera erro claro", () => {
  const bad = (from, to, message) => assert.throws(() => parseParts(TASKS.replace(/<!--[\s\S]*?-->/, "").replace(from, to), "SPEC-042"), message);
  bad("## Partes", "## Fases", /falta a seção/);
  bad("| Usa |", "| Depende |", /coluna: usa/);
  bad("| --- | --- | --- | --- | --- | --- |\n", "", /linha de traços/);
  bad("| Servidor | Dev |", "| Servidor |", /tem 5 colunas/);
  bad("| SPEC-042-4 | Servidor", "| SPEC-043-4 | Servidor", /não é uma parte de SPEC-042/);
  bad("| SPEC-042-4 | Servidor", "| SPEC-042-5 | Servidor", /mais de uma vez/);
  bad("| SPEC-042-4 | Servidor", "| SPEC-042-4 | —", /sem a entrega/);
  bad(/^\| SPEC-042-1 \|.*\n/m, "", /falta a parte SPEC-042-1/);
  bad(/SPEC-042/g, "SPEC-[NNN]", /não é uma parte/);
});

test("com a tabela malformada, envia só a spec e avisa", async () => {
  await writeSpec(TASKS.replace("| Risco |", "| Perigo |"));
  assert.deepEqual((await buildSpecItems()).map((i) => i.key), ["SPEC-042"]);
  assert.ok(log.some((l) => l.startsWith("::warning::specs/042-conversas/tasks.md: falta na tabela a coluna: risco.")));
});

test("sem tasks.md, envia as partes 1 e 2, com a 2 bloqueada pela 1", async () => {
  await writeSpec();
  const items = await buildSpecItems();
  assert.deepEqual(items.map((i) => [i.key, i.blockers]), [["SPEC-042", undefined], ["SPEC-042-1", []], ["SPEC-042-2", ["SPEC-042-1"]]]);
});

test("as specs 001 a 041 ficam de fora", async () => {
  await write("specs/001-arquivo/spec.md", "# Especificação: A\n");
  await write("specs/041-rascunho/spec.md", "# Especificação: B\n");
  await write("specs/mapas/chat.md", "# Mapa\n");
  await writeSpec();
  assert.ok((await buildSpecItems()).every((i) => i.key.startsWith("SPEC-042")));
});

test("duas pastas com o mesmo número: nenhuma é enviada", async () => {
  await writeSpec();
  await write("specs/042-outra/spec.md", "# Outra\n");
  assert.deepEqual(await buildSpecItems(), []);
  assert.ok(log.some((l) => l.includes("mais de uma pasta")));
});

test("envia as Tasks aprovadas, com o link para a dev", async () => {
  const task = (status) => `---\ntipo: task\nidentificador: TASK-ARQ-001\nstatus: ${status}\narea: backend\n---\n# Título\n\nBloqueada por: TASK-ARQ-002\n`;
  await write("docs/09-tasks/backend/task-arq-001-x.md", task("aprovado"));
  await write("docs/09-tasks/backend/task-arq-003-x.md", task("rascunho"));
  const [item, ...others] = await buildTaskItems();
  assert.equal(others.length, 0);
  assert.equal(item.title, "TASK-ARQ-001 — Título");
  assert.equal(item.url, "https://github.com/SURA-Team/SURA/blob/dev/docs/09-tasks/backend/task-arq-001-x.md");
  assert.deepEqual(item.blockers, ["TASK-ARQ-002"]);
});

/* ---------- Pull requests ---------- */

test("PR sem chave não envia nada", async () => {
  const s = fake();
  await handlePr(prEvent("opened", "chore: partes da spec (ADR-065)", "chore/suricato-partes-da-spec"), s);
  assert.deepEqual(s.calls, []);
});

test("primeiro PR da spec: cria a spec e as partes 1 e 2 e depois avisa", async () => {
  const s = fake();
  await handlePr(prEvent("opened", "SPEC-042-1 — Especificação das conversas", "feat/SPEC-042-1-especificacao"), s);
  assert.deepEqual(s.fns(), ["repo_import", "repo_import", "repo_pr"]);
  assert.deepEqual(s.calls[1]._items.map((i) => [i.key, i.title]), [
    ["SPEC-042", "SPEC-042 — Conversas"],
    ["SPEC-042-1", "SPEC-042-1 — Especificação"],
    ["SPEC-042-2", "SPEC-042-2 — Plano, contrato e tarefas"],
  ]);
  assert.deepEqual(s.calls[2]._keys, ["SPEC-042-1"]);
  assert.equal(s.calls[2]._pr.state, "draft");
  assert.equal(s.calls[2]._pr.commit_at, "2026-12-24T12:00:00Z");
});

test("o nome provisório não troca o título de uma spec que já existe", async () => {
  const s = fake(["SPEC-042"]);
  await handlePr(prEvent("synchronize", "SPEC-042-1 — Outro nome", "feat/SPEC-042-1-x"), s);
  assert.deepEqual(s.fns(), ["repo_import", "repo_pr"]);
  assert.ok(s.calls[0]._items.every((i) => i.key !== "SPEC-042"));
});

test("spec na dev, parte 4 em diante, spec antiga e PR fechado não criam spec", async () => {
  const only = async (event) => {
    const s = fake();
    await handlePr(event, s);
    assert.deepEqual(s.fns(), ["repo_pr"]);
  };
  await only(prEvent("opened", "SPEC-043-4 — Servidor", "feat/SPEC-043-4-servidor"));
  await only(prEvent("opened", "SPEC-041-1 — Antiga", "feat/SPEC-041-1-x"));
  await only(prEvent("closed", "SPEC-043-1 — Nova", "feat/SPEC-043-1-x", { state: "closed" }));
  await writeSpec();
  await only(prEvent("opened", "SPEC-042-2 — Plano", "feat/SPEC-042-2-plano"));
});

test("tira o nome provisório do título ou da branch", () => {
  const name = (title, ref, key = "SPEC-042-1") => provisionalName({ title, head: { ref } }, key);
  assert.equal(name("SPEC-042-1 — Conversas", ""), "Conversas");
  assert.equal(name("docs(specs): SPEC-042-1 — Especificação: conversas em grupo", ""), "Conversas em grupo");
  assert.equal(name("SPEC-042-1 — Especificação", "feat/SPEC-042-1-especificacao-conversas"), "Conversas");
  assert.equal(name("SPEC-042-1 — Especificação", "feat/SPEC-042-1-especificacao"), "Spec nova");
  assert.equal(name("SPEC-042-1 — Plano de contas", ""), "Plano de contas");
  assert.equal(name("SPEC-042-2 — Plano, contrato e tarefas das conversas", "", "SPEC-042-2"), "Conversas");
});

test("no merge de uma spec, importa a dev antes de avisar", async () => {
  await writeSpec(TASKS);
  const s = fake();
  await handlePr(prEvent("closed", "SPEC-042-2 — Plano", "feat/SPEC-042-2-plano", MERGED), s);
  assert.deepEqual(s.fns(), ["repo_import", "repo_pr"]);
  assert.ok(s.calls[0]._items.some((i) => i.key === "SPEC-042-4"));
  assert.equal(s.calls[1]._pr.state, "merged");
  assert.ok(!("commit_at" in s.calls[1]._pr));
});

test("se a importação falhar, não avisa o merge", async () => {
  await writeSpec(TASKS);
  const calls = [];
  const sender = async (fn) => {
    calls.push(fn);
    throw new Error("fora do ar");
  };
  await assert.rejects(handlePr(prEvent("closed", "SPEC-042-4 — Servidor", "feat/SPEC-042-4-x", MERGED), { sender }), /fora do ar/);
  assert.deepEqual(calls, ["repo_import"]);
});

test("merge da parte 2 sem as partes 4 em diante na dev falha sem avisar", async () => {
  await writeSpec(TASKS.replace("| Risco |", "| Perigo |"));
  const s = fake();
  await assert.rejects(handlePr(prEvent("closed", "SPEC-042-2 — Plano", "feat/SPEC-042-2-plano", MERGED), s), /rode este job de novo/);
  assert.deepEqual(s.fns(), ["repo_import"]);
});

test("TASK fica fora de edited e synchronize", async () => {
  for (const action of ["edited", "synchronize"]) {
    const s = fake();
    await handlePr(prEvent(action, "TASK-ORG-053 — Região", "feat/TASK-ORG-053"), s);
    assert.deepEqual(s.calls, []);
    await handlePr(prEvent(action, "TASK-ORG-053 e AJUSTE-015", "fix/AJUSTE-015"), s);
    assert.deepEqual(s.calls[0]._keys, ["AJUSTE-015"]);
    assert.equal("commit_at" in s.calls[0]._pr, action === "synchronize");
  }
  const s = fake();
  await handlePr(prEvent("closed", "TASK-ORG-053 — Região", "feat/TASK-ORG-053", MERGED), s);
  assert.deepEqual(s.fns(), ["repo_pr"]);
  assert.deepEqual(s.calls[0]._keys, ["TASK-ORG-053"]);
});

/* ---------- Envio ---------- */

test("sem o segredo, só avisa", () => {
  assert.equal(canSend(), false);
  assert.match(log[0], /^::warning::/);
});

test("a chave não aparece no erro nem no log", async () => {
  process.env.SURICATO_SYNC_KEY = "segredo-de-teste";
  globalThis.fetch = async (_url, { body }) => new Response(`recusado: ${body}`, { status: 400 });
  await assert.rejects(send("repo_import", { _items: [] }), (e) => e.message.includes("recusado") && !e.message.includes("segredo-de-teste"));
  assert.ok(!log.join("\n").includes("segredo-de-teste"));
});

test("mostra os contadores e o que não foi encontrado", async () => {
  await importFromDev(async () => ({ created: 1, updated: 2, unchanged: 3, total: 6, parents_not_found: ["SPEC-050-1"], blockers_not_found: ["SPEC-022-4"] }));
  const text = log.join("\n");
  for (const part of ["1 novas, 2 atualizadas, 3 sem mudança, de 6", "SPEC-050-1", "SPEC-022-4"]) assert.ok(text.includes(part), part);
});
