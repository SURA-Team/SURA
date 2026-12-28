import { StyleSheet, View } from "react-native";
import FormField from "@/features/auth/components/FormField";
import PasswordRequirements from "@/features/auth/components/PasswordRequirements";

/**
 * Nova senha e confirmação do frame AUTH 03.3, na redefinição de senha
 * (TASK-AUTH-033) e no primeiro acesso (FEAT-AUTH-009). Abaixo dos dois
 * campos, a força da senha e os requisitos, atualizados enquanto se digita
 * (TASK-AUTH-020); a validação do envio é `validateNewPasswordForm`.
 */
export default function NewPasswordFields({
  newPassword,
  confirmation,
  errors,
  onChangeNewPassword,
  onChangeConfirmation,
  onSubmitEditing,
}) {
  return (
    <View style={styles.fields}>
      <FormField
        autoCapitalize="none"
        autoComplete="new-password"
        error={errors.newPassword}
        label="Nova senha"
        onChangeText={onChangeNewPassword}
        placeholder="Digite a nova senha"
        secureTextEntry
        value={newPassword}
      />
      <FormField
        autoCapitalize="none"
        autoComplete="new-password"
        error={errors.confirmation}
        label="Confirmar nova senha"
        onChangeText={onChangeConfirmation}
        onSubmitEditing={onSubmitEditing}
        placeholder="Digite a senha de novo"
        secureTextEntry
        value={confirmation}
      />
      {/* Com o erro no campo, o aviso de tamanho não se repete abaixo. */}
      <PasswordRequirements showTooLong={!errors.newPassword} value={newPassword} />
    </View>
  );
}

const styles = StyleSheet.create({
  fields: { marginTop: -20, gap: 20 },
});
