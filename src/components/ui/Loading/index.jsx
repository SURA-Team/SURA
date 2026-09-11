import { useEffect, useState } from "react";
import { Animated, Easing } from "react-native";
import Svg, { Path } from "react-native-svg";

export default function Loading({
  size = 62,
  color = "#5E5AD9",
  accessible = true,
  accessibilityLabel = "Carregando",
  style,
}) {
  const [rotation] = useState(() => new Animated.Value(0));

  useEffect(() => {
    const animation = Animated.loop(
      Animated.timing(rotation, {
        toValue: 1,
        duration: 900,
        easing: Easing.linear,
        isInteraction: false,
        useNativeDriver: true,
      }),
    );

    animation.start();

    return () => animation.stop();
  }, [rotation]);

  const rotate = rotation.interpolate({
    inputRange: [0, 1],
    outputRange: ["0deg", "360deg"],
  });

  return (
    <Animated.View
      accessible={accessible}
      accessibilityLabel={accessible ? accessibilityLabel : undefined}
      accessibilityRole={accessible ? "progressbar" : undefined}
      style={[{ width: size, height: size, transform: [{ rotate }] }, style]}
    >
      <Svg width={size} height={size} viewBox="0 0 62 62" fill="none">
        <Path
          d="M3 31C3 15.536 15.536 3 31 3C46.464 3 59 15.536 59 31C59 46.464 46.464 59 31 59C25.6922 59 20.7294 57.5231 16.5 54.9579"
          stroke={color}
          strokeWidth={6}
          strokeLinecap="round"
        />
      </Svg>
    </Animated.View>
  );
}
