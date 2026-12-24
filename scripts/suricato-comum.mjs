// O que os dois scripts do Suricato têm em comum: a chamada e o formato da tarefa.

import { createHash } from "node:crypto";

export const REPO = process.env.GITHUB_REPOSITORY || "SURA-Team/SURA";

// As partes das specs só são enviadas quando a variável SURICATO_PARTES do repositório é "sim".
// Antes disso, o Suricato não entende a chave SPEC-042-4 nem a tarefa-mãe.
export const COM_PARTES = process.env.SURICATO_PARTES === "sim";

/** Endereço de um arquivo da dev no GitHub. */
export const naDev = (arquivo) => `https://github.com/${REPO}/blob/dev/${encodeURI(arquivo)}`;

/**
 * Uma tarefa no formato da função repo_import. O sha cobre tudo o que é enviado, e não só o
 * arquivo: renomear a tarefa ou mudar a conversão também precisa chegar ao Suricato.
 */
export function comSha(item) {
  return { ...item, sha: createHash("sha1").update(JSON.stringify(item)).digest("hex") };
}

/** A tarefa de uma spec (parent nulo) ou de uma parte dela. */
export function tarefaDaSpec({ key, parent = null, title, path, url = naDev(path), html, blockers = [] }) {
  return comSha({
    key,
    parent,
    path,
    url,
    title: `${key} — ${title}`,
    html,
    area: "Specs",
    module: "",
    status: "aprovado",
    execucao: "",
    blockers,
  });
}

/**
 * Chama uma função do Suricato. Devolve null sem a chave (PR de fork) ou quando a resposta não é
 * JSON; recusa vira erro.
 */
export async function chamar(funcao, corpo) {
  const { SURICATO_URL, SURICATO_PUBLISHABLE_KEY, SURICATO_SYNC_KEY } = process.env;
  if (!SURICATO_SYNC_KEY) {
    console.log("::warning::O segredo SURICATO_SYNC_KEY não está disponível; nada foi enviado ao Suricato.");
    return null;
  }
  const res = await fetch(`${SURICATO_URL}/rest/v1/rpc/${funcao}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: SURICATO_PUBLISHABLE_KEY,
      Authorization: `Bearer ${SURICATO_PUBLISHABLE_KEY}`,
    },
    body: JSON.stringify({ _repo: REPO, _key: SURICATO_SYNC_KEY, ...corpo }),
  });
  const texto = await res.text();
  if (!res.ok) throw new Error(`O Suricato recusou ${funcao} (${res.status}): ${texto}`);
  try {
    return JSON.parse(texto);
  } catch {
    console.log(`::warning::O Suricato aceitou ${funcao}, mas respondeu em formato inesperado: ${texto}`);
    return null;
  }
}
