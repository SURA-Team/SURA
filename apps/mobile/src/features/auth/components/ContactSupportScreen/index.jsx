import { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import FormField from "@/features/auth/components/FormField";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

export default function ContactSupportScreen({ onSubmit }) {
  const [subject, setSubject] = useState("");
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});

  function updateField(field, setter) {
    return (value) => {
      setter(value);
      if (fieldErrors[field]) {
        setFieldErrors((current) => ({ ...current, [field]: undefined }));
      }
    };
  }

  function handleSubmit() {
    const nextErrors = {};
    const normalizedEmail = email.trim();

    if (!subject.trim()) nextErrors.subject = "Informe o assunto.";
    if (!normalizedEmail) {
      nextErrors.email = "Digite seu e-mail.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
      nextErrors.email = "Digite um e-mail válido.";
    }
    if (!message.trim()) nextErrors.message = "Conte o que aconteceu.";

    setFieldErrors(nextErrors);
    if (Object.keys(nextErrors).length) return;

    onSubmit?.({
      subject: subject.trim(),
      email: normalizedEmail,
      message: message.trim(),
    });
  }

  return (
    <View style={styles.container}>
      <AuthScreenHeader
        support
        eyebrow="Fale com o suporte"
        title="Conte como podemos ajudar"
        description="Conte o que aconteceu e inclua os detalhes que puder para facilitar o atendimento."
      />
      <View style={styles.responseBox}>
        <View style={styles.responseIcon}>
          <Icon name="clock" size={24} color={colors.brand.primary} />
        </View>
        <View style={styles.responseCopy}>
          <Text style={styles.responseTitle}>Resposta por e-mail</Text>
          <Text style={styles.responseText}>
            Normalmente respondemos em até 1 dia útil.
          </Text>
        </View>
      </View>
      <FormField
        label="Assunto"
        placeholder="Selecione o assunto"
        placeholderTextColor={colors.text.input}
        value={subject}
        onChangeText={updateField("subject", setSubject)}
        error={fieldErrors.subject}
        iconRight="chevron-down"
        iconRightSize={16}
      />
      <FormField
        label="E-mail para contato"
        placeholder="seuemail@exemplo.com"
        placeholderTextColor={colors.text.input}
        value={email}
        onChangeText={updateField("email", setEmail)}
        error={fieldErrors.email}
        keyboardType="email-address"
        autoCapitalize="none"
        autoComplete="email"
      />
      <FormField
        label="O que aconteceu?"
        placeholder="Descreva o que você tentou fazer e o que apareceu na tela."
        placeholderTextColor={colors.text.secondary}
        value={message}
        onChangeText={updateField("message", setMessage)}
        error={fieldErrors.message}
        multiline
        numberOfLines={5}
        textAlignVertical="top"
        inputContainerStyle={styles.messageInputContainer}
        inputStyle={styles.messageInput}
      />
      <View style={styles.securityNoteRow}>
        <Icon name="security" size={16} color={colors.brand.primary} />
        <Text style={styles.securityNote}>
          Não informe sua senha ou outros dados confidenciais.
        </Text>
      </View>
      <TouchableOpacity activeOpacity={0.7} style={styles.attachmentButton}>
        <Icon name="attachment" size={48} color={colors.brand.primary} />
        <View style={styles.attachmentCopy}>
          <Text style={styles.attachmentTitle}>
            Adicionar uma imagem (opcional)
          </Text>
          <Text style={styles.attachmentText}>PNG ou JPG de até 10 MB</Text>
        </View>
      </TouchableOpacity>
      <Button
        label="Enviar mensagem"
        size={BUTTON_SIZES.LARGE}
        buttonStyle={BUTTON_STYLES.PRIMARY}
        onPress={handleSubmit}
      />
      <Text style={styles.privacyText}>
        Usaremos essas informações apenas para ajudar com sua solicitação.
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 24 },
  responseBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    borderRadius: 16,
    // Com a borda, dá os 16 do frame.
    padding: 15,
    backgroundColor: colors.surface.tintStrong,
    marginTop: -20,
  },
  responseIcon: {
    alignItems: "center",
    justifyContent: "center",
    width: 36,
    height: 36,
    borderRadius: 11,
    backgroundColor: colors.border.lavenderStrong,
  },
  responseCopy: { flex: 1, gap: 2 },
  responseTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.black,
  },
  responseText: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.secondary,
  },
  messageInputContainer: {
    height: 156,
    alignItems: "flex-start",
    padding: 12,
    marginBottom: -16,
  },
  messageInput: { ...typography.p, minHeight: 86 },
  securityNoteRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  securityNote: {
    ...typography.small,
    ...fontVariants.inter.regular,
    lineHeight: 18,
    flex: 1,
    color: colors.text.secondary,
  },
  attachmentButton: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    minHeight: 84,
    borderWidth: 1,
    borderStyle: "dashed",
    borderColor: colors.border.lavenderStrong,
    borderRadius: 16,
    padding: 15,
  },
  attachmentCopy: { flex: 1, gap: 2 },
  attachmentTitle: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.black,
  },
  attachmentText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    lineHeight: 18,
    color: colors.text.secondary,
  },
  privacyText: {
    ...typography.small,
    ...fontVariants.inter.regular,
    lineHeight: 18,
    color: colors.text.secondary,
    textAlign: "center",
  },
});
