import type { Meta, StoryObj } from "@storybook/react-vite";

import Input from "./input";

function LeftIcon() {
  return (
    <span
      style={{
        color: "var(--color-text-muted)",
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      ☆
    </span>
  );
}

function RightIcon() {
  return (
    <span
      style={{
        color: "var(--color-text-muted)",
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      ⌄
    </span>
  );
}

const stackStyle = {
  display: "grid",
  gap: "1rem",
  maxWidth: "26rem",
};

const matrixStyle = {
  display: "grid",
  gridTemplateColumns: "repeat(2, minmax(0, 1fr))",
  gap: "1.5rem",
};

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
          "Campo de entrada com matriz de state, size e style, além de composição com label, ícones e helper text.",
      },
    },
  },
} satisfies Meta<typeof Input>;

export default meta;

type Story = StoryObj<typeof meta>;

export const Playground: Story = {
  args: {
    leftIcon: <LeftIcon />,
    rightIcon: <RightIcon />,
  },
};

export const Sizes: Story = {
  render: () => (
    <div style={stackStyle}>
      <Input
        helperText="Helper text"
        label="Large"
        leftIcon={<LeftIcon />}
        placeholder="Placeholder"
        rightIcon={<RightIcon />}
        size="large"
      />
      <Input
        helperText="Helper text"
        label="Medium"
        leftIcon={<LeftIcon />}
        placeholder="Placeholder"
        rightIcon={<RightIcon />}
        size="medium"
      />
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};

export const Styles: Story = {
  render: () => (
    <div style={stackStyle}>
      <Input
        helperText="Outline helper text"
        label="Outline"
        leftIcon={<LeftIcon />}
        placeholder="Placeholder"
        rightIcon={<RightIcon />}
        style="outline"
      />
      <Input
        helperText="Filled helper text"
        label="Filled"
        leftIcon={<LeftIcon />}
        placeholder="Placeholder"
        rightIcon={<RightIcon />}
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
      <Input helperText="Helper text" label="Default" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="default" />
      <Input helperText="Helper text" label="Filled state" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="filled" />
      <Input helperText="Helper text" label="Hover" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="hover" />
      <Input helperText="Helper text" label="Focus" leftIcon={<LeftIcon />} placeholder="Typing" rightIcon={<RightIcon />} state="focus" value="Typing" />
      <Input helperText="Helper text" label="Disabled" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="disabled" />
      <Input helperText="Success text" label="Success" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="success" />
      <Input helperText="Info text" label="Info" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="info" />
      <Input helperText="Warning text" label="Warning" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="warning" />
      <Input helperText="Error text" label="Error" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} state="error" />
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
        <Input helperText="Helper text" label="Large / Outline / Default" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} size="large" state="default" style="outline" />
        <Input helperText="Helper text" label="Large / Outline / Focus" leftIcon={<LeftIcon />} placeholder="Typing" rightIcon={<RightIcon />} size="large" state="focus" style="outline" value="Typing" />
        <Input helperText="Success text" label="Large / Filled / Success" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} size="large" state="success" style="filled" />
      </div>
      <div style={stackStyle}>
        <Input helperText="Helper text" label="Medium / Outline / Default" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} size="medium" state="default" style="outline" />
        <Input helperText="Warning text" label="Medium / Filled / Warning" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} size="medium" state="warning" style="filled" />
        <Input helperText="Error text" label="Medium / Outline / Error" leftIcon={<LeftIcon />} placeholder="Placeholder" rightIcon={<RightIcon />} size="medium" state="error" style="outline" />
      </div>
    </div>
  ),
  parameters: {
    controls: { disable: true },
  },
};
