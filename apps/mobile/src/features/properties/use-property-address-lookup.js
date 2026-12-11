import { useRef, useState } from "react";
import { digitsOf } from "@/features/properties/property-form-model";
import { lookupPropertyAddress } from "@/services/properties/properties-service";
import { normalizePostalCode } from "@/services/validation/brazilian-formats";

/** CEP começado e ainda sem os 8 dígitos (seção 5.2.1: CEP em formato inválido). */
export function isZipCodeIncomplete(zipCode) {
  const length = digitsOf(zipCode).length;

  return length > 0 && length < 8;
}

// Recusas que liberam o preenchimento manual (ADR-027): CEP não encontrado,
// serviço indisponível ou sem resposta. As demais, como sessão expirada, não
// apagam o que já está no formulário.
function allowsManualAddress(error) {
  const status = error?.status;

  return (
    error?.code === "ADDRESS_NOT_FOUND" ||
    error?.code === "SERVICE_UNAVAILABLE" ||
    !status ||
    status >= 500
  );
}

export const ADDRESS_LOOKUP_STATE = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  FOUND: "found",
  NOT_FOUND: "not-found",
  // Serviço de CEP fora ou sem resposta (PROP 05.09): também libera o
  // preenchimento manual, com outro aviso.
  UNAVAILABLE: "unavailable",
});

// Campos que o CEP não encontrado deixa vazios para o preenchimento manual
// (seção 5.2.1).
const MANUAL_ADDRESS_FIELDS = Object.freeze([
  "stateCode",
  "city",
  "street",
  "number",
  "complement",
  "district",
]);

/**
 * Consulta do endereço pelo CEP no cadastro e na edição de propriedade
 * (TASK-ORG-025; seção 5.2.1 da especificação de UX/UI), no modelo do
 * autocadastro. A consulta é a do Serviço de Estrutura Organizacional
 * (`lookupPropertyAddress`; SPEC-005, D6; DOC-058).
 *
 * Só a consulta mais recente escreve no formulário: cada uma leva um número de
 * ordem, e uma resposta que chega depois de o CEP mudar é descartada. Os campos
 * preenchidos pela consulta (`lockedFields`) ficam bloqueados até o CEP mudar.
 * `ADDRESS_NOT_FOUND`, falha de conexão e 503 liberam o preenchimento manual,
 * sem bloquear (ADR-027).
 *
 * `changeZipCode(valor, onChange)` recebe o `onChange` do formulário, que
 * aceita um objeto com vários campos.
 */
export default function usePropertyAddressLookup() {
  const [lookupState, setLookupState] = useState(ADDRESS_LOOKUP_STATE.IDLE);
  const [lockedFields, setLockedFields] = useState([]);
  const lookupIdRef = useRef(0);

  async function lookUp(zipCode, onChange) {
    const lookupId = ++lookupIdRef.current;
    setLookupState(ADDRESS_LOOKUP_STATE.LOADING);

    try {
      const address = await lookupPropertyAddress(zipCode);
      if (lookupId !== lookupIdRef.current) return;

      const found = Object.fromEntries(
        Object.entries({
          stateCode: address.stateCode,
          city: address.city,
          street: address.street,
          district: address.district,
        }).filter(([, value]) => String(value ?? "").trim()),
      );

      // Logradouro e bairro que o CEP novo não trouxe eram do endereço anterior.
      onChange({ street: "", district: "", ...found });
      setLockedFields(Object.keys(found));
      setLookupState(ADDRESS_LOOKUP_STATE.FOUND);
    } catch (error) {
      if (lookupId !== lookupIdRef.current) return;

      if (!allowsManualAddress(error)) {
        setLookupState(ADDRESS_LOOKUP_STATE.IDLE);
        return;
      }

      onChange(Object.fromEntries(MANUAL_ADDRESS_FIELDS.map((field) => [field, ""])));
      setLookupState(
        error?.code === "ADDRESS_NOT_FOUND"
          ? ADDRESS_LOOKUP_STATE.NOT_FOUND
          : ADDRESS_LOOKUP_STATE.UNAVAILABLE,
      );
    }
  }

  function changeZipCode(zipCode, onChange) {
    // Corrigir o CEP descarta a consulta em andamento e limpa o que a anterior
    // tinha preenchido.
    lookupIdRef.current += 1;
    setLookupState(ADDRESS_LOOKUP_STATE.IDLE);
    setLockedFields([]);
    onChange({
      zipCode,
      ...Object.fromEntries(lockedFields.map((field) => [field, ""])),
    });

    // Só o CEP de formato válido é consultado (SPEC-021).
    if (normalizePostalCode(zipCode).ok) lookUp(zipCode, onChange);
  }

  /** Volta ao estado inicial, sem consulta, como ao reabrir a seção. */
  function reset() {
    lookupIdRef.current += 1;
    setLookupState(ADDRESS_LOOKUP_STATE.IDLE);
    setLockedFields([]);
  }

  return {
    lookupState,
    lockedFields,
    isLookingUp: lookupState === ADDRESS_LOOKUP_STATE.LOADING,
    changeZipCode,
    reset,
  };
}
