import { useState } from "react";
import { Keyboard, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormField from "@/features/auth/components/FormField";
import Icon from "@/components/ui/Icon";
import LoadingOverlay from "@/components/ui/LoadingOverlay";
import { validateLoginPassword } from "@/features/auth/password-policy";
import { colors, fontVariants, typography } from "@/theme";

export default function LoginScreen({
  notice,
  onSubmit,
  onForgotPassword,
  onHelp,
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  function handleEmailChange(value) {
    setEmail(value);
    if (fieldErrors.email) {
      setFieldErrors((current) => ({ ...current, email: undefined }));
    }
  }

  function handlePasswordChange(value) {
    setPassword(value);
    // O limite de 72 bytes aparece enquanto se digita; a composição não é
    // reavaliada no login (ADR-006).
    const passwordError = validateLoginPassword(value) ?? undefined;
    if (passwordError || fieldErrors.password) {
      setFieldErrors((current) => ({ ...current, password: passwordError }));
    }
  }

  async function handleSubmit() {
    if (isSubmitting) return;

    const nextErrors = {};
    const normalizedEmail = email.trim();

    if (!normalizedEmail) {
      nextErrors.email = "Digite seu e-mail.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      nextErrors.email = "Digite um e-mail válido.";
    }

    if (!password) {
      nextErrors.password = "Digite sua senha.";
    } else {
      const passwordError = validateLoginPassword(password);
      if (passwordError) nextErrors.password = passwordError;
    }

    if (Object.keys(nextErrors).length) {
      setFieldErrors(nextErrors);
      return;
    }

    Keyboard.dismiss();
    setIsSubmitting(true);
    try {
      const result = await onSubmit?.({ email: normalizedEmail, password });
      if (result?.fieldErrors) setFieldErrors(result.fieldErrors);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <View style={styles.container}>
      <AuthScreenHeader
        large
        eyebrow="Seu espaço na Rede Andrade"
        title="Que bom ter você aqui"
        description="Use seu e-mail e sua senha para continuar."
        // Aviso quando a retomada falha, sem motivo técnico (AUTH 06.3).
        notice={
          notice ? (
            <View style={styles.notice}>
              <Icon name="star" size={24} color={colors.wireframe.loginNoticeBorder} />
              <Text accessibilityRole="alert" style={styles.noticeText}>
                {notice}
              </Text>
            </View>
          ) : null
        }
      />
      <View style={styles.fieldsSection}>
        <FormField
          {...LOGIN_FIELD}
          label="E-mail"
          placeholder="Digite seu e-mail"
          value={email}
          onChangeText={handleEmailChange}
          error={fieldErrors.email}
          keyboardType="email-address"
          autoCapitalize="none"
          autoComplete="email"
        />
        <FormField
          {...LOGIN_FIELD}
          label="Senha"
          placeholder="Digite sua senha"
          value={password}
          onChangeText={handlePasswordChange}
          error={fieldErrors.password}
          secureTextEntry
          autoCapitalize="none"
          autoComplete="current-password"
        />
      </View>
      <TouchableOpacity activeOpacity={0.7} onPress={onForgotPassword}>
        <Text style={styles.forgotLink}>Esqueci minha senha</Text>
      </TouchableOpacity>
      <Button
        label="Entrar"
        size={BUTTON_SIZES.LARGE}
        buttonStyle={BUTTON_STYLES.PRIMARY}
        onPress={handleSubmit}
      />
      <View style={styles.helpRow}>
        <Text style={styles.helpText}>Está com dificuldade? </Text>
        <TouchableOpacity activeOpacity={0.7} onPress={onHelp}>
          <Text style={styles.helpLink}>Fale com o suporte</Text>
        </TouchableOpacity>
      </View>

      <LoadingOverlay accessibilityLabel="Entrando" visible={isSubmitting} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  fieldsSection: { marginTop: -20, gap: 20, },
  notice: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 16,
    marginBottom: 16,
    borderWidth: 1.5,
    borderColor: colors.wireframe.loginNoticeBorder,
    borderRadius: 12,
    // Com a borda, dá os 16 do frame.
    padding: 14.5,
    backgroundColor: colors.wireframe.loginNoticeSurface,
  },
  noticeText: {
    ...fontVariants.inter.semiBold,
    flex: 1,
    fontSize: 16,
    lineHeight: 24,
    color: colors.text.input,
  },
  fieldLabel: { ...typography.p },
  fieldInput: { fontSize: 16 },
  fieldBox: { borderRadius: 14 },
  forgotLink: {
    ...typography.p,
    ...fontVariants.inter.medium,
    alignSelf: "flex-end",
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
  helpRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    flexWrap: "wrap",
    marginTop: 2,
  },
  helpText: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  helpLink: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
    textDecorationLine: "underline",
  },
});

// Os campos do login têm medidas próprias no frame AUTH 02.
const LOGIN_FIELD = Object.freeze({
  inputContainerStyle: styles.fieldBox,
  inputStyle: styles.fieldInput,
  labelStyle: styles.fieldLabel,
  placeholderTextColor: colors.text.secondary,
  eyeSize: 26,
  eyeColor: colors.icon.subtle,
});
