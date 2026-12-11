import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import AutocompleteField from "@/components/ui/AutocompleteField";
import Avatar from "@/components/ui/Avatar";
import Button, { BUTTON_SIZES } from "@/components/ui/Button";
import InlineAlert, { ALERT_TONES } from "@/components/ui/InlineAlert";
import TextField from "@/components/ui/TextField";
import {
  GRANT_REASON_MAX_LENGTH,
  describePerson,
  individualGrantServerErrors,
  maskDate,
  validateIndividualGrant,
} from "@/features/files/folder-access-model";
import { listUsers } from "@/services/users/users-service";
import { colors, fontVariants } from "@/theme";

const PERSON_SEARCH_SIZE = 8;

/**
 * Acesso por pessoa, a exceção (ARQ 02.29 a 02.33; US3): pessoa, motivo e data de
 * validade obrigatórios. A pessoa vem da busca de usuários (`listUsers`), só entre
 * as ativas. O formulário confere os campos antes de chamar o servidor, que
 * confere de novo (US3-c2); a falha mantém o que foi preenchido (ARQ 02.32).
 *
 * @param {(input: object) => Promise<object>} onSubmit cria a concessão.
 * @param {(grant: object, userName: string) => void} onGranted
 */
export default function IndividualGrantForm({ context, onSubmit, onGranted, onCancel, footerStyle }) {
  const [query, setQuery] = useState("");
  const [person, setPerson] = useState(null);
  const [reason, setReason] = useState("");
  const [expiresAt, setExpiresAt] = useState("");
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function searchPeople(text) {
    const response = await listUsers(
      { search: text, page: 1, pageSize: PERSON_SEARCH_SIZE, filters: { status: "active" } },
      context,
    );
    return response.items.map((user) => ({
      id: user.id,
      name: user.name ?? user.email,
      subtitle: describePerson(user),
    }));
  }

  async function submit() {
    const checked = validateIndividualGrant({ user: person, reason, expiresAt });
    setFailed(false);
    if (checked.errors) {
      setErrors(checked.errors);
      return;
    }
    setErrors({});
    setSaving(true);
    try {
      const grant = await onSubmit(checked.input);
      onGranted(grant, person.name);
    } catch (error) {
      const fieldErrors = individualGrantServerErrors(error);
      if (fieldErrors) setErrors(fieldErrors);
      else setFailed(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      {failed ? (
        <InlineAlert
          description="Não foi possível dar o acesso. O que você preencheu continua aqui."
          tone={ALERT_TONES.DANGER}
        />
      ) : null}
      <View style={styles.card}>
        <Text style={styles.label}>PESSOA</Text>
        {person ? (
          <View style={styles.person}>
            <Avatar name={person.name} size={36} />
            <View style={styles.personTexts}>
              <Text numberOfLines={1} style={styles.personName}>
                {person.name}
              </Text>
              {person.subtitle ? (
                <Text numberOfLines={1} style={styles.personSubtitle}>
                  {person.subtitle}
                </Text>
              ) : null}
            </View>
            <Pressable
              accessibilityLabel={`Trocar ${person.name}`}
              accessibilityRole="button"
              hitSlop={8}
              onPress={() => {
                setPerson(null);
                setQuery("");
              }}
            >
              <Text style={styles.change}>Trocar</Text>
            </Pressable>
          </View>
        ) : (
          <AutocompleteField
            emptyMessage="Nenhuma pessoa encontrada."
            error={errors.user}
            minQueryLength={2}
            onQueryChange={setQuery}
            onSearch={searchPeople}
            onSelect={(item) => {
              setPerson(item);
              if (item) setErrors((current) => ({ ...current, user: undefined }));
            }}
            placeholder="Buscar pelo nome ou e-mail"
            query={query}
            selected={person}
          />
        )}

        <TextField
          error={errors.reason}
          label="MOTIVO"
          maxLength={GRANT_REASON_MAX_LENGTH}
          multiline
          onChangeText={(text) => {
            setReason(text);
            setErrors((current) => ({ ...current, reason: undefined }));
          }}
          placeholder="Por que esta pessoa precisa de acesso?"
          value={reason}
        />
        <TextField
          error={errors.expiresAt}
          hint={errors.expiresAt ? undefined : "O acesso termina sozinho nesta data."}
          keyboardType="number-pad"
          label="VÁLIDO ATÉ"
          maxLength={10}
          onChangeText={(text) => {
            setExpiresAt(maskDate(text));
            setErrors((current) => ({ ...current, expiresAt: undefined }));
          }}
          placeholder="dd/mm/aaaa"
          value={expiresAt}
        />
      </View>

      <View style={[styles.footer, footerStyle]}>
        <Pressable accessibilityRole="button" disabled={saving} onPress={onCancel} style={styles.cancel}>
          <Text style={[styles.cancelText, saving && styles.disabledText]}>Cancelar</Text>
        </Pressable>
        <Button
          label={failed ? "Tentar novamente" : "Dar acesso"}
          loading={saving}
          loadingLabel="Salvando…"
          onPress={submit}
          size={BUTTON_SIZES.LARGE}
          style={styles.submit}
        />
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  card: {
    gap: 14,
    padding: 16,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: colors.border.default,
    backgroundColor: colors.surface.default,
  },
  label: { ...fontVariants.inter.semiBold, fontSize: 12, letterSpacing: 0.4, color: colors.palette.grey[700] },
  person: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    padding: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: colors.border.default,
  },
  personTexts: { flex: 1, gap: 2 },
  personName: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.text.primary },
  personSubtitle: { ...fontVariants.inter.regular, fontSize: 13, color: colors.text.subtle },
  change: { ...fontVariants.inter.semiBold, fontSize: 14, color: colors.brand.primary },
  footer: { flexDirection: "row", alignItems: "center", gap: 12, marginTop: 8 },
  cancel: { paddingHorizontal: 12, paddingVertical: 12 },
  cancelText: { ...fontVariants.inter.semiBold, fontSize: 16, color: colors.brand.primary },
  disabledText: { opacity: 0.5 },
  submit: { flex: 1, borderRadius: 12 },
});
