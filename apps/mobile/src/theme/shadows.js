// Sombras reutilizadas entre componentes (ex.: PropertyCard e
// FilterPanel compartilham exatamente esta configuração).
const shadows = {
  card: {
    shadowColor: "#17122E",
    shadowOffset: { width: 0, height: 3 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  // "Barra de ação fixa" dos frames: branca, colada embaixo, com a sombra para cima.
  actionBar: {
    shadowColor: "#121A26",
    shadowOffset: { width: 0, height: -2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
  },
};

export default shadows;
