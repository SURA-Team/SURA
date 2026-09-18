import { Platform } from "react-native";
import Svg, { Circle, Line, Path, Rect } from "react-native-svg";
import { colors } from "@/theme";

const icons = {
  "alert-circle": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={9} stroke={color} strokeWidth={1.8} />
        <Path d="M12 7V12M12 16V16.1" stroke={color} strokeWidth={1.8} strokeLinecap="round" />
      </>
    ),
  },
  "check-circle": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={9} stroke={color} strokeWidth={1.8} />
        <Path d="M8 12L11 15L16 9" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  "clock-outline": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={9} stroke={color} strokeWidth={1.8} />
        <Path d="M12 7V12L15.5 14" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
      </>
    ),
  },
  bell: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M18 8A6 6 0 0 0 6 8C6 15 3 16 3 17H21C21 16 18 15 18 8ZM10 21H14M12 2V3" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
  star: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M12 3L15 9L21.5 10L16.8 14.6L17.9 21L12 18L6.1 21L7.2 14.6L2.5 10L9 9Z" stroke={color} strokeWidth={1.6} strokeLinecap="round" strokeLinejoin="round" />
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
  error: {
    viewBox: "0 0 64 64",
    content: () => (
      <>
        <Path
          d="M32 63C49.1208 63 63 49.1208 63 32C63 14.8792 49.1208 1 32 1C14.8792 1 1 14.8792 1 32C1 49.1208 14.8792 63 32 63Z"
          fill="#FDECEC"
        />
        <Path
          d="M32 62.5C48.8447 62.5 62.5 48.8447 62.5 32C62.5 15.1553 48.8447 1.5 32 1.5C15.1553 1.5 1.5 15.1553 1.5 32C1.5 48.8447 15.1553 62.5 32 62.5Z"
          stroke="#D93E39"
        />
        <Path
          d="M22 22.5L42.5 43M42.5 22.5L22 43"
          stroke="#D93E39"
          strokeWidth={4}
          strokeLinecap="round"
        />
      </>
    ),
  },
  // Mesma família visual de `confirmed` e `error`, para as confirmações que não
  // são nem um sucesso nem uma recusa: uma pergunta antes de seguir.
  alert: {
    viewBox: "0 0 64 64",
    content: () => (
      <>
        <Path
          d="M32 63C49.1208 63 63 49.1208 63 32C63 14.8792 49.1208 1 32 1C14.8792 1 1 14.8792 1 32C1 49.1208 14.8792 63 32 63Z"
          fill="#FFF6E4"
        />
        <Path
          d="M32 62.5C48.8447 62.5 62.5 48.8447 62.5 32C62.5 15.1553 48.8447 1.5 32 1.5C15.1553 1.5 1.5 15.1553 1.5 32C1.5 48.8447 15.1553 62.5 32 62.5Z"
          stroke="#E5C68C"
        />
        <Path
          d="M32 18V36"
          stroke="#8A5A08"
          strokeWidth={5}
          strokeLinecap="round"
        />
        <Circle cx={32} cy={45} r={3} fill="#8A5A08" />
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
  menu: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M4 7H20M4 12H20M4 17H20" stroke={color} strokeWidth={2} strokeLinecap="round" />
    ),
  },
  close: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={7} stroke={color} strokeWidth={1.7} />
        <Path d="M9.5 9.5L14.5 14.5M14.5 9.5L9.5 14.5" stroke={color} strokeWidth={1.7} strokeLinecap="round" />
      </>
    ),
  },
  home: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M4.5 10.5L12 4.5L19.5 10.5V19H14.5V14H9.5V19H4.5V10.5Z" stroke={color} strokeWidth={1.6} strokeLinejoin="round" />
    ),
  },
  search: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={10.5} cy={10.5} r={5.8} stroke={color} strokeWidth={1.8} />
        <Path d="M15 15L20 20" stroke={color} strokeWidth={1.8} strokeLinecap="round" />
      </>
    ),
  },
  filter: {
    viewBox: "0 0 17 17",
    content: (color) => (
      <Path
        d="M2.125 4.25H14.875M4.25 8.5H12.75M6.375 12.75H10.625"
        stroke={color}
        strokeWidth={1.6}
        strokeLinecap="round"
      />
    ),
  },
  structure: {
    viewBox: "0 0 20 20",
    content: (color) => (
      <Path
        d="M7.32969 9.1125C7.47595 9.03138 7.59785 8.91262 7.68275 8.76851C7.76764 8.62441 7.81244 8.46022 7.8125 8.29297V3.18281C7.81252 3.02569 7.77304 2.87108 7.69771 2.7332C7.62237 2.59532 7.51358 2.47858 7.38135 2.39372C7.24912 2.30885 7.09767 2.25859 6.94094 2.24753C6.78421 2.23648 6.62721 2.265 6.48438 2.33047C5.0174 3.00559 3.77435 4.08658 2.90217 5.44567C2.02998 6.80475 1.56511 8.38513 1.5625 10C1.5625 10.2633 1.575 10.5281 1.59922 10.7891C1.61373 10.9441 1.66664 11.0931 1.75317 11.2226C1.83969 11.3521 1.95711 11.4579 2.09481 11.5307C2.23251 11.6034 2.38616 11.6407 2.54188 11.6391C2.69759 11.6376 2.85048 11.5973 2.98672 11.5219L7.32969 9.1125ZM5.9375 4.84844V7.73906L3.50078 9.09062C3.7389 7.41639 4.61126 5.89766 5.9375 4.84844ZM10 1.5625C9.75136 1.5625 9.5129 1.66127 9.33709 1.83709C9.16127 2.0129 9.0625 2.25136 9.0625 2.5V9.49453L3.06094 12.9898C2.95422 13.052 2.86083 13.1346 2.78614 13.233C2.71145 13.3314 2.65693 13.4435 2.62571 13.563C2.5945 13.6825 2.5872 13.807 2.60424 13.9293C2.62128 14.0516 2.66232 14.1694 2.725 14.2758C3.47411 15.5502 4.54489 16.6054 5.8301 17.3357C7.11532 18.0661 8.56986 18.446 10.0481 18.4374C11.5263 18.4287 12.9763 18.0319 14.2529 17.2866C15.5295 16.5413 16.5879 15.4737 17.3221 14.1906C18.0563 12.9076 18.4405 11.4542 18.4363 9.97596C18.4321 8.49772 18.0396 7.04653 17.2981 5.7677C16.5566 4.48888 15.4922 3.42731 14.2113 2.68929C12.9305 1.95126 11.4782 1.5627 10 1.5625ZM10 16.5625C9.01673 16.5598 8.04649 16.3375 7.16019 15.9117C6.27389 15.4859 5.49393 14.8675 4.87734 14.1016L10.4688 10.843C10.611 10.7608 10.7292 10.6428 10.8115 10.5006C10.8937 10.3584 10.9372 10.1971 10.9375 10.0328V3.50391C12.5809 3.73949 14.074 4.58921 15.1158 5.88185C16.1577 7.17449 16.6708 8.81397 16.552 10.4699C16.4331 12.1259 15.691 13.6752 14.4752 14.8058C13.2593 15.9364 11.6602 16.5641 10 16.5625Z"
        fill={color}
      />
    ),
  },
  building: {
    viewBox: "0 0 18 15",
    content: (color) => (
      <Path
        d="M16.3125 12.375H15.4688V5.01328C15.6557 4.94646 15.8131 4.81584 15.9133 4.6444C16.0135 4.47296 16.05 4.27168 16.0164 4.07598C15.9828 3.88029 15.8813 3.70271 15.7296 3.57449C15.578 3.44628 15.3861 3.37564 15.1875 3.375H12.375V1.63828C12.562 1.57146 12.7194 1.44084 12.8196 1.2694C12.9197 1.09796 12.9562 0.89668 12.9226 0.700984C12.889 0.505288 12.7875 0.32771 12.6359 0.199493C12.4843 0.0712758 12.2923 0.00063526 12.0938 0H1.96875C1.77019 0.00063526 1.57822 0.0712758 1.42661 0.199493C1.275 0.32771 1.17346 0.505288 1.13986 0.700984C1.10627 0.89668 1.14277 1.09796 1.24293 1.2694C1.3431 1.44084 1.50052 1.57146 1.6875 1.63828V12.375H0.84375C0.619974 12.375 0.405362 12.4639 0.247129 12.6221C0.0888949 12.7804 0 12.995 0 13.2188C0 13.4425 0.0888949 13.6571 0.247129 13.8154C0.405362 13.9736 0.619974 14.0625 0.84375 14.0625H16.3125C16.5363 14.0625 16.7509 13.9736 16.9091 13.8154C17.0674 13.6571 17.1562 13.4425 17.1562 13.2188C17.1562 12.995 17.0674 12.7804 16.9091 12.6221C16.7509 12.4639 16.5363 12.375 16.3125 12.375ZM13.7812 5.0625V12.375H12.375V5.0625H13.7812ZM3.375 1.6875H10.6875V12.375H9.5625V9.28125C9.5625 9.05747 9.47361 8.84286 9.31537 8.68463C9.15714 8.52639 8.94253 8.4375 8.71875 8.4375H5.34375C5.11997 8.4375 4.90536 8.52639 4.74713 8.68463C4.58889 8.84286 4.5 9.05747 4.5 9.28125V12.375H3.375V1.6875ZM7.875 12.375H6.1875V10.125H7.875V12.375ZM4.21875 3.65625C4.21875 3.43247 4.30764 3.21786 4.46588 3.05963C4.62411 2.90139 4.83872 2.8125 5.0625 2.8125H5.625C5.84878 2.8125 6.06339 2.90139 6.22162 3.05963C6.37986 3.21786 6.46875 3.43247 6.46875 3.65625C6.46875 3.88003 6.37986 4.09464 6.22162 4.25287C6.06339 4.41111 5.84878 4.5 5.625 4.5H5.0625C4.83872 4.5 4.62411 4.41111 4.46588 4.25287C4.30764 4.09464 4.21875 3.88003 4.21875 3.65625ZM7.59375 3.65625C7.59375 3.43247 7.68264 3.21786 7.84088 3.05963C7.99911 2.90139 8.21372 2.8125 8.4375 2.8125H9C9.22378 2.8125 9.43839 2.90139 9.59662 3.05963C9.75486 3.21786 9.84375 3.43247 9.84375 3.65625C9.84375 3.88003 9.75486 4.09464 9.59662 4.25287C9.43839 4.41111 9.22378 4.5 9 4.5H8.4375C8.21372 4.5 7.99911 4.41111 7.84088 4.25287C7.68264 4.09464 7.59375 3.88003 7.59375 3.65625ZM4.21875 6.46875C4.21875 6.24497 4.30764 6.03036 4.46588 5.87213C4.62411 5.71389 4.83872 5.625 5.0625 5.625H5.625C5.84878 5.625 6.06339 5.71389 6.22162 5.87213C6.37986 6.03036 6.46875 6.24497 6.46875 6.46875C6.46875 6.69253 6.37986 6.90714 6.22162 7.06537C6.06339 7.2236 5.84878 7.3125 5.625 7.3125H5.0625C4.83872 7.3125 4.62411 7.2236 4.46588 7.06537C4.30764 6.90714 4.21875 6.69253 4.21875 6.46875ZM7.59375 6.46875C7.59375 6.24497 7.68264 6.03036 7.84088 5.87213C7.99911 5.71389 8.21372 5.625 8.4375 5.625H9C9.22378 5.625 9.43839 5.71389 9.59662 5.87213C9.75486 6.03036 9.84375 6.24497 9.84375 6.46875C9.84375 6.69253 9.75486 6.90714 9.59662 7.06537C9.43839 7.2236 9.22378 7.3125 9 7.3125H8.4375C8.21372 7.3125 7.99911 7.2236 7.84088 7.06537C7.68264 6.90714 7.59375 6.69253 7.59375 6.46875Z"
        fill={color}
      />
    ),
  },
  plus: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M12 5V19M5 12H19" stroke={color} strokeWidth={2} strokeLinecap="round" />
    ),
  },
  edit: {
    viewBox: "0 0 14 14",
    content: (color) => (
      <Path
        d="M8.75003 2.91599L11.0836 5.24928M12.3518 3.97319C12.6602 3.66486 12.8336 3.24664 12.8336 2.81054C12.8337 2.37444 12.6605 1.95618 12.3521 1.64777C12.0437 1.33936 11.6255 1.16607 11.1893 1.16602C10.7532 1.16596 10.3349 1.33915 10.0264 1.64748L2.24057 9.43426C2.10512 9.5693 2.00495 9.73557 1.94888 9.91842L1.17823 12.457C1.16315 12.5075 1.16201 12.5611 1.17493 12.6121C1.18785 12.6632 1.21435 12.7098 1.25162 12.747C1.28888 12.7842 1.33552 12.8106 1.38659 12.8234C1.43766 12.8363 1.49125 12.835 1.54168 12.8199L4.08115 12.0499C4.26385 11.9943 4.43012 11.8948 4.56536 11.76L12.3518 3.97319Z"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
      />
    ),
  },
  trash: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Path
          d="M4 6.5H20M9.5 6.5V4.5H14.5V6.5M6.5 6.5L7.4 19C7.44 19.84 8.13 20.5 8.97 20.5H15.03C15.87 20.5 16.56 19.84 16.6 19L17.5 6.5"
          fill="none"
          stroke={color}
          strokeWidth={1.7}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <Path
          d="M10 10V17M14 10V17"
          stroke={color}
          strokeWidth={1.7}
          strokeLinecap="round"
        />
      </>
    ),
  },
  "minus-circle": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <>
        <Circle cx={12} cy={12} r={8.5} fill="none" stroke={color} strokeWidth={1.7} />
        <Path d="M8.5 12H15.5" stroke={color} strokeWidth={1.7} strokeLinecap="round" />
      </>
    ),
  },
  // Duas setas opostas: levar de um lugar para outro, como mover colaboradores
  // entre propriedades.
  transfer: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path
        d="M4 8H18M14.5 4.5L18 8L14.5 11.5M20 16H6M9.5 12.5L6 16L9.5 19.5"
        fill="none"
        stroke={color}
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    ),
  },
  check: {
    viewBox: "0 0 14 14",
    content: (color) => (
      <Path
        d="M11.6664 3.5L5.25036 9.9162L2.33398 6.99975"
        stroke={color}
        strokeWidth={3}
        strokeLinecap="round"
      />
    ),
  },
  upload: {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path
        d="M12 3V15M7 8L12 3L17 8M21 15V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V15"
        stroke={color}
        strokeWidth={2}
        strokeLinecap="round"
      />
    ),
  },
  download: {
    viewBox: "0 0 256 256",
    content: (color) => (
      <Path
        d="M228,144v64a12,12,0,0,1-12,12H40a12,12,0,0,1-12-12V144a12,12,0,0,1,24,0v52H204V144a12,12,0,0,1,24,0Zm-108.49,8.49a12,12,0,0,0,17,0l40-40a12,12,0,0,0-17-17L140,115V32a12,12,0,0,0-24,0v83L96.49,95.51a12,12,0,0,0-17,17Z"
        fill={color}
      />
    ),
  },
  sector: {
    viewBox: "0 0 256 256",
    content: (color) => (
      <Path
        d="M234.36,170A12,12,0,0,1,230,186.37l-96,56a12,12,0,0,1-12.1,0l-96-56a12,12,0,0,1,12.09-20.74l90,52.48L218,165.63A12,12,0,0,1,234.36,170ZM218,117.63,128,170.11,38.05,117.63A12,12,0,0,0,26,138.37l96,56a12,12,0,0,0,12.1,0l96-56A12,12,0,0,0,218,117.63ZM20,80a12,12,0,0,1,6-10.37l96-56a12.06,12.06,0,0,1,12.1,0l96,56a12,12,0,0,1,0,20.74l-96,56a12,12,0,0,1-12.1,0l-96-56A12,12,0,0,1,20,80Zm35.82,0L128,122.11,200.18,80,128,37.89Z"
        fill={color}
      />
    ),
  },
  "chevron-left": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M14.5 6.5L9 12L14.5 17.5" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
  "chevron-right": {
    viewBox: "0 0 24 24",
    content: (color) => (
      <Path d="M9.5 6.5L15 12L9.5 17.5" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
};

export const iconNames = Object.keys(icons);

export default function Icon({
  name,
  size = 24,
  color = colors.icon.default,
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
