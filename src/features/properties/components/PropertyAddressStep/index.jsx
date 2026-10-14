import FormSection from "@/components/ui/FormSection";
import InlineNotice from "@/components/ui/InlineNotice";
import SelectField from "@/components/ui/SelectField";
import TextField, { FIELD_APPEARANCES } from "@/components/ui/TextField";
import { maskZipCode } from "@/features/properties/property-form-model";

/** Endereço (PROP 02.2 e 04.2). A região é derivada da UF pelo servidor. */
export default function PropertyAddressStep({
  values,
  errors,
  options,
  onChange,
  isEditing,
  notice,
}) {
  const appearance = isEditing ? FIELD_APPEARANCES.EDIT : FIELD_APPEARANCES.DEFAULT;

  return (
    <FormSection
      appearance={appearance}
      description="Informe a localização da propriedade."
      title="Endereço"
    >
      {notice ? <InlineNotice message={notice} /> : null}

      <TextField
        appearance={appearance}
        error={errors.zipCode}
        keyboardType="number-pad"
        label="CEP"
        onChangeText={(value) => onChange("zipCode", maskZipCode(value))}
        placeholder="Ex.: 80420-100"
        value={values.zipCode}
      />

      <SelectField
        appearance={appearance}
        error={errors.stateCode}
        label="Estado"
        onChange={(value) => onChange("stateCode", value)}
        options={options.states}
        placeholder="Selecione o estado"
        value={values.stateCode}
      />

      <TextField
        appearance={appearance}
        autoCapitalize="words"
        error={errors.city}
        label="Cidade"
        onChangeText={(value) => onChange("city", value)}
        placeholder="Ex.: Curitiba"
        value={values.city}
      />

      <TextField
        appearance={appearance}
        error={errors.addressLine}
        label="Endereço completo"
        onChangeText={(value) => onChange("addressLine", value)}
        placeholder="Ex.: R. Bento Viana, 1250 – Batel"
        value={values.addressLine}
      />
    </FormSection>
  );
}
