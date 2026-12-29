import { StyleSheet, Text, View } from "react-native";
import AccordionItem from "@/components/ui/AccordionItem";
import AuthScreenHeader from "@/features/auth/components/AuthScreenHeader";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { colors, fontVariants, typography } from "@/theme";

const FAQ_ITEMS = [
  {
    question: "Como crio uma nova senha?",
    answer:
      "Na tela de entrada, toque em “Esqueci minha senha”. Informe seu e-mail e digite o código de 6 dígitos que enviarmos.",
    linkLabel: "Redefinir minha senha",
  },
  {
    question: "Não recebi o código. O que faço?",
    answer: "Confira a caixa de spam e se o e-mail está certo. Depois, peça um novo código.",
  },
  {
    question: "Por que minha conta foi bloqueada?",
    answer: "O bloqueio pode ocorrer após tentativas de acesso inválidas. Aguarde alguns minutos ou fale com o suporte.",
  },
  {
    question: "Como atualizo meu e-mail?",
    answer: "Entre em contato com o suporte para atualizar seus dados de acesso com segurança.",
  },
  {
    question: "O sistema não carrega. O que faço?",
    answer: "Verifique sua conexão, feche e abra o aplicativo. Se continuar, envie uma mensagem ao suporte.",
  },
];

export default function HelpScreen({ onForgotPassword, onContactSupport }) {
  return (
    <View style={styles.container}>
      <AuthScreenHeader
        support
        eyebrow="Central de ajuda"
        title="Como podemos ajudar?"
        description="Veja as dúvidas mais comuns ou fale com o suporte se não encontrar o que precisa."
      />
      <Text style={styles.sectionTitle}>Perguntas mais procuradas</Text>
      <View style={styles.list}>
        {FAQ_ITEMS.map((item, index) => (
          <AccordionItem
            key={item.question}
            {...item}
            initiallyOpen={index === 0}
            onLinkPress={index === 0 ? onForgotPassword : undefined}
          />
        ))}
      </View>
      <View style={styles.supportCard}>
        <View style={styles.supportCopy}>
          <Icon name="support" size={44} color={colors.brand.primary} />
          <View style={styles.supportTextContainer}>
            <Text style={styles.supportTitle}>Não encontrou o que precisa?</Text>
            <Text style={styles.supportDescription}>
              Conte o que aconteceu. Nossa equipe pode ajudar.
            </Text>
          </View>
        </View>
        <Button
          label="Falar com o suporte"
          size={BUTTON_SIZES.LARGE}
          buttonStyle={BUTTON_STYLES.PRIMARY}
          onPress={onContactSupport}
        />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 12 },
  sectionTitle: {
    ...typography.h5,
    ...fontVariants.inter.semiBold,
    color: colors.text.black,
    marginTop: -8,
  },
  list: { gap: 12 },
  supportCard: {
    gap: 16,
    // Com o espaço da tela, fica a 24 da última pergunta (AUTH 04.1).
    marginTop: 12,
    borderWidth: 1,
    borderColor: colors.border.lavenderStrong,
    borderRadius: 20,
    padding: 20,
    backgroundColor: colors.surface.tintStrong,
    marginBottom: 20,
  },
  supportCopy: { flexDirection: "row", alignItems: "center", gap: 12 },
  supportTextContainer: { flex: 1, gap: 4 },
  supportTitle: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    color: colors.text.black,
  },
  supportDescription: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.secondary,
  },
});
