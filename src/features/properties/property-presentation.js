import {
  PROPERTY_STATUS,
  PROPERTY_STATUS_LABELS,
} from "@/services/properties/properties-service";
import { colors } from "@/theme";

const STATUS_COLORS = Object.freeze({
  [PROPERTY_STATUS.ACTIVE]: Object.freeze({
    background: colors.status.successBackground,
    color: colors.status.successText,
  }),
  [PROPERTY_STATUS.IMPLEMENTATION]: Object.freeze({
    background: colors.status.warningBackground,
    color: colors.status.warningText,
  }),
  [PROPERTY_STATUS.INACTIVE]: Object.freeze({
    background: colors.status.neutralBackground,
    color: colors.status.neutralText,
  }),
});

const TYPE_LABELS = Object.freeze({
  headquarters: "Sede administrativa",
  hotel: "Hotel",
});

export function getPropertyStatusPresentation(status) {
  const safeStatus = PROPERTY_STATUS_LABELS[status]
    ? status
    : PROPERTY_STATUS.INACTIVE;

  return {
    label: PROPERTY_STATUS_LABELS[safeStatus],
    ...STATUS_COLORS[safeStatus],
  };
}

export function getPropertyTypeLabel(type) {
  return TYPE_LABELS[type] ?? "Tipo n\u00e3o informado";
}
