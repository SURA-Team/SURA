// O Metro precisa enxergar cada `require` estaticamente para incluir os assets
// no bundle. O servico guarda apenas a chave, mantendo o modelo serializavel.
const PROPERTY_IMAGES = Object.freeze({
  "headquarters-1": require("../../../assets/images/properties/sede-1.png"),
  "headquarters-2": require("../../../assets/images/properties/sede-2.png"),
  "headquarters-3": require("../../../assets/images/properties/sede-3.png"),
  "headquarters-4": require("../../../assets/images/properties/sede-4.png"),
  "hotel-1": require("../../../assets/images/properties/hotel-1.png"),
  "hotel-2": require("../../../assets/images/properties/hotel-2.png"),
  "hotel-3": require("../../../assets/images/properties/hotel-3.png"),
  "hotel-4": require("../../../assets/images/properties/hotel-4.png"),
  "hotel-5": require("../../../assets/images/properties/hotel-5.png"),
  "hotel-6": require("../../../assets/images/properties/hotel-6.png"),
});

export function getPropertyImageSource(property) {
  if (property?.photoUri) return { uri: property.photoUri };

  return PROPERTY_IMAGES[property?.photoKey] ?? null;
}
