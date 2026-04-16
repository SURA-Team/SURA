import type { CSSProperties } from "react";
import type { Meta, StoryObj } from "@storybook/react-vite";

import starDefault from "../../../../assets/icons/star/star-default.svg";
import starDisabled from "../../../../assets/icons/star/star-disabled.svg";
import starError from "../../../../assets/icons/star/star-error.svg";
import starFocus from "../../../../assets/icons/star/star-focus.svg";
import starInfo from "../../../../assets/icons/star/star-info.svg";
import starSuccess from "../../../../assets/icons/star/star-success.svg";
import starWarning from "../../../../assets/icons/star/star-warning.svg";
import Input, { type InputState } from "./input";

const stackStyle: CSSProperties = {
  display: "grid",
  gap: "1rem",
  maxWidth: "26rem",
};

const matrixStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
  gap: "1.5rem",
};

const iconStyle: CSSProperties = {
  display: "inline-flex",
  alignItems: "center",
  justifyContent: "center",
};

const starIconByState: Record<InputState, string> = {
  default: starDefault,
  filled: starDefault,
  hover: starDefault,
  focus: starFocus,
  disabled: starDisabled,
  success: starSuccess,
  info: starInfo,
  warning: starWarning,
  error: starError,
};

function StarIcon({ state = "default" }: { state?: InputState }) {
  return <img alt="" src={starIconByState[state]} style={iconStyle} />;
}

function RightStarIcon({ state = "default" }: { state?: InputState }) {
  return <img alt="" src={starIconByState[state]} style={iconStyle} />;
}

function InputExample({
  helperText = "Helper text",
  label,
  placeholder = "Placeholder",
  size = "large",
  state = "default",
  style = "outline",
  value,
}: {
  helperText?: string;
  label: string;
  placeholder?: string;
  size?: "large" | "medium";
  state?: InputState;
  style?: "outline" | "filled";
  value?: string;
}) {
  return (
    <Input
      helperText={helperText}
      label={label}
      leftIcon={<StarIcon state={state} />}
      placeholder={placeholder}
      rightIcon={<RightStarIcon state={state} />}
      size={size}
      state={state}
      style={style}
      value={value}
    />
  );
}

const meta = {
  title: "UI/Input",
  component: Input,
  tags: ["autodocs"],
  args: {
    label: "Label",
    helperText: "Helper text",
    placeholder: "Placeholder",
    size: "large",
    style: "outline",
    state: "default",
  },
  argTypes: {
    state: {
      control: "select",
      options: [
        "default",
        "filled",
        "hover",
        "focus",
        "disabled",
        "success",
        "info",
        "warning",
        "error",
      ],
      description: "Define o estado visual do campo.",
    },
    size: {
      control: "select",
      options: ["large", "medium"],
      description: "Define a altura do input conforme o design system.",
    },
    style: {
      control: "inline-radio",
      options: ["outline", "filled"],
      description: "Define o estilo base do campo.",
    },
    label: {
      control: "text",
      description: "Texto exibido acima do campo.",
    },
    helperText: {
      control: "text",
      description: "Texto de apoio exibido abaixo do campo.",
    },
    placeholder: {
      control: "text",
      description: "Placeholder exibido no input.",
    },
    leftIcon: {
      table: { disable: true },
    },
    rightIcon: {
      table: { disable: true },
    },
    disabled: {
      table: { disable: true },
    },
    onChange: {
      action: "changed",
    },
  },
  parameters: {
    docs: {
      description: {
        component:
          "Campo de entrada com matriz de state, size e style, além de composição com label, helper text e ícones decorativos baseados nos assets de star.",
      },
    },
  },
} satisfies Meta<typeof Input>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Playground: Story = {
  args: {
    leftIcon: <StarIcon state="default" />,
    rightIcon: <RightStarIcon state="default" />,
  },
};

export const Sizes: Story = {
  render: () => (
    <div style={stackStyle}>
      <InputExample label="Large" size="large" />
      <InputExample label="Medium" size="medium" />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};

export const Styles: Story = {
  render: () => (
    <div style={stackStyle}>
      <InputExample label="Outline" style="outline" />
      <InputExample
        helperText="Filled helper text"
        label="Filled"
        style="filled"
      />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};

export const States: Story = {
  render: () => (
    <div style={stackStyle}>
      <InputExample label="Default" state="default" />
      <InputExample label="Filled state" state="filled" />
      <InputExample label="Hover" state="hover" />
      <InputExample
        label="Focus"
        placeholder="Typing"
        state="focus"
        value="Typing"
      />
      <InputExample label="Disabled" state="disabled" />
      <InputExample helperText="Success text" label="Success" state="success" />
      <InputExample helperText="Info text" label="Info" state="info" />
      <InputExample
        helperText="Warning text"
        label="Warning"
        state="warning"
      />
      <InputExample helperText="Error text" label="Error" state="error" />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};

export const Matrix: Story = {
  render: () => (
    <div style={matrixStyle}>
      <div style={stackStyle}>
        <InputExample label="Large / Outline / Default" />
        <InputExample
          label="Large / Outline / Focus"
          placeholder="Typing"
          state="focus"
          value="Typing"
        />
        <InputExample
          helperText="Success text"
          label="Large / Filled / Success"
          state="success"
          style="filled"
        />
      </div>
      <div style={stackStyle}>
        <InputExample label="Medium / Outline / Default" size="medium" />
        <InputExample
          helperText="Warning text"
          label="Medium / Filled / Warning"
          size="medium"
          state="warning"
          style="filled"
        />
        <InputExample
          helperText="Error text"
          label="Medium / Outline / Error"
          size="medium"
          state="error"
        />
      </div>
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};
