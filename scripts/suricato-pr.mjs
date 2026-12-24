// Avisa o Suricato sobre um pull request que cita tarefas.
//
// As chaves (TASK-ARQ-001, SPEC-042, SPEC-042-4, AJUSTE-015) vêm só do título e da branch. O
// Suricato guarda o link do PR e muda o status da parte, do ajuste ou da Task; a spec só recebe
// o link. Duas situações importam antes de avisar:
//   - PR de SPEC-NNN-1 ou -2 de uma spec que ainda não está na dev: cria a spec, com nome
//     provisório, e as partes 1 e 2.
//   - PR com merge que cita uma spec: importa primeiro o que está na dev. Se a parte 2 fosse
//     concluída antes de as partes 4 em diante existirem, a spec iria cedo demais para
//     "Em validação".
//
// Uso no GitHub Actions: .github/workflows/suricato-sync.yml (evento pull_request)
// Teste local sem enviar nada: DRY_RUN=1 GITHUB_EVENT_PATH=evento.json node scripts/suricato-pr.mjs

import { readFile } from "node:fs/promises";
import { REPO, canSend, firstParts, isSyncedSpec, logImport, logPr, parsePart, prKeys, runAsProgram, send, withSha } from "./suricato-comum.mjs";
import { importFromDev, specFolders } from "./suricato-sync.mjs";

/** Eventos que trazem commit novo. A data do evento serve de data do último commit. */
const COMMIT_ACTIONS = new Set(["opened", "synchronize"]);
/** O Suricato move uma TASK até num aviso repetido: nestes eventos, a chave dela não vai. */
const NO_TASK_ACTIONS = new Set(["edited", "synchronize"]);

const prState = (pr) => (pr.merged ? "merged" : pr.state === "closed" ? "closed" : pr.draft ? "draft" : "open");

/** Nome provisório da spec: o assunto do título do PR ou, sem ele, o da branch. */
export function provisionalName(pr, key) {
  const step = parsePart(key).part === 1 ? /^especifica[çc][ãa]o( da funcionalidade)?(?![\wÀ-ÿ])/i : /^plano(, contrato e tarefas)?(?![\wÀ-ÿ])/i;
  const clean = (text) => {
    const edges = /^[\s:–—-]+|[\s:–—-]+$/g;
    const rest = text.replace(edges, "");
    const subject = rest.replace(step, "").replace(edges, "");
    // "Especificação das conversas" → "conversas".
    return (subject === rest ? rest : subject.replace(/^d[aeo]s?\s+/i, "")).trim();
  };
  const withoutKey = (text) => text.replace(new RegExp(key, "gi"), "");
  const title = clean(withoutKey(String(pr.title ?? "").replace(/^[a-z]+(\([^)]*\))?!?:\s*/i, "")));
  const slug = String(pr.head?.ref ?? "").match(new RegExp(`${key}-(.+)$`, "i"))?.[1] ?? "";
  const name = title || clean(slug.replace(/-/g, " ")) || "Spec nova";
  return name[0].toUpperCase() + name.slice(1);
}

/**
 * Cria a spec que ainda não está na dev, com as partes 1 e 2. As partes vão antes, sozinhas: a
 * spec só é enviada se o Suricato responder que ela não existe. Assim o nome provisório nunca
 * troca um título que já está lá.
 */
async function importProvisional(pr, key, sender) {
  const { spec } = parsePart(key);
  const parts = firstParts(spec, `https://github.com/${REPO}/tree/dev/specs`);
  const r = await sender("repo_import", { _items: parts });
  if (!r.parents_not_found?.length) return logImport(r);
  const item = withSha({
    key: spec,
    url: pr.html_url,
    title: `${spec} — ${provisionalName(pr, key)}`,
    html: `<p>Nome provisório, tirado do <a href="${pr.html_url}">pull request ${pr.number}</a>. O definitivo vem do <code>spec.md</code>, quando ele entrar na <code>dev</code>.</p>\n`,
    area: "Specs",
  });
  console.log(`${spec} ainda não existe: criando com nome provisório.`);
  logImport(await sender("repo_import", { _items: [item, ...parts] }));
}

/** Trata um evento de pull request. `sender` e `importDev` são trocados nos testes. */
export async function handlePr(event, { sender = send, importDev = importFromDev } = {}) {
  const pr = event.pull_request;
  if (!pr) throw new Error("Este script roda só no evento pull_request.");
  const state = prState(pr);
  const keys = prKeys(pr).filter((k) => !(NO_TASK_ACTIONS.has(event.action) && k.startsWith("TASK-")));
  console.log(`PR ${pr.number} (${event.action}, ${state}): ${keys.length ? keys.join(", ") : "nenhuma chave a avisar"}`);
  if (!keys.length) return;

  if (state === "merged" && keys.some((k) => k.startsWith("SPEC-"))) {
    const items = await importDev(sender);
    for (const plan of keys.filter((k) => parsePart(k)?.part === 2 && isSyncedSpec(parsePart(k).number))) {
      const { spec } = parsePart(plan);
      if (!items.some((i) => i.parent === spec && parsePart(i.key).part >= 4)) {
        throw new Error(
          `${plan} teve merge, mas o tasks.md de ${spec} na dev não tem uma tabela "## Partes" válida com a parte 4 em diante. ` +
            "O PR não foi avisado ao Suricato. Corrija o arquivo na dev e rode este job de novo.",
        );
      }
    }
  }

  // PR fechado sem merge não cria spec.
  if (state !== "closed") {
    const onDev = new Set((await specFolders()).map((f) => f.key));
    const done = new Set();
    for (const key of keys) {
      const p = parsePart(key);
      if (!p || p.part > 2 || !isSyncedSpec(p.number) || onDev.has(p.spec) || done.has(p.spec)) continue;
      done.add(p.spec);
      await importProvisional(pr, key, sender);
    }
  }

  const payload = { url: pr.html_url, number: pr.number, title: pr.title, state };
  if (COMMIT_ACTIONS.has(event.action)) payload.commit_at = pr.updated_at;
  logPr(await sender("repo_pr", { _keys: keys, _pr: payload }));
}

runAsProgram(import.meta.url, async () => {
  if (canSend()) await handlePr(JSON.parse(await readFile(process.env.GITHUB_EVENT_PATH, "utf8")));
});
