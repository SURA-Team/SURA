import { Image } from "expo-image";
import { StyleSheet, Text, View } from "react-native";
import { colors, fontVariants } from "@/theme";

/** Iniciais do primeiro e do último nome: "Julio Souza" -> "JS". */
export function getInitials(name = "") {
  const parts = String(name).trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "";

  const first = parts[0][0];
  const last = parts.length > 1 ? parts[parts.length - 1][0] : "";

  return `${first}${last}`.toUpperCase();
}

/** A cor do avatar `colored`: a mesma pessoa tem sempre a mesma cor. */
export function avatarColor(name = "") {
  const palette = colors.wireframe.avatarPalette;
  let hash = 0;
  for (const char of String(name)) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;

  return palette[hash % palette.length];
}

// Letra do avatar `colored` nos frames, pelo diâmetro (PROP 09, TAR 35.01 e 35.11).
// Nos diâmetros que os frames não mostram, 45%, como no de 40.
const COLORED_INITIALS_SIZES = { 32: 16, 40: 18, 48: 24 };

/**
 * Avatar circular: a foto, quando houver, ou as iniciais sobre o lilás dos
 * wireframes (PROP 05). Decorativo para leitores de tela: o nome sempre
 * aparece ao lado.
 *
 * `colored` segue as listas de pessoas dos frames PROP 09 e PROP 13: iniciais
 * brancas, maiores, sobre uma cor da paleta escolhida pelo nome.
 *
 * @param {string} [name] nome da pessoa, para as iniciais.
 * @param {string} [uri] foto.
 * @param {number} [size] diâmetro.
 * @param {number} [borderWidth] anel branco, usado na pilha de avatares.
 * @param {boolean} [colored] iniciais brancas sobre a cor da pessoa.
 */
export default function Avatar({ name, uri, size = 36, borderWidth = 0, colored = false, style }) {
  const circle = {
    width: size,
    height: size,
    borderRadius: size / 2,
    borderWidth,
    ...(colored ? { backgroundColor: avatarColor(name) } : null),
  };
  const defaultInitialsSize = size <= 24 ? 10 : 12;
  const initialsSize = colored
    ? (COLORED_INITIALS_SIZES[size] ?? Math.round(size * 0.45))
    : defaultInitialsSize;

  return (
    <View
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[styles.avatar, circle, style]}
    >
      {uri ? (
        <Image contentFit="cover" source={{ uri }} style={StyleSheet.absoluteFill} />
      ) : (
        // As iniciais coloridas quase enchem o círculo: com a letra grande do sistema, ou
        // com duas letras largas ("MM"), elas quebrariam em duas linhas.
        <Text
          allowFontScaling={!colored}
          style={[
            styles.initials,
            colored && [styles.initialsOnColor, { width: size * 2 }],
            { fontSize: initialsSize },
          ]}
        >
          {getInitials(name)}
        </Text>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  avatar: {
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
    borderColor: colors.surface.default,
    backgroundColor: colors.wireframe.avatarInitials,
  },
  initials: { ...fontVariants.inter.semiBold, color: colors.brand.deep },
  initialsOnColor: { textAlign: "center", color: colors.text.onBrand },
});
