import { Pressable, StyleSheet, Text, View } from "react-native";
import Icon from "@/components/ui/Icon";
import FormField from "@/features/auth/components/FormField";
import { maskCpf, maskPhone } from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

/**
 * Etapa "Dados" (USR 03.1, 03.13 e 03.14): nome, sobrenome, telefone e CPF.
 *
 * @param {() => void} [onSignIn] destino de "Já tenho conta — Entrar", que só
 *   aparece com o CPF já usado.
 */
export default function RegistrationDataStep({ values, errors, disabled, cpfInUse, onChange, onSignIn }) {
  return (
    <View pointerEvents={disabled ? "none" : "auto"} style={[styles.fields, disabled && styles.dimmed]}>
      <FormField
        autoCapitalize="words"
        autoComplete="given-name"
        error={errors.firstName}
        label="Nome"
        onChangeText={(text) => onChange("firstName", text)}
        placeholder="Seu nome"
        value={values.firstName}
      />
      <FormField
        autoCapitalize="words"
        autoComplete="family-name"
        error={errors.lastName}
        label="Sobrenome"
        onChangeText={(text) => onChange("lastName", text)}
        placeholder="Seu sobrenome"
        value={values.lastName}
      />
      <FormField
        autoComplete="tel"
        error={errors.phone}
        keyboardType="phone-pad"
        label="Telefone"
        // Cabe "+55 (12) 34567-8901" colado; a máscara reduz a 15 caracteres.
        maxLength={19}
        onChangeText={(text) => onChange("phone", maskPhone(text))}
        placeholder="(12) 34567-8901"
        value={values.phone}
      />
      <View style={styles.cpfGroup}>
        <FormField
          error={errors.cpf}
          keyboardType="number-pad"
          label="CPF"
          maxLength={14}
          onChangeText={(text) => onChange("cpf", maskCpf(text))}
          placeholder="000.000.000-00"
          value={values.cpf}
        />
        {cpfInUse ? (
          <Pressable accessibilityRole="link" hitSlop={8} onPress={onSignIn}>
            <Text style={styles.link}>Já tenho conta — Entrar</Text>
          </Pressable>
        ) : null}
      </View>
      <View style={styles.note}>
        <Icon color={colors.icon.muted} name="security" size={14} />
        <Text style={styles.noteText}>Seus dados são protegidos e usados só para o seu acesso.</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { gap: 20 },
  dimmed: { opacity: 0.55 },
  cpfGroup: { gap: 8 },
  link: {
    ...typography.p,
    ...fontVariants.montserrat.medium,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
  note: { marginTop: -8, flexDirection: "row", alignItems: "flex-start", gap: 6 },
  noteText: {
    ...typography.small,
    ...fontVariants.montserrat.regular,
    flex: 1,
    color: colors.text.secondary,
  },
});
