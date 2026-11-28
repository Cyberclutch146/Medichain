'use client';

import React, { useState } from 'react';
import { GitCompareArrows, Info } from 'lucide-react';
import type { ApiCompare } from '../lib/api';

export interface CompareCandidate {
  id: string;
  title: string;
  displayDate: string;
}

interface ReportCompareCardProps {
  reports: CompareCandidate[];
  onCompare: (aId: string, bId: string) => Promise<ApiCompare>;
}

const TEST_LABELS: Record<string, string> = {
  hba1c: 'HbA1c',
  glucose_fasting: 'Fasting glucose',
  glucose_pp: 'Post-meal glucose',
  creatinine: 'Serum creatinine',
  egfr: 'eGFR',
  bun: 'Blood urea nitrogen',
  uric_acid: 'Uric acid',
  cholesterol_total: 'Total cholesterol',
  triglycerides: 'Triglycerides',
  hdl: 'HDL cholesterol',
  ldl: 'LDL cholesterol',
  hemoglobin: 'Hemoglobin',
  wbc: 'WBC count',
  platelets: 'Platelet count',
  alt: 'ALT (SGPT)',
  ast: 'AST (SGOT)',
  bilirubin_total: 'Total bilirubin',
  tsh: 'TSH',
  ft4: 'Free T4',
  urine_acr: 'Urine ACR',
};

const labelOf = (code: string) => TEST_LABELS[code] ?? code.replace(/_/g, ' ');

/**
 * Side-by-side comparison of two confirmed reports (`GET /analytics/compare`), highlighting
 * same-lab comparability and shared/non-overlapping tests.
 */
export function ReportCompareCard({ reports, onCompare }: ReportCompareCardProps) {
  const [aId, setAId] = useState(reports[1]?.id ?? reports[0]?.id ?? '');
  const [bId, setBId] = useState(reports[0]?.id ?? '');
  const [result, setResult] = useState<ApiCompare | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (reports.length < 2) return null;

  const runCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!aId || !bId || aId === bId) {
      setError('Choose two different confirmed reports to compare.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setResult(await onCompare(aId, bId));
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : 'Could not compare reports.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      aria-labelledby="compare-title"
      className="mt-10 rounded-[3px] border border-rule-warm bg-white p-6"
    >
      <div className="flex items-center gap-2">
        <GitCompareArrows className="h-4 w-4 text-verdigris-deep" aria-hidden="true" />
        <h2 id="compare-title" className="mk-display text-[1.375rem] font-[400] leading-tight text-ink">
          Compare two reports
        </h2>
      </div>
      <p className="mk-caption mt-1 text-muted">
        See how confirmed test values changed side by side.
      </p>

      <form onSubmit={runCompare} className="mt-4 grid gap-3 sm:grid-cols-3 sm:items-end">
        <div>
          <label htmlFor="compare-a" className="mk-caption block font-medium text-muted">
            Earlier report
          </label>
          <select
            id="compare-a"
            value={aId}
            onChange={(e) => setAId(e.target.value)}
            className="mt-1 min-h-[44px] w-full rounded-[3px] border border-rule-strong/50 bg-paper px-3 text-[0.875rem] text-ink focus:border-verdigris focus:outline-none"
          >
            {reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} ({r.displayDate})
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="compare-b" className="mk-caption block font-medium text-muted">
            Later report
          </label>
          <select
            id="compare-b"
            value={bId}
            onChange={(e) => setBId(e.target.value)}
            className="mt-1 min-h-[44px] w-full rounded-[3px] border border-rule-strong/50 bg-paper px-3 text-[0.875rem] text-ink focus:border-verdigris focus:outline-none"
          >
            {reports.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title} ({r.displayDate})
              </option>
            ))}
          </select>
        </div>

        <button type="submit" disabled={busy} className="mk-btn mk-btn--dark min-h-[44px]">
          {busy ? 'Comparing…' : 'Compare reports'}
        </button>
      </form>

      {error && (
        <p role="alert" className="mt-3 text-[0.875rem] text-vermilion">
          {error}
        </p>
      )}

      {result && (
        <div className="mt-5 space-y-4">
          <p className="mk-caption flex items-center gap-1.5 text-muted">
            <Info className="h-3.5 w-3.5" aria-hidden="true" />
            {result.same_lab === true
              ? 'Both reports are from the same lab.'
              : result.same_lab === false
                ? 'Reports are from different labs — check printed reference ranges.'
                : 'Lab identity not recorded for both reports.'}
          </p>

          {result.rows.length === 0 ? (
            <p className="text-[0.9375rem] text-muted">No shared confirmed tests between these two reports.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-[0.875rem]">
                <thead>
                  <tr className="border-b border-rule-warm text-muted">
                    <th className="py-2 pr-3 font-medium">Test</th>
                    <th className="py-2 pr-3 font-medium">Earlier</th>
                    <th className="py-2 pr-3 font-medium">Later</th>
                    <th className="py-2 font-medium">Change</th>
                  </tr>
                </thead>
                <tbody>
                  {result.rows.map((row) => (
                    <tr key={row.analyte_code} className="border-b border-rule-warm text-ink">
                      <td className="py-2.5 pr-3 font-medium">{labelOf(row.analyte_code)}</td>
                      <td className="mk-num py-2.5 pr-3">
                        {row.a_value} {row.unit}
                      </td>
                      <td className="mk-num py-2.5 pr-3">
                        {row.b_value} {row.unit}
                      </td>
                      <td className="mk-num py-2.5 font-medium text-verdigris-deep">
                        {row.delta > 0 ? `+${row.delta}` : row.delta === 0 ? 'Unchanged' : row.delta}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {(result.only_in_a.length > 0 || result.only_in_b.length > 0) && (
            <p className="mk-caption text-muted">
              {result.only_in_a.length > 0 && `Only in earlier: ${result.only_in_a.map(labelOf).join(', ')}. `}
              {result.only_in_b.length > 0 && `Only in later: ${result.only_in_b.map(labelOf).join(', ')}.`}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
