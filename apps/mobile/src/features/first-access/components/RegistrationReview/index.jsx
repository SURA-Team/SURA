import { Image } from "expo-image";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { STEP } from "@/features/first-access/registration-form-model";
import { colors, fontVariants, shadows, typography } from "@/theme";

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

function Block({ title, onEdit, disabled, children, last }) {
  return (
    <View style={[styles.block, !last && styles.blockDivider]}>
      <View style={styles.blockHeader}>
        <Text style={styles.blockTitle}>{title}</Text>
        <Pressable
          accessibilityLabel={`Editar ${title.toLowerCase()}`}
          accessibilityRole="button"
          disabled={disabled}
          hitSlop={8}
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
export default function RegistrationReview({ values, email, photo, initials, disabled, onEdit }) {
  const fullName = `${values.firstName.trim()} ${values.lastName.trim()}`;
  const streetLine = [values.street, values.number].filter(Boolean).join(", ");
  const cityLine = [values.city.trim(), values.state].filter(Boolean).join(" / ");
  const districtLine = [values.district.trim(), cityLine].filter(Boolean).join(" • ");

  return (
    <View style={styles.card}>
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
      <Block disabled={disabled} last onEdit={() => onEdit(STEP.PHOTO)} title="Foto de perfil">
        <View style={styles.photoRow}>
          <View style={styles.avatar}>
            {photo ? (
              <Image contentFit="cover" source={{ uri: photo.uri }} style={styles.avatarImage} />
            ) : (
              <Text style={styles.initials}>{initials}</Text>
            )}
          </View>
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
  card: {
    borderWidth: 1,
    borderColor: colors.border.default,
    borderRadius: 16,
    backgroundColor: colors.surface.default,
    ...shadows.card,
  },
  block: { padding: 16, gap: 8 },
  blockDivider: { borderBottomWidth: 1, borderBottomColor: colors.border.subtle },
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
  row: { flexDirection: "row", justifyContent: "space-between", gap: 12 },
  rowLabel: {
    ...typography.p,
    ...fontVariants.inter.regular,
    color: colors.text.secondary,
  },
  // À direita, como no USR 17.17.
  rowValue: {
    ...typography.p,
    ...fontVariants.inter.medium,
    flex: 1,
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
  avatar: {
    width: 40,
    height: 40,
    overflow: "hidden",
    alignItems: "center",
    justifyContent: "center",
    borderRadius: 20,
    backgroundColor: colors.surface.tint,
  },
  avatarImage: { width: "100%", height: "100%" },
  initials: {
    ...typography.p,
    ...fontVariants.inter.semiBold,
    color: colors.brand.primary,
  },
});
