/* global jest */
// Ambiente dos testes do rascunho (SPEC-014): SecureStore, sistema de arquivos
// e UUID em memória, e um `renderHook` sobre o react-test-renderer. Fica fora de
// `__tests__/` para o Jest não o tratar como teste.
const React = require("react");
const { act, create } = require("react-test-renderer");

const secureValues = new Map();
const files = new Map();
const flags = { failWrites: false, failCopy: false, uuid: 0 };

const secureStoreMock = {
  WHEN_UNLOCKED_THIS_DEVICE_ONLY: "WHEN_UNLOCKED_THIS_DEVICE_ONLY",
  setItemAsync: jest.fn(async (key, value) => {
    if (flags.failWrites) throw new Error("Keystore indisponível");
    secureValues.set(key, value);
  }),
  getItemAsync: jest.fn(async (key) => secureValues.get(key) ?? null),
  deleteItemAsync: jest.fn(async (key) => {
    secureValues.delete(key);
  }),
};

function join(base, segments) {
  const root = typeof base === "string" ? base : base.uri;
  return [root.replace(/\/$/, ""), ...segments].join("/");
}

class File {
  constructor(base, ...segments) {
    this.uri = segments.length ? join(base, segments) : base;
  }

  get exists() {
    return files.has(this.uri);
  }

  async copy(destination) {
    if (flags.failCopy) throw new Error("ENOSPC");
    if (!files.has(this.uri)) throw new Error("not found");
    files.set(destination.uri, files.get(this.uri));
  }

  delete() {
    files.delete(this.uri);
  }

  create() {
    files.set(this.uri, "");
  }

  async write(content) {
    files.set(this.uri, content);
  }
}

class Directory {
  constructor(base, ...segments) {
    this.uri = join(base, segments);
  }

  get exists() {
    return [...files.keys()].some((uri) => uri.startsWith(`${this.uri}/`));
  }

  get name() {
    return this.uri.split("/").pop();
  }

  create() {}

  // Subpastas imediatas que têm arquivo.
  list() {
    const prefix = `${this.uri}/`;
    const names = new Set(
      [...files.keys()]
        .filter((uri) => uri.startsWith(prefix) && uri.slice(prefix.length).includes("/"))
        .map((uri) => uri.slice(prefix.length).split("/")[0]),
    );
    return [...names].map((name) => new Directory(this, name));
  }

  delete() {
    [...files.keys()]
      .filter((uri) => uri.startsWith(`${this.uri}/`))
      .forEach((uri) => files.delete(uri));
  }
}

const fileSystemMock = { File, Directory, Paths: { cache: { uri: "file:///cache" }, document: { uri: "file:///document" } } };

const cryptoMock = {
  randomUUID: () => {
    flags.uuid += 1;
    return `uuid-${flags.uuid}`;
  },
};

// Os cinco tipos ligados: a lista real começa vazia até o parecer (D12).
const enabledConfigMock = {
  DRAFT_CONFIG: Object.freeze({
    validityDays: 7,
    keepFileCopies: true,
    enabledFormTypes: Object.freeze([
      "property",
      "sector",
      "jobTitle",
      "fileUpload",
      "invitation",
    ]),
  }),
};

function resetDraftEnv() {
  secureValues.clear();
  files.clear();
  flags.failWrites = false;
  flags.failCopy = false;
  flags.uuid = 0;
}

/** Arquivo escolhido no seletor (formato de `toSelectedFile`), já no aparelho. */
function pickedFile(name, contentType = "application/pdf") {
  const uri = `file:///picker/${name}`;
  files.set(uri, `bytes de ${name}`);
  return { uri, fileName: name, contentType, sizeBytes: 1024 };
}

/** Apaga do cache as cópias do rascunho cujo nome original está na lista. */
function removeCopies(storedDraftAttachments, names) {
  storedDraftAttachments
    .filter((attachment) => names.includes(attachment.fileName))
    .forEach((attachment) => files.delete(attachment.localUri));
}

function storedDraft(userId, formType) {
  const parts = [];
  for (let part = 0; secureValues.has(`sura.draft.${userId}.${formType}.${part}`); part += 1) {
    parts.push(secureValues.get(`sura.draft.${userId}.${formType}.${part}`));
  }
  return parts.length ? JSON.parse(parts.join("")) : null;
}

function writeStoredDraft(draft) {
  const json = JSON.stringify({ version: 1, ...draft });
  secureValues.set(`sura.draft.${draft.userId}.${draft.formType}.0`, json);
  const index = JSON.parse(secureValues.get("sura.drafts.index") ?? "[]").filter(
    (entry) => !(entry.userId === draft.userId && entry.formType === draft.formType),
  );
  secureValues.set(
    "sura.drafts.index",
    JSON.stringify([
      ...index,
      { userId: draft.userId, formType: draft.formType, parts: 1, updatedAt: draft.updatedAt },
    ]),
  );
}

// Espera as gravações encadeadas (fila do armazenamento, cópias e escrita das
// partes), que o formulário dispara sem esperar, como no `onBlur`.
async function flush() {
  await act(async () => {
    for (let tick = 0; tick < 20; tick += 1) {
      await new Promise((resolve) => setTimeout(resolve, 0));
    }
  });
}

const mounted = new Set();

/** Desmonta os ganchos que o teste deixou montados (cronômetros dos avisos). */
async function unmountAll() {
  for (const renderer of mounted) {
    await act(async () => renderer.unmount());
  }
  mounted.clear();
}

/** Monta o gancho e devolve o resultado mais recente. */
async function renderHook(useHook, props) {
  const result = { current: null };
  let renderer;

  function Probe(probeProps) {
    result.current = useHook(probeProps);
    return null;
  }

  await act(async () => {
    renderer = create(React.createElement(Probe, props));
  });
  mounted.add(renderer);
  await flush();

  return {
    result,
    async unmount() {
      if (!mounted.delete(renderer)) return;
      await act(async () => renderer.unmount());
    },
  };
}

/** Executa uma ação do gancho dentro de `act` e espera as gravações. */
async function run(action) {
  let value;
  await act(async () => {
    value = await action();
  });
  await flush();
  return value;
}

module.exports = {
  cryptoMock,
  enabledConfigMock,
  files,
  fileSystemMock,
  flags,
  flush,
  pickedFile,
  removeCopies,
  renderHook,
  resetDraftEnv,
  run,
  secureStoreMock,
  secureValues,
  storedDraft,
  unmountAll,
  writeStoredDraft,
};
