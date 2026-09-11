import PropertyFormCard from "@/features/properties/components/PropertyFormCard";
import PropertyFormField from "@/features/properties/components/PropertyFormField";
import PropertyFormSelect from "@/features/properties/components/PropertyFormSelect";
import { maskPhone } from "@/features/properties/property-form-model";

export default function PropertyContactStep({ values, errors, options, onChange }) {
  return (
    <PropertyFormCard
      description="Adicione o responsável e informações de contato."
      title="Contato e observações"
    >
      <PropertyFormSelect
        error={errors.managerId}
        label="Responsável"
        onChange={(value) => onChange("managerId", value)}
        options={options.managers}
        placeholder="Selecione o responsável"
        value={values.managerId}
      />

      <PropertyFormField
        error={errors.phone}
        keyboardType="phone-pad"
        label="Telefone de contato"
        onChangeText={(value) => onChange("phone", maskPhone(value))}
        placeholder="Ex.: (41) 99999-0000"
        value={values.phone}
      />

      <PropertyFormField
        autoCapitalize="none"
        error={errors.email}
        keyboardType="email-address"
        label="E-mail"
        onChangeText={(value) => onChange("email", value)}
        placeholder="Ex.: unidade@redeandrade.com.br"
        value={values.email}
      />

      <PropertyFormField
        error={errors.notes}
        label="Observações"
        multiline
        onChangeText={(value) => onChange("notes", value)}
        placeholder="Informações adicionais sobre a propriedade..."
        value={values.notes}
      />
    </PropertyFormCard>
  );
}
