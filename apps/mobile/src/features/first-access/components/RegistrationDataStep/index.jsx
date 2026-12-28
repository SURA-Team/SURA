import { StyleSheet, Text, View } from "react-native";
import FormField from "@/features/auth/components/FormField";
import { errorFieldStyle } from "@/features/first-access/components/registration-field-styles";
import { maskCpf, maskPhone } from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Etapa "Dados" (USR 17.01 a 17.06): nome e sobrenome lado a lado, CPF e
 * telefone. Sem "E-mail de acesso" (DEC-074 q2) e sem "Já tenho conta —
 * Entrar" no CPF em uso (DEC-074 q1).
 */
export default function RegistrationDataStep({ values, errors, disabled, onChange }) {
  return (
    <View pointerEvents={disabled ? "none" : "auto"} style={[styles.fields, disabled && styles.dimmed]}>
      <View style={styles.row}>
        <View style={styles.rowItem}>
          <FormField
            autoCapitalize="words"
            autoComplete="given-name"
            error={errors.firstName}
            inputContainerStyle={errorFieldStyle(errors.firstName)}
            label="Nome"
            onChangeText={(text) => onChange("firstName", text)}
            placeholder="Ex.: Marina"
            value={values.firstName}
          />
        </View>
        <View style={styles.rowItem}>
          <FormField
            autoCapitalize="words"
            autoComplete="family-name"
            error={errors.lastName}
            inputContainerStyle={errorFieldStyle(errors.lastName)}
            label="Sobrenome"
            onChangeText={(text) => onChange("lastName", text)}
            placeholder="Ex.: Souza"
            value={values.lastName}
          />
        </View>
      </View>
      <FormField
        error={errors.cpf}
        inputContainerStyle={errorFieldStyle(errors.cpf)}
        keyboardType="number-pad"
        label="CPF"
        maxLength={14}
        onChangeText={(text) => onChange("cpf", maskCpf(text))}
        placeholder="000.000.000-00"
        value={values.cpf}
      />
      <View style={styles.group}>
        <FormField
          autoComplete="tel"
          error={errors.phone}
          inputContainerStyle={errorFieldStyle(errors.phone)}
          keyboardType="phone-pad"
          label="Telefone"
          // Cabe "+55 (12) 34567-8901" colado; a máscara reduz a 15 caracteres.
          maxLength={19}
          onChangeText={(text) => onChange("phone", maskPhone(text))}
          placeholder="(00) 00000-0000"
          value={values.phone}
        />
        {/* A ajuda dá lugar ao erro (USR 17.03). */}
        {errors.phone ? null : <Text style={styles.help}>Só do Brasil, com DDD.</Text>}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 20 },
  dimmed: { opacity: 0.55 },
  row: { flexDirection: "row", gap: 12 },
  rowItem: { flex: 1 },
  group: { gap: 6 },
  help: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    color: colors.text.secondary,
  },
});
