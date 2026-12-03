/** Client-side CSV download for Inspect tables. Nothing is uploaded. */

export type CsvLang = 'en';

export function csvDelimiter(_lang: CsvLang): string {
  return ',';
}

export function csvCell(value: string, delimiter: string): string {
  const s = value ?? '';
  if (s.includes('"') || s.includes('\r') || s.includes('\n') || s.includes(delimiter)) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

export function buildCsv(headers: string[], rows: string[][], delimiter: string): string {
  const lines = [headers, ...rows].map((row) => row.map((cell) => csvCell(cell, delimiter)).join(delimiter));
  return `${lines.join('\r\n')}\r\n`;
}

export function csvFilename(parts: string[], suffix: string): string {
  const stem = parts
    .map((part) => part.trim())
    .filter((part) => part && part !== '—')
    .map((part) => part.replace(/[^\w.-]+/g, '-').replace(/^-+|-+$/g, ''))
    .filter(Boolean)
    .join('-');
  return `${stem || 'message'}-${suffix}.csv`;
}

function triggerDownload(filename: string, blob: Blob): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.rel = 'noopener';
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** UTF-8 BOM so Excel keeps accents in names and addresses. */
export function downloadCsv(filename: string, csvBody: string): void {
  triggerDownload(filename, new Blob([`\uFEFF${csvBody}`], { type: 'text/csv;charset=utf-8' }));
}

export function jsonFilename(parts: string[], suffix: string): string {
  return csvFilename(parts, suffix).replace(/\.csv$/i, '.json');
}

export function downloadJson(filename: string, value: unknown): void {
  const body = `${JSON.stringify(value, null, 2)}\n`;
  triggerDownload(filename, new Blob([body], { type: 'application/json;charset=utf-8' }));
}
