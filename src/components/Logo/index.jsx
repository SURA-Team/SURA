import { StyleSheet, View } from "react-native";
import Svg, { Path } from "react-native-svg";
import { colors } from "../../theme";

const ICON_ASPECT_RATIO = 38 / 45;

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
        viewBox="0 0 38 45"
        fill="none"
      >
        <Path
          fillRule="evenodd"
          clipRule="evenodd"
          d="M17.6147 1.02238C9.68403 7.71917 3.49015 19.4294 1.1675 32.1173C0.521619 35.6448 0 40.8122 0 43.6811V44.6157L0.514761 44.6144C1.80787 44.6114 5.02939 44.3123 6.57274 44.0523C13.6231 42.8635 17.7053 39.6072 18.5974 34.4604C18.8279 33.1303 18.9436 32.8401 18.9436 33.5912C18.9436 34.4142 19.464 36.205 20.0544 37.4135C20.698 38.7309 22.0815 40.3051 23.3682 41.1846C26.3092 43.1948 30.2386 44.2575 35.8156 44.5518L37.6561 44.6489L37.5697 41.9046C37.3087 33.6478 35.4076 25.2687 32.1061 17.8237C28.9707 10.7533 24.2649 4.3344 19.3401 0.410169L18.8253 0L17.6147 1.02238ZM18.7645 11.3327C18.7207 11.5225 18.6116 12.0197 18.522 12.4375C17.8299 15.6691 14.8867 19.1057 11.6334 20.4809C11.1129 20.7009 10.2451 20.9737 9.70503 21.0869C9.16485 21.2002 8.70335 21.3127 8.67932 21.3369C8.65531 21.3611 8.96279 21.4228 9.36252 21.4742C11.2229 21.7131 13.7024 23.0524 15.3854 24.7275C17.2103 26.5441 18.0861 28.2159 18.7502 31.1505C18.8341 31.5209 18.8628 31.4696 19.0203 30.6672C19.6904 27.2574 22.1904 24.0631 25.4917 22.3986C26.2787 22.0019 27.8776 21.4941 28.6901 21.3829C28.9059 21.3533 28.626 21.2433 27.9351 21.0861C23.5518 20.0894 19.8955 16.3152 19.0212 11.8851C18.8841 11.1904 18.826 11.0654 18.7645 11.3327Z"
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
