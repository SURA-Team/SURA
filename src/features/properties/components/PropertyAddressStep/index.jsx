import SelectField from "@/components/ui/SelectField";
import TextField from "@/components/ui/TextField";
import PropertyFormCard from "@/features/properties/components/PropertyFormCard";
import { maskZipCode } from "@/features/properties/property-form-model";

export default function PropertyAddressStep({ values, errors, options, onChange }) {
  return (
    <PropertyFormCard
      description="Informe a localização da propriedade."
      title="Endereço"
    >
      <TextField
        error={errors.zipCode}
        keyboardType="number-pad"
        label="CEP"
        onChangeText={(value) => onChange("zipCode", maskZipCode(value))}
        placeholder="Ex.: 80420-100"
        value={values.zipCode}
      />

      <SelectField
        error={errors.state}
        label="Estado"
        onChange={(value) => onChange("state", value)}
        options={options.states}
        placeholder="Selecione o estado"
        value={values.state}
      />

      <TextField
        autoCapitalize="words"
        error={errors.city}
        label="Cidade"
        onChangeText={(value) => onChange("city", value)}
        placeholder="Ex.: Curitiba"
        value={values.city}
      />

      <TextField
        error={errors.addressLine}
        label="Endereço completo"
        onChangeText={(value) => onChange("addressLine", value)}
        placeholder="Ex.: R. Bento Viana, 1250 – Batel"
        value={values.addressLine}
      />
    </PropertyFormCard>
  );
}
