import { useRef, useState } from "react";
import { digitsOf } from "@/features/properties/property-form-model";
import { lookupAddressByPostalCode } from "@/services/users/users-service";

export const ADDRESS_LOOKUP_STATE = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  FOUND: "found",
  NOT_FOUND: "not-found",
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
 * autocadastro.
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
      const address = await lookupAddressByPostalCode(zipCode);
      if (lookupId !== lookupIdRef.current) return;

      const found = Object.fromEntries(
        Object.entries({
          stateCode: address.state,
          city: address.city,
          street: address.street,
          district: address.district,
        }).filter(([, value]) => String(value ?? "").trim()),
      );

      onChange(found);
      setLockedFields(Object.keys(found));
      setLookupState(ADDRESS_LOOKUP_STATE.FOUND);
    } catch {
      if (lookupId !== lookupIdRef.current) return;

      onChange(Object.fromEntries(MANUAL_ADDRESS_FIELDS.map((field) => [field, ""])));
      setLookupState(ADDRESS_LOOKUP_STATE.NOT_FOUND);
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

    if (digitsOf(zipCode).length === 8) lookUp(zipCode, onChange);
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
