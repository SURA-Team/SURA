import { StyleSheet, View } from "react-native";
import Svg, { Path } from "react-native-svg";
import { colors } from "@/theme";

// Caixa justa do desenho da marca, medida sobre o path original. O SVG de
// origem vem numa viewBox 38x45 com um clipPath que corta a ponta direita (o
// traçado vai até x = 38.33); usar os limites reais evita esse corte e faz a
// proporção do container bater exatamente com a do desenho.
const ICON_VIEW_BOX = "0.115 0.36 38.2175 44.4125";
const ICON_ASPECT_RATIO = 38.2175 / 44.4125;

export default function Logo({
  size,
  iconSize = 45,
  background = false,
  backgroundColor = "transparent",
  backgroundRadius,
  iconColor = colors.text.onBrand,
  color,
  style,
  ...viewProps
}) {
  const containerSize = size ?? iconSize;
  const iconHeight = Math.min(iconSize, containerSize);
  const iconWidth = iconHeight * ICON_ASPECT_RATIO;
  const resolvedIconColor = color ?? iconColor;

  return (
    <View
      accessibilityLabel="S.U.R.A."
      accessibilityRole="image"
      style={[
        styles.container,
        {
          width: background ? containerSize : iconWidth,
          height: background ? containerSize : iconHeight,
          borderRadius: background
            ? (backgroundRadius ?? containerSize * 0.3)
            : 0,
          backgroundColor: background ? backgroundColor : "transparent",
        },
        style,
      ]}
      {...viewProps}
    >
      <Svg
        width={iconWidth}
        height={iconHeight}
        viewBox={ICON_VIEW_BOX}
        fill="none"
      >
        <Path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M17.9912 1.37535C9.94191 8.03662 3.6554 19.6847 1.298 32.3053C0.642459 35.8141 0.113037 40.9541 0.113037 43.8078V44.7374L0.635497 44.7362C1.94794 44.7331 5.21766 44.4356 6.78409 44.177C13.9399 42.9945 18.0831 39.7554 18.9886 34.6359C19.2226 33.3129 19.34 33.0242 19.34 33.7714C19.34 34.59 19.8682 36.3713 20.4674 37.5735C21.1206 38.8839 22.5248 40.4496 23.8308 41.3245C26.8157 43.3241 30.8039 44.3811 36.4644 44.6738L38.3324 44.7705L38.2446 42.0407C37.9797 33.8277 36.0503 25.493 32.6994 18.0875C29.5171 11.0547 24.7409 4.6698 19.7424 0.766392L19.2199 0.358398L17.9912 1.37535ZM19.1582 11.6309C19.1137 11.8198 19.003 12.3144 18.9121 12.7299C18.2096 15.9444 15.2224 19.3627 11.9205 20.7307C11.3921 20.9495 10.5113 21.2208 9.96323 21.3334C9.41497 21.4461 8.94656 21.5581 8.92217 21.5821C8.89781 21.6061 9.20989 21.6675 9.6156 21.7186C11.5038 21.9563 14.0204 23.2885 15.7285 24.9547C17.5807 26.7616 18.4696 28.4246 19.1437 31.3436C19.2288 31.7121 19.2579 31.6611 19.4179 30.8629C20.0979 27.4712 22.6353 24.2938 25.986 22.6382C26.7848 22.2435 28.4076 21.7384 29.2322 21.6278C29.4513 21.5985 29.1672 21.489 28.466 21.3326C24.0171 20.3412 20.3061 16.587 19.4187 12.1804C19.2795 11.4894 19.2206 11.3651 19.1582 11.6309Z"
          fill={resolvedIconColor}
        />
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
  },
});
