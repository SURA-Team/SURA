import { MOCK_PHOTO_URL_SCHEME } from "@/services/mocks/fixtures/properties-fixtures";

// O Metro precisa enxergar cada `require` estaticamente para incluir os assets
// no bundle. Só o modo mock usa estas imagens: ele devolve a `photoUrl` como
// `mock-asset://<chave>`.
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

/**
 * Fonte da imagem a partir de uma `photoUrl` (ou de uma URI local da
 * pré-visualização). A URL do Serviço de Arquivos é temporária (ADR-015): ela é
 * usada direto, sem ser guardada.
 */
export function getPhotoSource(url) {
  if (!url) return null;

  if (url.startsWith(MOCK_PHOTO_URL_SCHEME)) {
    return PROPERTY_IMAGES[url.slice(MOCK_PHOTO_URL_SCHEME.length)] ?? null;
  }

  return { uri: url };
}

export function getPropertyImageSource(property) {
  return getPhotoSource(property?.photoUrl);
}
