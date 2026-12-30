const { Modal } = require("react-native");

/**
 * As janelas (`Modal`) abertas. No iPhone, uma não abre enquanto outra está na tela ou fechando: o que aparece em
 * seguida precisa entrar na mesma janela (AJUSTE-040).
 */
function openWindows(renderer) {
  return renderer.root.findAllByType(Modal).filter(({ props }) => props.visible);
}

module.exports = { openWindows };
