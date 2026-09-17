import { StyleSheet, View } from "react-native";
import Svg, { Path } from "react-native-svg";
import { colors } from "@/theme";

// O desenho ocupa a viewBox inteira, então a proporção do container é a dela.
const ICON_VIEW_BOX = "0 0 376 456";
const ICON_ASPECT_RATIO = 376 / 456;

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
          d="M188 0C285 77 376 270 376 456C272 456 188 426 188 340C188 426 104 456 0 456C0 270 91 77 188 0ZM188 116C197 168 233 207 286 217C233 227 197 266 188 318C179 266 143 227 90 217C143 207 179 168 188 116Z"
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
