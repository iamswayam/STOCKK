const integerFormatter = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const volumeFormatter = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const timeFormatter = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Kolkata",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hourCycle: "h23",
});
const dateTimeFormatter = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});

export function formatRupees(value: string | null | undefined): string {
  if (value == null || value === "") return "—";
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value);
  if (!match) return "—";
  const sign = match[1] === "-" ? "-" : "";
  const whole = BigInt(match[2]);
  const fraction = (match[3] ?? "").padEnd(3, "0");
  let minor = BigInt(fraction.slice(0, 2));
  if (fraction[2] >= "5") minor += 1n;
  const roundedWhole = whole + (minor >= 100n ? 1n : 0n);
  if (minor >= 100n) minor -= 100n;
  const grouped = integerFormatter.format(roundedWhole);
  return `${sign}₹${grouped}.${minor.toString().padStart(2, "0")}`;
}

export function formatVolume(value: number | null | undefined): string {
  return value == null || !Number.isFinite(value) ? "—" : volumeFormatter.format(value);
}

export function formatSignedChange(value: string | null | undefined): string {
  if (value == null) return "—";
  const negative = value.startsWith("-");
  const absolute = negative ? value.slice(1) : value;
  const formatted = formatRupees(absolute);
  if (formatted === "—") return formatted;
  return `${negative ? "▼ -" : "▲ +"}${formatted}`;
}

export function formatPercent(value: string | null | undefined): string {
  if (value == null) return "—";
  const negative = value.startsWith("-");
  const amount = formatTwoDecimals(negative ? value.slice(1) : value);
  if (amount === null) return "—";
  return `${negative ? "▼ -" : "▲ +"}${amount}%`;
}

export function formatISTTime(value: string | null | undefined): string {
  if (value == null) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : timeFormatter.format(date);
}

export function formatISTDateTime(value: string | null | undefined): string {
  if (value == null) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : dateTimeFormatter.format(date);
}

export function formatMetricValue(value: string | null | undefined): string {
  if (value == null || value === "") return "—";
  const negative = value.startsWith("-");
  const amount = formatTwoDecimals(negative ? value.slice(1) : value);
  if (amount === null) return "—";
  return `${negative ? "-" : ""}${amount}`;
}

export function formatFractionPercent(value: string | null | undefined): string {
  if (value == null || value === "") return "—";
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value);
  if (!match) return "—";
  const whole = match[2];
  const fraction = match[3] ?? "";
  const digits = `${whole}${fraction}`.padEnd(whole.length + 5, "0");
  const decimalPosition = whole.length + 2;
  const shifted = `${digits.slice(0, decimalPosition)}.${digits.slice(decimalPosition)}`;
  const amount = formatTwoDecimals(shifted);
  if (amount === null) return "—";
  return `${match[1] === "-" ? "-" : ""}${amount}%`;
}

export function formatCrores(value: string | null | undefined): string {
  if (value == null || value === "") return "—";
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(value);
  if (!match) return "—";
  const fraction = match[3] ?? "";
  const numerator = BigInt(`${match[2]}${fraction}`);
  const denominator = 10n ** BigInt(fraction.length) * 100_000n;
  let units = numerator / denominator;
  const remainder = numerator % denominator;
  if (remainder * 2n > denominator || (remainder * 2n === denominator && units % 2n === 1n)) {
    units += 1n;
  }
  const whole = units / 100n;
  const decimals = (units % 100n).toString().padStart(2, "0");
  const sign = match[1] === "-" && units !== 0n ? "-" : "";
  return `${sign}${integerFormatter.format(whole)}.${decimals}`;
}

export function formatMultiple(value: string | null | undefined): string {
  const amount = formatMetricValue(value);
  return amount === "—" ? amount : `${amount}×`;
}

function formatTwoDecimals(value: string): string | null {
  const match = /^(\d+)(?:\.(\d+))?$/.exec(value);
  if (!match) return null;
  const whole = BigInt(match[1]);
  const fraction = (match[2] ?? "").padEnd(3, "0");
  let minor = BigInt(fraction.slice(0, 2));
  if (fraction[2] >= "5") minor += 1n;
  const roundedWhole = whole + (minor >= 100n ? 1n : 0n);
  if (minor >= 100n) minor -= 100n;
  return `${roundedWhole}.${minor.toString().padStart(2, "0")}`;
}
