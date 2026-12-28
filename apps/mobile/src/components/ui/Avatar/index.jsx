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
  const initialsSize = colored ? Math.round(size * 0.45) : size <= 24 ? 10 : 12;

  return (
    <View
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
      style={[styles.avatar, circle, style]}
    >
      {uri ? (
        <Image contentFit="cover" source={{ uri }} style={StyleSheet.absoluteFill} />
      ) : (
        <Text style={[styles.initials, colored && styles.initialsOnColor, { fontSize: initialsSize }]}>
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
  initialsOnColor: { color: colors.text.onBrand },
});
