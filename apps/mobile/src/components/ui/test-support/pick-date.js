// Escolhe uma data pelo ícone do `DateField` num teste de tela. Os testes rodam como
// iPhone: o calendário abre numa folha, e "Escolher" leva a data para o campo.
const { act } = require("react-test-renderer");
const DateTimePicker = require("@react-native-community/datetimepicker").default;

/**
 * @param {string} calendarLabel nome do botão do calendário para o leitor de tela.
 * @returns {Promise<object>} propriedades com que o calendário abriu, para conferir
 *   os limites.
 */
async function pickDate(root, calendarLabel, date) {
  const press = (matches) =>
    act(async () => {
      root
        .findAll((node) => typeof node.props.onPress === "function" && matches(node.props))[0]
        .props.onPress();
    });

  await press((props) => props.accessibilityLabel === calendarLabel);
  const calendar = root.findByType(DateTimePicker).props;
  await act(async () => calendar.onValueChange({}, date));
  await press((props) => props.label === "Escolher");

  return calendar;
}

module.exports = { pickDate };
