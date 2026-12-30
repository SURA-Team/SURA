// Datas do calendário do `DateField`, sempre no dia local do aparelho.

/** `dd/mm/aaaa` → `Date` no começo do dia, ou `null` se a data não existe. */
export function parseDateText(text) {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(text ?? "").trim());
  if (!match) return null;

  const [, day, month, year] = match.map(Number);
  const date = new Date(year, month - 1, day);
  const exists =
    date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day;

  return exists ? date : null;
}

/** `Date` → `dd/mm/aaaa`, o mesmo texto de quem digita. */
export function formatDateText(date) {
  const pad = (value, size) => String(value).padStart(size, "0");

  return [
    pad(date.getDate(), 2),
    pad(date.getMonth() + 1, 2),
    pad(date.getFullYear(), 4),
  ].join("/");
}

/**
 * Dia em que o calendário abre: o do campo ou, sem uma data completa, hoje. Fora
 * dos limites, o limite mais perto.
 */
export function initialCalendarDate(text, { minimumDate, maximumDate } = {}, today = new Date()) {
  const date = parseDateText(text) ?? today;
  if (minimumDate && date < minimumDate) return minimumDate;
  if (maximumDate && date > maximumDate) return maximumDate;

  return date;
}
