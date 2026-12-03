export type SearchValidation = { valid: true; symbol: string } | { valid: false; message: string };

export function normalizeSearchSymbol(input: string): SearchValidation {
  const symbol = input.trim().toUpperCase();
  if (!symbol) return { valid: false, message: 'Enter a company symbol.' };
  if (/\s/.test(symbol)) {
    return { valid: false, message: 'Symbols cannot contain spaces.' };
  }
  return { valid: true, symbol };
}
