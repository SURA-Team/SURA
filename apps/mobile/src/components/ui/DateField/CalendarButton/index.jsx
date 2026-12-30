import { useState } from "react";
import { Keyboard, Platform, Pressable, StyleSheet } from "react-native";
import DateTimePicker, { DateTimePickerAndroid } from "@react-native-community/datetimepicker";
import BottomSheet from "@/components/ui/BottomSheet";
import Button, { BUTTON_SIZES, BUTTON_STYLES } from "@/components/ui/Button";
import { colors } from "@/theme";
import { formatDateText, initialCalendarDate } from "../calendar-dates";

/**
 * Folha do iPhone, onde o calendário precisa de um lugar na tela. Fica separada para a
 * data nunca ser nula: o compilador do React lê `calendar.date` já ao montar o botão, e
 * com a folha fechada isso travava a tela.
 */
function CalendarSheet({ initialDate, limits, onClose, onConfirm }) {
  const [date, setDate] = useState(initialDate);

  return (
    <BottomSheet
      footer={
        <>
          <Button label="Escolher" onPress={() => onConfirm(date)} size={BUTTON_SIZES.LARGE} />
          <Button
            buttonStyle={BUTTON_STYLES.CLEAR}
            label="Cancelar"
            onPress={onClose}
            size={BUTTON_SIZES.LARGE}
          />
        </>
      }
      onClose={onClose}
      title="Escolher data"
      visible
    >
      <DateTimePicker
        {...limits}
        accentColor={colors.brand.primary}
        display="inline"
        locale="pt-BR"
        mode="date"
        onValueChange={(_event, picked) => setDate(picked)}
        style={styles.calendar}
        // A folha é sempre branca, mesmo com o celular no modo escuro.
        themeVariant="light"
        value={date}
      />
    </BottomSheet>
  );
}

/**
 * Botão do `DateField` que abre o calendário do celular. No Android, ele é uma
 * janela do sistema. No iPhone, o calendário precisa de um lugar na tela: abre
 * numa folha, e a data só vai para o campo em "Escolher". Fechar sem escolher
 * não chama `onPick`.
 *
 * Na web não há calendário: vale o `index.web.jsx`.
 *
 * @param {React.ReactNode} children ícone do botão.
 * @param {() => { minimumDate?: Date, maximumDate?: Date }} [getLimits] lido a
 *   cada abertura, para o limite "hoje" ser o do dia.
 * @param {(text: string) => void} onPick recebe a data como `dd/mm/aaaa`.
 */
export default function CalendarButton({
  accessibilityLabel,
  children,
  disabled,
  getLimits,
  onPick,
  style,
  value,
}) {
  // Só no iPhone: `{ date, limits }` enquanto a folha está aberta.
  const [calendar, setCalendar] = useState(null);

  function open() {
    Keyboard.dismiss();
    const limits = getLimits?.() ?? {};
    const date = initialCalendarDate(value, limits);

    if (Platform.OS === "android") {
      DateTimePickerAndroid.open({
        ...limits,
        mode: "date",
        onValueChange: (_event, picked) => onPick(formatDateText(picked)),
        value: date,
      });
      return;
    }
    setCalendar({ date, limits });
  }

  function close() {
    setCalendar(null);
  }

  function confirm(date) {
    close();
    onPick(formatDateText(date));
  }

  return (
    <>
      <Pressable
        accessibilityLabel={accessibilityLabel}
        accessibilityRole="button"
        disabled={disabled}
        onPress={open}
        style={({ pressed }) => [style, pressed && styles.pressed]}
      >
        {children}
      </Pressable>
      {calendar ? (
        <CalendarSheet
          initialDate={calendar.date}
          limits={calendar.limits}
          onClose={close}
          onConfirm={confirm}
        />
      ) : null}
    </>
  );
}

const styles = StyleSheet.create({
  calendar: { alignSelf: "center" },
  pressed: { opacity: 0.6 },
});
