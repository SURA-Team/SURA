import { Platform } from "react-native";
import Svg, { Circle, Line, Path, Rect } from "react-native-svg";

const icons = {
  search: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={10.5} cy={10.5} r={6.5} stroke={color} strokeWidth={1.8} />
        <Path d="m16 16 4.5 4.5" stroke={color} strokeWidth={1.8} strokeLinecap="round" />
      </>
    ),
  },
  bell: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9ZM10 21h4" stroke={color} strokeWidth={1.7} strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
  menu: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M5 6h14M5 12h14M5 18h14" stroke={color} strokeWidth={1.7} strokeLinecap="round" />
    ),
  },
  check: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="m5 12 4.5 4.5L19 7" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
  "check-circle": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={9} stroke={color} strokeWidth={1.7} />
        <Path d="m8 12 3 3 5-6" stroke={color} strokeWidth={1.7} strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  "alert-circle": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={9} stroke={color} strokeWidth={1.7} />
        <Path d="M12 6.5v7M12 17h.01" stroke={color} strokeWidth={1.9} strokeLinecap="round" />
      </>
    ),
  },
  timer: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={13} r={8} stroke={color} strokeWidth={1.7} />
        <Path d="M10 2h4M18 5l2-2M12 8v5l3 2" stroke={color} strokeWidth={1.7} strokeLinecap="round" />
      </>
    ),
  },
  star: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="m12 2 3.1 6.3 7 .9-5.1 5 1.2 7L12 18l-6.2 3.2 1.2-7-5.1-5 7-.9L12 2Z" stroke={color} strokeWidth={1.5} strokeLinejoin="round" />
    ),
  },
  "arrow-left": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path
        d="M19 12H5M12 5L5 12L12 19"
        fill="none"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ),
  },
  "arrow-down": {
    viewBox: "0 0 20 20",
    content: (color) => (
      <Path
        d="M5.5 7.5L10 12L14.5 7.5"
        stroke={color}
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ),
  },
  "arrow-up": {
    viewBox: "0 0 20 20",
    content: (color) => (
      <Path
        d="M5.5 12.5L10 8L14.5 12.5"
        stroke={color}
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ),
  },
  clock: {
    viewBox: "0 0 36 36",
    content: (color) => (
      <>
        <Path
          d="M24 0H12C5.37258 0 0 5.37258 0 12V24C0 30.6274 5.37258 36 12 36H24C30.6274 36 36 30.6274 36 24V12C36 5.37258 30.6274 0 24 0Z"
          fill="#DEDDFF"
        />
        <Path
          d="M18 10.5V18L22.5 20.5M27 18C27 22.9706 22.9706 27 18 27C13.0294 27 9 22.9706 9 18C9 13.0294 13.0294 9 18 9C22.9706 9 27 13.0294 27 18Z"
          stroke={color}
          strokeWidth={1.7}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </>
    ),
  },
  support: {
    viewBox: "0 0 44 44",
    content: (color) => (
      <>
        <Path
          d="M30 0H14C6.26801 0 0 6.26801 0 14V30C0 37.732 6.26801 44 14 44H30C37.732 44 44 37.732 44 30V14C44 6.26801 37.732 0 30 0Z"
          fill="#DEDDFF"
        />
        <Path
          d="M14 15.5C14 13.567 15.567 12 17.5 12H26.5C28.433 12 30 13.567 30 15.5V22.5C30 24.433 28.433 26 26.5 26H22L17.5 30V26C15.567 26 14 24.433 14 22.5V15.5Z"
          stroke={color}
          strokeWidth={1.8}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <Path
          d="M18 18H26M18 22H23"
          stroke={color}
          strokeWidth={1.8}
          strokeLinecap="round"
        />
      </>
    ),
  },
  attachment: {
    viewBox: "0 0 40 40",
    content: (color) => (
      <>
        <Path
          d="M28 0H12C5.37258 0 0 5.37258 0 12V28C0 34.6274 5.37258 40 12 40H28C34.6274 40 40 34.6274 40 28V12C40 5.37258 34.6274 0 28 0Z"
          fill="#EFEEFF"
        />
        <Path
          d="M20 13V27M13 20H27"
          stroke={color}
          strokeWidth={1.8}
          strokeLinecap="round"
        />
        <Path
          d="M24 10.75H16C13.1005 10.75 10.75 13.1005 10.75 16V24C10.75 26.8995 13.1005 29.25 16 29.25H24C26.8995 29.25 29.25 26.8995 29.25 24V16C29.25 13.1005 26.8995 10.75 24 10.75Z"
          stroke={color}
          strokeWidth={1.5}
        />
      </>
    ),
  },
  security: {
    viewBox: "0 0 16 16",
    content: (color) => (
      <>
        <Path
          d="M8 2L13 4V7.5C13 10.7 10.9 13.5 8 14.5C5.1 13.5 3 10.7 3 7.5V4L8 2Z"
          stroke={color}
          strokeWidth={1.4}
          strokeLinejoin="round"
        />
        <Path
          d="M8 6V8.4M8 11H8.01"
          stroke={color}
          strokeWidth={1.4}
          strokeLinecap="round"
        />
      </>
    ),
  },
  confirmed: {
    viewBox: "0 0 64 64",
    content: () => (
      <>
        <Path
          d="M32 63C49.1208 63 63 49.1208 63 32C63 14.8792 49.1208 1 32 1C14.8792 1 1 14.8792 1 32C1 49.1208 14.8792 63 32 63Z"
          fill="#E8F7EF"
        />
        <Path
          d="M32 62.5C48.8447 62.5 62.5 48.8447 62.5 32C62.5 15.1553 48.8447 1.5 32 1.5C15.1553 1.5 1.5 15.1553 1.5 32C1.5 48.8447 15.1553 62.5 32 62.5Z"
          stroke="#B6E7CE"
        />
        <Path
          d="M20 32.5L28.2 40.5L44.5 23.5"
          stroke="#087443"
          strokeWidth={5}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </>
    ),
  },
  lock: {
    viewBox: "0 0 256 256",
    content: (color) => (
      <>
        <Rect width={256} height={256} fill="none" />
        <Circle
          cx={128}
          cy={140}
          r={20}
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Line
          x1={128}
          y1={160}
          x2={128}
          y2={184}
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Rect
          x={40}
          y={88}
          width={176}
          height={128}
          rx={8}
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Path
          d="M88,88V56a40,40,0,0,1,80,0V88"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
      </>
    ),
  },
  eye: {
    viewBox: "0 0 256 256",
    content: (color) => (
      <>
        <Rect width={256} height={256} fill="none" />
        <Path
          d="M128,56C48,56,16,128,16,128s32,72,112,72,112-72,112-72S208,56,128,56Z"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Circle
          cx={128}
          cy={128}
          r={40}
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
      </>
    ),
  },
  "eye-off": {
    viewBox: "0 0 256 256",
    content: (color) => (
      <>
        <Rect width={256} height={256} fill="none" />
        <Line
          x1={48}
          y1={40}
          x2={208}
          y2={216}
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Path
          d="M154.91,157.6a40,40,0,0,1-53.82-59.2"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Path
          d="M135.53,88.71a40,40,0,0,1,32.3,35.53"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Path
          d="M208.61,169.1C230.41,149.58,240,128,240,128S208,56,128,56a126,126,0,0,0-20.68,1.68"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
        <Path
          d="M74,68.6C33.23,89.24,16,128,16,128s32,72,112,72a118.05,118.05,0,0,0,54-12.6"
          fill="none"
          stroke={color}
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={16}
        />
      </>
    ),
  },
};

export const iconNames = Object.keys(icons);

export default function Icon({
  name,
  size = 24,
  color = "#202534",
  accessibilityLabel,
  ...props
}) {
  const icon = icons[name];

  if (!icon) {
    if (__DEV__) {
      console.warn(`Ícone "${name}" não encontrado.`);
    }

    return null;
  }

  return (
    <Svg
      width={size}
      height={size}
      viewBox={icon.viewBox}
      fill="none"
      accessible={Platform.OS === "web" ? undefined : Boolean(accessibilityLabel)}
      accessibilityLabel={accessibilityLabel}
      {...props}
    >
      {icon.content(color)}
    </Svg>
  );
}
