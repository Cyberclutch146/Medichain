/**
 * The synthetic specimen report used on the marketing page.
 *
 * `canonicalReport()` is the single source of the bytes that get fingerprinted. The server
 * hashes it with node:crypto to produce the "sealed" fingerprint; the browser hashes the
 * same text with Web Crypto when a visitor edits a value. Identical input → identical hash.
 */

export interface SpecimenValue {
  key: "hba1c" | "glucose" | "creatinine" | "egfr";
  label: string;
  value: string;
  unit: string;
  range: string;
}

export const SPECIMEN = {
  issuer: "City Diagnostics, New Delhi",
  issuerShort: "City Diagnostics",
  patient: "Asha Sharma (synthetic)",
  title: "Glycemic & renal panel",
  collected: "2026-09-04",
  collectedDisplay: "4 Sep 2026",
  sealedBlock: 14_892_104,
  sealedAt: "4 Sep 2026, 10:14 IST",
  values: [
    { key: "hba1c", label: "HbA1c", value: "7.4", unit: "%", range: "< 7.0" },
    { key: "glucose", label: "Fasting glucose", value: "138", unit: "mg/dL", range: "70–99" },
    { key: "creatinine", label: "Serum creatinine", value: "1.3", unit: "mg/dL", range: "0.6–1.1" },
    { key: "egfr", label: "eGFR", value: "78", unit: "mL/min", range: "> 60" },
  ] satisfies SpecimenValue[],
} as const;

export type SpecimenValues = Record<SpecimenValue["key"], string>;

export const ORIGINAL_VALUES: SpecimenValues = Object.fromEntries(
  SPECIMEN.values.map((v) => [v.key, v.value]),
) as SpecimenValues;

export function canonicalReport(values: SpecimenValues): string {
  return [
    "MediChain synthetic report v1",
    `Issuer: ${SPECIMEN.issuer}`,
    `Patient: ${SPECIMEN.patient}`,
    `Report: ${SPECIMEN.title}`,
    `Collected: ${SPECIMEN.collected}`,
    ...SPECIMEN.values.map((v) => `${v.label}: ${values[v.key].trim()} ${v.unit}`),
  ].join("\n");
}

/** Split a hex digest into groups for legible display, e.g. 8 groups of 8. */
export function groupHex(hex: string, size = 8): string[] {
  const groups: string[] = [];
  for (let i = 0; i < hex.length; i += size) groups.push(hex.slice(i, i + size));
  return groups;
}
