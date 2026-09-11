import PropertyFormCard from "@/features/properties/components/PropertyFormCard";
import PropertyFormField from "@/features/properties/components/PropertyFormField";
import PropertyFormSelect from "@/features/properties/components/PropertyFormSelect";
import { maskDocument } from "@/features/properties/property-form-model";

export default function PropertyDataStep({ values, errors, options, onChange }) {
  return (
    <PropertyFormCard
      description="Preencha as informações cadastrais da propriedade."
      title="Dados básicos"
    >
      <PropertyFormField
        autoCapitalize="words"
        error={errors.name}
        label="Nome da propriedade"
        onChangeText={(value) => onChange("name", value)}
        placeholder="Ex.: Rede Andrade Curitiba"
        value={values.name}
      />

      <PropertyFormSelect
        error={errors.type}
        label="Tipo de propriedade"
        onChange={(value) => onChange("type", value)}
        options={options.types}
        placeholder="Selecione o tipo"
        value={values.type}
      />

      <PropertyFormField
        error={errors.document}
        keyboardType="number-pad"
        label="CNPJ"
        onChangeText={(value) => onChange("document", maskDocument(value))}
        placeholder="Ex.: 10.039.558/0001-64"
        value={values.document}
      />

      <PropertyFormSelect
        error={errors.status}
        label="Status"
        onChange={(value) => onChange("status", value)}
        options={options.statuses}
        placeholder="Selecione o status"
        value={values.status}
      />
    </PropertyFormCard>
  );
}
