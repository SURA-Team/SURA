// Modelo do cadastro de propriedades: etapas, mascaras e validacao por etapa.
//
// A validacao daqui e a do formulario: roda a cada "Proximo" para bloquear o
// avanco e apontar o campo com erro. Ela nao substitui a validacao do servico
// (`createProperty`), que continua sendo a regra de negocio e responde com
// `ApiRequestError` como o backend real responderia.

import { ApiRequestError } from "@/services/http/errors";
import { MOCK_PHOTO_DESCRIPTION_MAX_LENGTH } from "@/services/mocks/fixtures/property-form-fixtures";
import { isAdmin } from "@/services/permissions/permissions-service";
import { PROPERTY_STATUS } from "@/services/properties/properties-service";

export const PHOTO_DESCRIPTION_MAX_LENGTH = MOCK_PHOTO_DESCRIPTION_MAX_LENGTH;

export const PROPERTY_FORM_STEPS = Object.freeze([
  Object.freeze({ key: "data", label: "Dados", fields: ["name", "type", "document", "status"] }),
  Object.freeze({ key: "address", label: "Endereço", fields: ["zipCode", "state", "city", "addressLine"] }),
  Object.freeze({
    key: "contact",
    label: "Contato",
    fields: ["managerId", "managerQuery", "managerName", "phone", "email", "notes"],
  }),
  Object.freeze({ key: "photo", label: "Foto", fields: ["photo", "photoDescription"] }),
]);

/**
 * Status que o usuário pode escolher **no cadastro**.
 *
 * Nascer inativa é privilégio de administrador: poder criar propriedades não
 * basta, então o RH cadastra, mas só como ativa ou em implantação. Papéis
 * ausentes ou em formato inesperado contam como não administrador.
 *
 * Devolve sempre uma lista nova: a recebida do serviço é congelada e
 * compartilhada.
 */
export function filterStatusOptionsForRoles(statusOptions = [], roles) {
  if (isAdmin(roles)) return [...statusOptions];

  return statusOptions.filter(
    (option) => option.value !== PROPERTY_STATUS.INACTIVE,
  );
}

/**
 * Status que o usuário pode escolher **na edição**, qualquer que seja o papel.
 *
 * Inativar não se faz pelo formulário: é a ação "Inativar" da tela de detalhes,
 * que tem o seu próprio fluxo. Desativar uma unidade no meio de uma correção de
 * telefone seria um efeito colateral escondido dentro de "Salvar alterações".
 *
 * "Inativa" continua na lista quando esse já é o status gravado — é o valor
 * selecionado, e tirá-lo deixaria o seletor vazio e obrigaria a reativar a
 * propriedade só para poder corrigir qualquer outro campo. Reativar, esse sim,
 * o formulário permite.
 *
 * @param {string} [currentStatus] status já gravado na propriedade em edição.
 */
export function filterStatusOptionsForEditing(statusOptions = [], currentStatus) {
  if (currentStatus === PROPERTY_STATUS.INACTIVE) return [...statusOptions];

  return statusOptions.filter(
    (option) => option.value !== PROPERTY_STATUS.INACTIVE,
  );
}

/**
 * Se salvar com este status tira a propriedade da inatividade.
 *
 * Devolver uma unidade ao ar tem consequências fora do cadastro — ela volta à
 * listagem, aos relatórios e à escala de quem depende dela —, então a edição
 * pede confirmação antes de fazê-lo. Manter o status ou mexer entre "ativa" e
 * "em implantação" não é reativação e passa direto.
 */
export function isReactivation(currentStatus, nextStatus) {
  return (
    currentStatus === PROPERTY_STATUS.INACTIVE &&
    nextStatus !== PROPERTY_STATUS.INACTIVE
  );
}

/** Etapa que contém o campo informado, ou `-1` quando ele não é do formulário. */
export function findStepByField(field) {
  return PROPERTY_FORM_STEPS.findIndex((step) => step.fields.includes(field));
}

/**
 * Seções da edição. São as mesmas etapas do cadastro — os campos e a validação
 * de cada uma não mudam —, só que escolhidas uma por vez e salvas em separado.
 */
export const PROPERTY_EDIT_SECTIONS = Object.freeze([
  Object.freeze({ step: 0, key: "data", label: "Dados gerais" }),
  Object.freeze({ step: 1, key: "address", label: "Endereço" }),
  Object.freeze({ step: 2, key: "contact", label: "Contato" }),
  Object.freeze({ step: 3, key: "photo", label: "Foto" }),
]);

/**
 * Se algum campo da etapa difere do que está gravado.
 *
 * A comparação é por identidade: a foto atual é o mesmo objeto enquanto não for
 * trocada nem removida, e os demais campos são texto.
 */
export function hasStepChanges(stepIndex, values, savedValues) {
  const fields = PROPERTY_FORM_STEPS[stepIndex]?.fields ?? [];

  return fields.some((field) => values[field] !== savedValues[field]);
}

/**
 * O que a edição envia ao salvar uma seção: o que está gravado, com os campos
 * dessa seção por cima.
 *
 * O serviço grava a propriedade inteira, então as demais seções precisam ir
 * junto — mas sempre como estão gravadas, para que salvar o endereço nunca leve
 * de carona algo digitado em outra seção.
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
  status: "active",
  zipCode: "",
  state: "",
  city: "",
  addressLine: "",
  managerId: "",
  // O texto do campo de busca e o nome de quem foi escolhido são coisas
  // distintas: só `managerId` identifica o responsável, e texto solto não vale.
  managerQuery: "",
  managerName: "",
  phone: "",
  email: "",
  notes: "",
  photo: null,
  photoDescription: "",
});

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function digitsOf(value) {
  return String(value ?? "").replace(/\D/g, "");
}

/** 00.000.000/0000-00 */
export function maskDocument(value) {
  const digits = digitsOf(value).slice(0, 14);

  return digits
    .replace(/^(\d{2})(\d)/, "$1.$2")
    .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
    .replace(/\.(\d{3})(\d)/, ".$1/$2")
    .replace(/(\d{4})(\d)/, "$1-$2");
}

/** 00000-000 */
export function maskZipCode(value) {
  const digits = digitsOf(value).slice(0, 8);

  return digits.replace(/^(\d{5})(\d)/, "$1-$2");
}

/** (00) 0000-0000 ou (00) 00000-0000 */
export function maskPhone(value) {
  const digits = digitsOf(value).slice(0, 11);

  if (digits.length <= 2) return digits.replace(/^(\d{1,2})/, "($1");

  const isMobile = digits.length > 10;
  const localPattern = isMobile ? /^(\d{2})(\d{5})(\d{0,4})/ : /^(\d{2})(\d{4})(\d{0,4})/;

  return digits
    .replace(localPattern, "($1) $2-$3")
    .replace(/^(\d{2})(\d+)$/, "($1) $2")
    .replace(/-$/, "");
}

/**
 * Valores iniciais do formulário para editar uma propriedade que já existe.
 *
 * O responsável aparece duas vezes de propósito: `managerQuery` é o texto que o
 * campo de busca mostra e `managerId` é o que identifica a pessoa. Sem os dois, o
 * campo abriria vazio ou mostraria um nome sem valer como escolha.
 *
 * A foto entra marcada como a atual. Enquanto ela não for trocada nem removida,
 * o serviço mantém a imagem que já está gravada — o formulário não tem como
 * reenviar o que nunca saiu do servidor.
 *
 * As máscaras são reaplicadas porque o que vem do serviço pode estar em formato
 * cru, como o telefone só com dígitos.
 */
export function toPropertyFormValues(property) {
  if (!property) return { ...INITIAL_PROPERTY_FORM_VALUES };

  const hasPhoto = Boolean(property.photoKey || property.photoUri);

  return {
    ...INITIAL_PROPERTY_FORM_VALUES,
    name: property.name ?? "",
    type: property.type ?? "",
    document: maskDocument(property.document),
    status: property.status ?? "",
    zipCode: maskZipCode(property.zipCode),
    // A listagem guarda a sigla em `stateCode`; `state` é o nome por extenso, que
    // não é o valor da opção.
    state: property.stateCode ?? "",
    city: property.city ?? "",
    addressLine: property.addressLine ?? "",
    managerId: property.managerId ?? "",
    managerQuery: property.managerName ?? "",
    managerName: property.managerName ?? "",
    phone: maskPhone(property.phone),
    email: property.email ?? "",
    notes: property.notes ?? "",
    photo: hasPhoto
      ? {
          isCurrent: true,
          key: property.photoKey ?? null,
          uri: property.photoUri ?? null,
        }
      : null,
    photoDescription: property.photoDescription ?? "",
  };
}

const STEP_VALIDATORS = [
  function validateDataStep(values) {
    const errors = {};

    if (!values.name.trim()) errors.name = "Informe o nome da propriedade.";
    if (!values.type) errors.type = "Selecione o tipo de propriedade.";
    if (digitsOf(values.document).length !== 14) {
      errors.document = "Informe um CNPJ com 14 dígitos.";
    }
    if (!values.status) errors.status = "Selecione o status.";

    return errors;
  },
  function validateAddressStep(values) {
    const errors = {};

    if (digitsOf(values.zipCode).length !== 8) {
      errors.zipCode = "Informe um CEP com 8 dígitos.";
    }
    if (!values.state) errors.state = "Selecione o estado.";
    if (!values.city.trim()) errors.city = "Informe a cidade.";
    if (!values.addressLine.trim()) {
      errors.addressLine = "Informe o endereço completo.";
    }

    return errors;
  },
  function validateContactStep(values) {
    const errors = {};
    const phoneDigits = digitsOf(values.phone);
    const email = values.email.trim();

    // Texto digitado não identifica ninguém: só vale o que veio de uma sugestão
    // escolhida. Por isso a mensagem muda conforme o campo esteja vazio ou
    // preenchido com um nome que ficou pelo caminho.
    if (!values.managerId) {
      errors.managerId = values.managerQuery.trim()
        ? "Escolha um responsável entre as sugestões."
        : "Busque e selecione o responsável.";
    }
    // Telefone e e-mail sao opcionais, mas quando preenchidos precisam ser
    // utilizaveis: um contato pela metade nao serve para ninguem.
    if (phoneDigits.length > 0 && phoneDigits.length < 10) {
      errors.phone = "Informe o DDD e o número completo.";
    }
    if (email.length > 0 && !EMAIL_PATTERN.test(email)) {
      errors.email = "Informe um e-mail válido.";
    }

    return errors;
  },
  function validatePhotoStep(values) {
    const errors = {};

    if (values.photoDescription.length > PHOTO_DESCRIPTION_MAX_LENGTH) {
      errors.photoDescription = `Use no máximo ${PHOTO_DESCRIPTION_MAX_LENGTH} caracteres.`;
    }

    return errors;
  },
];

/** Erros da etapa informada, no formato `{ campo: mensagem }`. */
export function validatePropertyFormStep(stepIndex, values) {
  return STEP_VALIDATORS[stepIndex]?.(values) ?? {};
}

/**
 * Mensagem mostrada quando o serviço recusa o envio do formulário, no cadastro
 * ou na edição.
 */
export function getSubmitErrorMessage(error, fallbackMessage) {
  if (!(error instanceof ApiRequestError)) return fallbackMessage;

  // 400, 403, 404 e 409 são recusas de negócio: a mensagem do serviço já diz o
  // que está errado, o que não é permitido ou o que não existe mais.
  if ([400, 403, 404, 409].includes(error.status)) return error.message;

  if (error.status === 0) {
    return "Não foi possível conectar. Verifique sua internet e tente novamente.";
  }

  return fallbackMessage;
}

/** Indice da primeira etapa com erro, ou `-1` quando o formulario esta valido. */
export function findFirstInvalidStep(values) {
  return STEP_VALIDATORS.findIndex(
    (validator) => Object.keys(validator(values)).length > 0,
  );
}
