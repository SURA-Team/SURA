// Modelo do cadastro e da edição de propriedades (TASK-ORG-012): etapas,
// máscaras, validação por etapa e conversão para o contrato.
//
// A validação daqui é a do formulário: roda a cada "Próximo" para bloquear o
// avanço e apontar o campo com erro. O servidor continua validando e responde
// `VALIDATION_ERROR` com `details.field` (ADR-011). Os textos seguem os frames
// da página SPEC 005 do Figma (PROP 05.03, 05.10 e 05.11), que valem sobre o
// Conteúdo e Mensagens de Estrutura Organizacional (SPEC-005, "Telas e frames").

import { ApiRequestError } from "@/services/http/errors";
import { MOCK_PHOTO_DESCRIPTION_MAX_LENGTH } from "@/services/mocks/fixtures/property-form-fixtures";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";
import {
  normalizeCnpj,
  normalizePhone,
  normalizePostalCode,
  toCnpjCharacters,
} from "@/services/validation/brazilian-formats";

export const PHOTO_DESCRIPTION_MAX_LENGTH = MOCK_PHOTO_DESCRIPTION_MAX_LENGTH;

export const PROPERTY_FIELD_MESSAGES = Object.freeze({
  required: "Preencha este campo.",
  invalidOption: "Escolha uma das opções.",
  email: "Informe um e-mail válido.",
  document: "Informe um CNPJ válido.",
  // PROP 05.10; a mesma mensagem vale no autocadastro (DEC-062 q1).
  zipCode: "Confira o CEP: são 8 números.",
  street: "Informe o logradouro.",
  phone: "Informe um telefone válido.",
  photoDescription: "A descrição pode ter até 500 caracteres.",
  photoPending: "Aguarde o envio da foto ou escolha outra.",
  documentTaken: "Este CNPJ já está cadastrado em outra propriedade.",
  // SPEC-013: recusa da lista em `managers` (vazia, mais de 5 ou sem exatamente
  // um principal). Texto provisório, à espera da UX/UI.
  managers: "Escolha de 1 a 5 responsáveis e marque o principal.",
  // Recusa de um item em `managers[<posição>].id`: o texto da seção 4.6 do
  // Conteúdo e Mensagens para o responsável recusado.
  invalidManager: "Escolha um responsável válido para a propriedade.",
  // Conferências rápidas da etapa Contato, antes de enviar (PROP 13.04 e 13.05).
  managersEmpty: "Escolha pelo menos um responsável.",
  managersPrimary: "Escolha quem será o responsável principal.",
  // Na edição, sem principal só depois de retirá-lo (PROP 13.12, RN-ORG-38).
  managersPrimaryRemoved: "Você retirou o responsável principal. Escolha o novo principal para salvar.",
});

/**
 * Aviso acima do formulário, conforme a quantidade de campos recusados:
 * "para continuar" no cadastro (PROP 05.03) e "para salvar" na edição
 * (PROP 05.34).
 */
export function getFormErrorNotice(errors, { action = "continuar" } = {}) {
  const count = Object.keys(errors ?? {}).length;

  if (count === 0) return null;
  return count === 1
    ? `Corrija o campo destacado para ${action}.`
    : `Corrija os campos destacados para ${action}.`;
}

export const PROPERTY_FORM_STEPS = Object.freeze([
  // Sem `status`: a situação não é escolhida no formulário (ADR-037).
  Object.freeze({ key: "data", label: "Dados", fields: ["name", "type", "document"] }),
  Object.freeze({
    key: "address",
    label: "Endereço",
    fields: ["zipCode", "stateCode", "city", "street", "number", "complement", "district"],
  }),
  Object.freeze({
    key: "contact",
    label: "Contato",
    fields: ["managers", "phone", "email", "notes"],
  }),
  // A etapa "Revisão" substitui a "Foto": a foto vira um bloco opcional dela
  // (DEC-082 q1; PROP 05.52 e 05.53; SPEC-005, FR-026).
  Object.freeze({ key: "review", label: "Revisão", fields: ["photo", "photoDescription"] }),
]);

/** Tempo estimado do cadastro, à direita de "Etapa X de 4" (PROP 05.01). */
export const PROPERTY_FORM_ESTIMATE = "cerca de 2 min";

/** Seções da edição: as mesmas etapas, salvas uma de cada vez. */
export const PROPERTY_EDIT_SECTIONS = Object.freeze([
  Object.freeze({ step: 0, key: "data", label: "Dados gerais" }),
  Object.freeze({ step: 1, key: "address", label: "Endereço" }),
  Object.freeze({ step: 2, key: "contact", label: "Contato" }),
  // Na edição, a foto continua sendo uma seção (PROP 05.33); os campos são os
  // da etapa "Revisão" do cadastro.
  Object.freeze({ step: 3, key: "photo", label: "Foto" }),
]);

export function findStepByField(field) {
  return PROPERTY_FORM_STEPS.findIndex((step) => step.fields.includes(field));
}

/**
 * "Revisar com a versão mais nova" (SPEC-005, D10; PROP 05.40): os valores da versão atual,
 * com os campos que o rascunho mudou em relação à versão aberta por cima. Todos
 * no formato do formulário (`toPropertyFormValues`).
 */
export function reviseOverCurrent(openedValues, currentValues, draftValues) {
  const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

  return Object.fromEntries(
    Object.keys(currentValues).map((field) => [
      field,
      same(draftValues[field], openedValues[field]) ? currentValues[field] : draftValues[field],
    ]),
  );
}

/** Os responsáveis comparados pelo conteúdo: quem e quem é o principal. */
function managersKey(managers) {
  return (managers ?? []).map((manager) => `${manager.id}:${manager.primary ? 1 : 0}`).join("|");
}

/** O que cada campo mostra ao revisar sobre a versão atual (HIST 12.25). */
export const REVISION_MARKS = Object.freeze({
  // A outra pessoa mudou o valor, e quem edita, não.
  CURRENT: "current",
  // O valor de quem edita ficou no lugar do atual.
  KEPT: "kept",
});

/** O valor do campo para comparar versões: a URL da foto muda a cada leitura. */
function revisionKey(field, value) {
  if (field === "managers") return managersKey(value);
  if (field === "photo") return value?.fileId ?? null;
  return value ?? null;
}

/**
 * "Revisar com a versão mais nova" (SPEC-012, história 4, cenário 4.3), a partir
 * das três versões: `values`, do `reviseOverCurrent`, e `marks`, os campos a
 * destacar (`{ [campo]: REVISION_MARKS }`). O campo que ninguém mudou fica de
 * fora de `marks`.
 *
 * Se a propriedade foi inativada enquanto isso, os responsáveis do rascunho não
 * entram: ela fica sem nenhum (RN-ORG-21), o campo sai da tela, e o servidor
 * recusaria a lista.
 */
export function buildRevision(openedValues, currentValues, editedValues) {
  const marks = {};
  const draftValues =
    currentValues.status === PROPERTY_STATUS.INACTIVE
      ? { ...editedValues, managers: openedValues.managers }
      : editedValues;

  for (const field of Object.keys(currentValues)) {
    const opened = revisionKey(field, openedValues[field]);
    const current = revisionKey(field, currentValues[field]);
    const draft = revisionKey(field, draftValues[field]);

    if (draft !== opened && draft !== current) marks[field] = REVISION_MARKS.KEPT;
    else if (current !== opened) marks[field] = REVISION_MARKS.CURRENT;
  }

  return { values: reviseOverCurrent(openedValues, currentValues, draftValues), marks };
}

/** Os destaques que ainda valem: o campo mexido durante a revisão perde o dele. */
export function getRevisionMarks(revision, values) {
  return Object.fromEntries(
    Object.entries(revision?.marks ?? {}).filter(
      ([field]) => revisionKey(field, values[field]) === revisionKey(field, revision.values[field]),
    ),
  );
}

/** Se algum campo da etapa difere do que está gravado. */
export function hasStepChanges(stepIndex, values, savedValues) {
  const fields = PROPERTY_FORM_STEPS[stepIndex]?.fields ?? [];

  return fields.some((field) =>
    field === "managers"
      ? managersKey(values.managers) !== managersKey(savedValues.managers)
      : values[field] !== savedValues[field],
  );
}

/**
 * O que a edição envia ao salvar uma seção: o que está gravado, com os campos
 * dessa seção por cima. `updateProperty` substitui os dados editáveis inteiros.
 */
export function mergeStepValues(stepIndex, values, savedValues) {
  const fields = PROPERTY_FORM_STEPS[stepIndex]?.fields ?? [];
  const merged = { ...savedValues };

  fields.forEach((field) => {
    merged[field] = values[field];
  });

  return merged;
}

export const INITIAL_PROPERTY_FORM_VALUES = Object.freeze({
  name: "",
  type: "",
  document: "",
  // Só para mostrar na edição: a situação não vai no envio (ADR-037).
  status: PROPERTY_STATUS.ACTIVE,
  zipCode: "",
  stateCode: "",
  city: "",
  // Campos separados que compõem `addressLine` (seção 5.2.1;
  // `composeAddressLine`).
  street: "",
  number: "",
  complement: "",
  district: "",
  // `addressLine` como veio do servidor: sem mudança nos campos do endereço, é
  // ele que volta no `PUT`, sem recompor o texto.
  savedAddressLine: "",
  // O `addressLine` gravado que não passou na ida e volta (`separateAddressLine`),
  // mostrado como referência na seção Endereço; vazio quando foi separado.
  addressReference: "",
  // Responsáveis da propriedade (SPEC-013): `{ id, name?, primary }`, de 1 a 5,
  // com um principal. Só o identificador e o principal vão ao servidor.
  managers: Object.freeze([]),
  phone: "",
  email: "",
  notes: "",
  // `{ fileId, uri, name?, sizeBytes?, isCurrent? }`: a foto já enviada ao
  // Serviço de Arquivos (ADR-015). `uri` é só para a pré-visualização.
  photo: null,
  photoDescription: "",
});

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function digitsOf(value) {
  return String(value ?? "").replace(/\D/g, "");
}

/**
 * XX.XXX.XXX/XXXX-XX, com números e letras maiúsculas: o CNPJ pode ter letras
 * nas 12 primeiras posições (SPEC-021, pesquisa D9).
 */
export function maskDocument(value) {
  const characters = toCnpjCharacters(value).slice(0, 14);

  return characters
    .replace(/^([0-9A-Z]{2})([0-9A-Z])/, "$1.$2")
    .replace(/^([0-9A-Z]{2})\.([0-9A-Z]{3})([0-9A-Z])/, "$1.$2.$3")
    .replace(/\.([0-9A-Z]{3})([0-9A-Z])/, ".$1/$2")
    .replace(/([0-9A-Z]{4})([0-9A-Z])/, "$1-$2");
}

/** 00000-000 */
export function maskZipCode(value) {
  const digits = digitsOf(value).slice(0, 8);

  return digits.replace(/^(\d{5})(\d)/, "$1-$2");
}

/**
 * Dígitos do telefone sem o código do país. Só o "+55" é tratado como código
 * do país; sem o "+", o "55" é DDD (SPEC-021, US2, cenário 3).
 * Enquanto a pessoa digita "+", "+5" ou "+55", devolve `null` para a máscara
 * manter o que foi digitado.
 */
function nationalPhoneDigits(value) {
  const text = String(value ?? "").trim();
  const digits = digitsOf(text);

  if (!text.startsWith("+")) return digits;
  if ("55".startsWith(digits)) return null;
  return digits.startsWith("55") ? digits.slice(2) : digits;
}

/** (00) 0000-0000 ou (00) 00000-0000; aceita o prefixo +55. */
export function maskPhone(value) {
  const national = nationalPhoneDigits(value);
  if (national === null) return `+${digitsOf(value)}`;

  const digits = national.slice(0, 11);

  if (digits.length <= 2) return digits.replace(/^(\d{1,2})/, "($1");

  const isMobile = digits.length > 10;
  const localPattern = isMobile ? /^(\d{2})(\d{5})(\d{0,4})/ : /^(\d{2})(\d{4})(\d{0,4})/;

  return digits
    .replace(localPattern, "($1) $2-$3")
    .replace(/^(\d{2})(\d+)$/, "($1) $2")
    .replace(/-$/, "");
}

/**
 * `addressLine` do contrato a partir dos campos separados, no formato
 * `<logradouro>, <número>, <complemento> — <bairro>` da seção 5.2.1, sem as
 * partes vazias: "Avenida Central, 120 — Centro".
 */
export function composeAddressLine({ street, number, complement, district }) {
  const line = [street, number, complement]
    .map((part) => String(part ?? "").trim())
    .filter(Boolean)
    .join(", ");
  const neighborhood = String(district ?? "").trim();

  return neighborhood ? `${line} — ${neighborhood}` : line;
}

const EMPTY_ADDRESS_FIELDS = Object.freeze({
  street: "",
  number: "",
  complement: "",
  district: "",
});

/**
 * Campos separados a partir do `addressLine` gravado, ou `null` quando o texto
 * não segue o formato de `composeAddressLine`, como os endereços gravados antes
 * dos campos separados (SPEC-005, D7). Texto vazio volta com os campos vazios.
 *
 * O Número é opcional (`RN-ORG-198`; FR-011): "Rua Bento Viana — Batel" volta
 * só com o logradouro e o bairro. Sem vírgula e sem o " — " do bairro, como
 * "Rodovia BR-101 km 20", o texto não é separado: pode ser um endereço antigo
 * inteiro, e não vai para Logradouro (D7). Sem número e com complemento, o
 * texto composto ("Rua X, Bloco B — Centro") volta com o complemento no campo
 * Número; a ida e volta continua exata.
 */
export function splitAddressLine(addressLine) {
  const text = String(addressLine ?? "").trim();
  if (!text) return { ...EMPTY_ADDRESS_FIELDS };

  const separator = text.lastIndexOf(" — ");
  const line = separator >= 0 ? text.slice(0, separator) : text;
  const district = separator >= 0 ? text.slice(separator + 3).trim() : "";
  const [street, number, ...complement] = line.split(",").map((part) => part.trim());
  // Travessão ou hífen solto no logradouro ou no número, ou travessão no
  // complemento, é formato antigo, como "R. Bento Viana, 1250 – Batel". O
  // hífen no complemento é do próprio texto: "Bloco B - Apto 3".
  const hasLooseDash =
    [street, number].some((part) => /\s[–—-]\s/.test(part ?? "")) ||
    complement.some((part) => /\s[–—]\s/.test(part));

  const hasNumberOrDistrict = Boolean(number) || separator >= 0;

  if (!street || !hasNumberOrDistrict || hasLooseDash || complement.some((part) => !part)) {
    return null;
  }

  return { street, number: number ?? "", complement: complement.join(", "), district };
}

/**
 * Regra de ida e volta da edição (SPEC-005, D7; FR-012): o `addressLine`
 * gravado é separado nos quatro campos só quando `splitAddressLine` o reconhece
 * e `composeAddressLine` devolve exatamente o mesmo texto. Fora disso, os
 * campos ficam vazios e o texto vai em `addressReference`, para a seção
 * Endereço mostrá-lo; ele só é substituído quando a seção Endereço é salva.
 */
export function separateAddressLine(addressLine) {
  const text = String(addressLine ?? "");
  const fields = splitAddressLine(text);

  if (fields && composeAddressLine(fields) === text) {
    return { ...fields, addressReference: "" };
  }

  return { ...EMPTY_ADDRESS_FIELDS, addressReference: text };
}

// Lista de responsáveis da propriedade (SPEC-013, T024). O aplicativo só monta
// a lista e deixa de oferecer a adição com 5; o servidor confere tudo
// (constituição, princípio VIII). Cada função devolve uma lista nova.

/** Até 5 responsáveis por propriedade (FR-011), como o servidor. */
export const PROPERTY_MANAGERS_LIMIT = 5;

/** Se ainda cabe outro responsável: "Adicionar responsável" (cenário 2.7). */
export function canAddPropertyManager(managers) {
  return (managers ?? []).length < PROPERTY_MANAGERS_LIMIT;
}

/**
 * Acrescenta a pessoa escolhida em `listPropertyManagers`. A primeira é o
 * principal (RN-ORG-35); as seguintes entram como adicionais (RN-ORG-36). Quem
 * já está na lista não se repete, e com 5 nada muda.
 */
export function addPropertyManager(managers, person) {
  const current = managers ?? [];

  if (!person?.id || !canAddPropertyManager(current)) return current;
  if (current.some((manager) => manager.id === person.id)) return current;

  return [
    ...current,
    {
      id: person.id,
      ...(person.name ? { name: person.name } : {}),
      primary: current.length === 0,
      ...linkNamesOf(person),
    },
  ];
}

/** Cargo e propriedade do vínculo, só quando vieram (SPEC-013, research D10). */
function linkNamesOf({ jobTitleName, linkPropertyName }) {
  return {
    ...(jobTitleName ? { jobTitleName } : {}),
    ...(linkPropertyName ? { linkPropertyName } : {}),
  };
}

/**
 * Marca o principal. O anterior continua como adicional, na mesma edição
 * (RN-ORG-37 e SC-004).
 */
export function setPrimaryPropertyManager(managers, id) {
  return (managers ?? []).map((manager) => ({ ...manager, primary: manager.id === id }));
}

/**
 * Retira o responsável. Quem sobra sozinho é o principal (RN-ORG-35); sem o
 * principal e com outros restantes, ninguém é promovido: quem edita escolhe
 * (RN-ORG-38).
 */
export function removePropertyManager(managers, id) {
  const remaining = (managers ?? []).filter((manager) => manager.id !== id);

  return remaining.length === 1 ? [{ ...remaining[0], primary: true }] : remaining;
}

/** `PropertyManagerInput` do contrato: só `id` e `primary`, sem o nome. */
export function toPropertyManagersInput(managers) {
  return (managers ?? []).map(({ id, primary }) => ({ id, primary: Boolean(primary) }));
}

/**
 * Valores do formulário a partir de uma `Property` do contrato. As máscaras são
 * reaplicadas porque o contrato guarda CNPJ, CEP e telefone sem máscara.
 */
export function toPropertyFormValues(property) {
  if (!property) return { ...INITIAL_PROPERTY_FORM_VALUES };

  return {
    ...INITIAL_PROPERTY_FORM_VALUES,
    name: property.name ?? "",
    type: property.type ?? "",
    document: maskDocument(property.document),
    status: property.status ?? "",
    zipCode: maskZipCode(property.zipCode),
    stateCode: property.stateCode ?? "",
    city: property.city ?? "",
    ...separateAddressLine(property.addressLine),
    savedAddressLine: property.addressLine ?? "",
    managers: (property.managers ?? []).map(({ id, name, primary, ...link }) => ({
      id,
      ...(name ? { name } : {}),
      primary: Boolean(primary),
      ...linkNamesOf(link),
    })),
    phone: maskPhone(property.phone),
    email: property.email ?? "",
    notes: property.notes ?? "",
    photo: property.photoFileId
      ? { fileId: property.photoFileId, uri: property.photoUrl ?? null, isCurrent: true }
      : null,
    photoDescription: property.photoDescription ?? "",
  };
}

function optionalText(value) {
  const text = String(value ?? "").trim();
  return text ? text : undefined;
}

/**
 * `addressLine` a enviar: o gravado, quando Logradouro, Número, Complemento e
 * Bairro continuam os que vieram dele, para que salvar outra seção não
 * reescreva o texto; o composto, quando a seção Endereço os alterou
 * (SPEC-005, D7; tabela "Salvar" da seção 1 das regras do aplicativo).
 */
function addressLineOf(values) {
  const saved = values.savedAddressLine;
  const original = separateAddressLine(saved);
  const unchanged = Object.keys(EMPTY_ADDRESS_FIELDS).every(
    (field) => String(values[field] ?? "").trim() === original[field],
  );

  return saved && unchanged ? saved : composeAddressLine(values);
}

/**
 * Campos comuns a `PropertyInput` e `PropertyUpdateInput`, sem os vazios. Sem
 * `status`: a propriedade nasce Ativa e só muda por inativar e reativar, e o
 * servidor recusa a situação no envio (ADR-037).
 */
function toEditableInput(values) {
  const input = {
    name: values.name.trim(),
    document: toCnpjCharacters(values.document),
    zipCode: digitsOf(values.zipCode),
    stateCode: values.stateCode,
    city: values.city.trim(),
    addressLine: addressLineOf(values),
    // A propriedade inativa vai sem `managers` (RN-ORG-21); na ativa, a lista
    // vazia é barrada antes, pela validação da etapa.
    managers: values.managers?.length ? toPropertyManagersInput(values.managers) : undefined,
    phone: optionalText(digitsOf(values.phone)),
    email: optionalText(values.email),
    notes: optionalText(values.notes),
    photoFileId: values.photo?.fileId ?? undefined,
    photoDescription: values.photo ? optionalText(values.photoDescription) : undefined,
  };

  return Object.fromEntries(
    Object.entries(input).filter(([, value]) => value !== undefined),
  );
}

/** Corpo do `createProperty` (`PropertyInput`). */
export function toPropertyInput(values) {
  return { type: values.type, ...toEditableInput(values) };
}

/**
 * Corpo do `updateProperty` (`PropertyUpdateInput`). Nunca leva `type`, que é
 * imutável e recusado com 400 (ADR-017). Sem `photoFileId`, a foto é removida.
 */
export function toPropertyUpdateInput(values) {
  return toEditableInput(values);
}

const STEP_VALIDATORS = [
  function validateDataStep(values) {
    const errors = {};

    if (!values.name.trim()) errors.name = PROPERTY_FIELD_MESSAGES.required;
    if (!values.type) errors.type = PROPERTY_FIELD_MESSAGES.invalidOption;
    // Dígito verificador e CNPJ com letras, como o servidor (SPEC-021).
    if (!values.document.trim()) errors.document = PROPERTY_FIELD_MESSAGES.required;
    else if (!normalizeCnpj(values.document).ok) {
      errors.document = PROPERTY_FIELD_MESSAGES.document;
    }

    return errors;
  },
  function validateAddressStep(values) {
    const errors = {};

    // CEP com 8 dígitos, com ou sem máscara, como o servidor (SPEC-021).
    if (!values.zipCode.trim()) errors.zipCode = PROPERTY_FIELD_MESSAGES.required;
    else if (!normalizePostalCode(values.zipCode).ok) {
      errors.zipCode = PROPERTY_FIELD_MESSAGES.zipCode;
    }
    if (!values.stateCode) errors.stateCode = PROPERTY_FIELD_MESSAGES.invalidOption;
    if (!values.city.trim()) errors.city = PROPERTY_FIELD_MESSAGES.required;
    // Só o Logradouro é obrigatório; Número, Complemento e Bairro são
    // opcionais (RN-ORG-198; SPEC-005, FR-011). O PROP 05.11 desenha o Número
    // como obrigatório, mas vale a regra; a divergência foi levada à UX/UI.
    if (!values.street.trim()) errors.street = PROPERTY_FIELD_MESSAGES.street;

    return errors;
  },
  function validateContactStep(values) {
    const errors = {};
    const email = values.email.trim();

    // Responsável obrigatório desde o cadastro (RN-ORG-32 e RN-ORG-198), exceto
    // na propriedade inativa, que fica sem responsáveis (RN-ORG-21), e um
    // principal quando há dois ou mais (RN-ORG-34; PROP 13.04 e 13.05). É só a
    // resposta rápida: o servidor confere a lista (SPEC-013, constituição, VIII).
    if (values.status !== PROPERTY_STATUS.INACTIVE) {
      const managers = values.managers ?? [];

      if (managers.length === 0) {
        errors.managers = PROPERTY_FIELD_MESSAGES.managersEmpty;
      } else if (managers.filter((manager) => manager.primary).length !== 1) {
        errors.managers = PROPERTY_FIELD_MESSAGES.managersPrimary;
      }
    }
    // Opcional; quando preenchido, com DDD da lista e o 9 do celular (SPEC-021).
    if (values.phone.trim() && !normalizePhone(values.phone).ok) {
      errors.phone = PROPERTY_FIELD_MESSAGES.phone;
    }
    if (email.length > 0 && !EMAIL_PATTERN.test(email)) {
      errors.email = PROPERTY_FIELD_MESSAGES.email;
    }

    return errors;
  },
  // Etapa "Revisão" do cadastro e seção Foto da edição: só a foto é conferida.
  function validateReviewStep(values) {
    const errors = {};

    if (values.photo && !values.photo.fileId) {
      errors.photo = PROPERTY_FIELD_MESSAGES.photoPending;
    }
    if (values.photoDescription.length > PHOTO_DESCRIPTION_MAX_LENGTH) {
      errors.photoDescription = PROPERTY_FIELD_MESSAGES.photoDescription;
    }

    return errors;
  },
];

/** Erros da etapa informada, no formato `{ campo: mensagem }`. */
export function validatePropertyFormStep(stepIndex, values) {
  return STEP_VALIDATORS[stepIndex]?.(values) ?? {};
}

/** Índice da primeira etapa com erro, ou `-1` quando o formulário é válido. */
export function findFirstInvalidStep(values) {
  return STEP_VALIDATORS.findIndex(
    (validator) => Object.keys(validator(values)).length > 0,
  );
}

export const PROPERTY_OFFLINE_MESSAGE =
  "Sem internet. Suas mudanças continuam aqui e podem ser salvas quando a internet voltar.";

// Campo do contrato -> campo do formulário, para apontar o erro do servidor.
// `addressLine` é composto dos campos separados; a recusa aponta Logradouro.
const FORM_FIELD_BY_API_FIELD = Object.freeze({ photoFileId: "photo", addressLine: "street" });
const SELECT_FIELDS = Object.freeze(["type", "stateCode"]);
// `managers[<posição>].id`: o item recusado da lista de responsáveis.
const MANAGER_ITEM_FIELD = /^managers\[\d+\]\.id$/;

/**
 * Mensagem da lista de responsáveis para o campo recusado pelo servidor, ou
 * `null` quando o campo não é dela (SPEC-013, research D3). Serve ao
 * formulário e ao pop-up de reativação.
 */
export function getManagersFieldMessage(apiField) {
  if (apiField === "managers") return PROPERTY_FIELD_MESSAGES.managers;
  if (MANAGER_ITEM_FIELD.test(apiField ?? "")) return PROPERTY_FIELD_MESSAGES.invalidManager;
  return null;
}
const FIELD_FORMAT_MESSAGES = Object.freeze({
  document: PROPERTY_FIELD_MESSAGES.document,
  zipCode: PROPERTY_FIELD_MESSAGES.zipCode,
  phone: PROPERTY_FIELD_MESSAGES.phone,
  email: PROPERTY_FIELD_MESSAGES.email,
  street: PROPERTY_FIELD_MESSAGES.street,
  photoDescription: PROPERTY_FIELD_MESSAGES.photoDescription,
});

/**
 * Traduz a recusa do servidor para o formulário:
 *
 * - `PROPERTY_ALREADY_EXISTS` aponta o CNPJ (PROP 02.7);
 * - `VALIDATION_ERROR` com `details.field` aponta o campo;
 * - o resto vira uma mensagem geral.
 *
 * Devolve `{ field, fieldMessage, message }`.
 */
export function readSubmitError(error) {
  if (!(error instanceof ApiRequestError)) {
    return { message: "Não foi possível salvar. Tente novamente." };
  }

  if (error.code === "PROPERTY_ALREADY_EXISTS") {
    return { field: "document", fieldMessage: PROPERTY_FIELD_MESSAGES.documentTaken };
  }

  if (error.code === "VALIDATION_ERROR") {
    const apiField = error.details?.field;
    const managersMessage = getManagersFieldMessage(apiField);

    if (managersMessage) return { field: "managers", fieldMessage: managersMessage };

    const field = FORM_FIELD_BY_API_FIELD[apiField] ?? apiField;

    if (field && findStepByField(field) >= 0) {
      return {
        field,
        fieldMessage:
          FIELD_FORMAT_MESSAGES[field] ??
          (SELECT_FIELDS.includes(field)
            ? PROPERTY_FIELD_MESSAGES.invalidOption
            : PROPERTY_FIELD_MESSAGES.required),
      };
    }

    return { message: "Confira os campos preenchidos e tente de novo." };
  }

  if (error.status === 0) {
    // PROP 05.43: sem conexão, nada foi enviado e o formulário continua igual.
    return { message: PROPERTY_OFFLINE_MESSAGE };
  }

  return { message: "Não foi possível salvar. Tente novamente." };
}
