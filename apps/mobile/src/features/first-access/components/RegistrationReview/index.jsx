import { Pressable, StyleSheet, Text, View } from "react-native";
import Avatar from "@/components/ui/Avatar";
import { STEP } from "@/features/first-access/registration-form-model";
import { colors, fontVariants, typography } from "@/theme";

function Row({ label, value }) {
  return (
    <View style={styles.row}>
      <Text style={styles.rowLabel}>{label}</Text>
      <Text selectable style={styles.rowValue}>
        {value || "—"}
      </Text>
    </View>
  );
}

function Block({ title, onEdit, disabled, children }) {
  return (
    <View style={styles.block}>
      <View style={styles.blockHeader}>
        <Text style={styles.blockTitle}>{title}</Text>
        <Pressable
          accessibilityLabel={`Editar ${title.toLowerCase()}`}
          accessibilityRole="button"
          disabled={disabled}
          hitSlop={12}
          onPress={onEdit}
        >
          <Text style={[styles.edit, disabled && styles.disabled]}>Editar</Text>
        </Pressable>
      </View>
      {children}
    </View>
  );
}

/**
 * Etapa "Revisão" (USR 17.17 a 17.19): os três blocos, cada um com "Editar"
 * que volta à sua etapa, e os valores alinhados à direita. Durante o envio, os
 * "Editar" ficam esmaecidos. O bloco da foto sem foto não tem frame: mostra as
 * iniciais e "Sem foto" até a resposta da UX/UI.
 */
export default function RegistrationReview({ values, email, photo, disabled, onEdit }) {
  const fullName = `${values.firstName.trim()} ${values.lastName.trim()}`;
  const streetLine = [values.street, values.number].filter(Boolean).join(", ");
  const cityLine = [values.city.trim(), values.state].filter(Boolean).join(" / ");
  const districtLine = [values.district.trim(), cityLine].filter(Boolean).join(" • ");

  return (
    <View style={styles.container}>
      <Block disabled={disabled} onEdit={() => onEdit(STEP.DATA)} title="Dados pessoais">
        <Row label="Nome" value={fullName} />
        <Row label="Telefone" value={values.phone} />
        <Row label="CPF" value={values.cpf} />
        <Row label="E-mail de acesso" value={email} />
      </Block>
      <Block disabled={disabled} onEdit={() => onEdit(STEP.ADDRESS)} title="Endereço">
        <Row label="CEP" value={values.postalCode} />
        <Row label="Rua" value={streetLine} />
        <Row label="Bairro / Cidade" value={districtLine} />
        <Row label="Complemento" value={values.complement.trim()} />
      </Block>
      <Block disabled={disabled} onEdit={() => onEdit(STEP.PHOTO)} title="Foto de perfil">
        <View style={styles.photoRow}>
          <Avatar colored name={fullName} size={40} uri={photo?.uri} />
          <View style={styles.photoTexts}>
            <Text style={styles.photoName}>{fullName}</Text>
            <Text style={styles.photoStatus}>{photo ? "Foto adicionada" : "Sem foto"}</Text>
          </View>
        </View>
      </Block>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { gap: 20 },
  // Um cartão por bloco, sem sombra (USR 17.17).
  block: {
    gap: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: colors.frames.stepTrack,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
  },
  blockHeader: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  blockTitle: {
    ...typography.h6,
    ...fontVariants.inter.semiBold,
    lineHeight: 24,
    color: colors.text.input,
  },
  edit: {
    ...typography.p,
    ...fontVariants.inter.medium,
    color: colors.brand.primary,
  },
  disabled: { opacity: 0.45 },
  // O valor que não cabe ao lado, como um e-mail longo ou com a letra grande do
  // sistema, desce inteiro, em vez de partir o rótulo.
  row: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    columnGap: 4,
  },
  rowLabel: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  // À direita, como no USR 17.17.
  rowValue: {
    ...typography.p,
    ...fontVariants.inter.medium,
    flexGrow: 1,
    flexShrink: 1,
    textAlign: "right",
    color: colors.text.input,
  },
  photoRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  photoTexts: { flex: 1, gap: 2 },
  photoName: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.text.input,
  },
  photoStatus: {
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 18,
    color: colors.text.secondary,
  },
});
