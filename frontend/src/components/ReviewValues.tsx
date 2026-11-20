'use client';

import React, { useId, useState } from 'react';
import { AlertTriangle, Check } from 'lucide-react';
import type { ReviewItem } from '../types';

interface ReviewValuesProps {
  items: ReviewItem[];
  /** Saves a corrected value in the test's expected unit; a rejection's message is shown on the row. */
  onCorrect: (item: ReviewItem, value: number) => Promise<void>;
}

/**
 * The values read from an unsealed report, to check against the original before confirming
 * (AI rule R3). Marked values open with a correction field; any other can be fixed too, since a
 * misread can still look plausible.
 */
export function ReviewValues({ items, onCorrect }: ReviewValuesProps) {
  return (
    <div className="mt-8">
      <h3 className="mk-caption font-medium text-muted">Check each value against the original</h3>
      {items.length === 0 ? (
        <p className="mt-2 text-[0.9375rem] text-ink-950/80">No values could be read from this file. You can still seal it as it is.</p>
      ) : (
        <ul className="mt-2 border-t border-rule-warm">
          {items.map((item) => (
            <ReviewRow key={item.id} item={item} onCorrect={onCorrect} />
          ))}
        </ul>
      )}
    </div>
  );
}

function ReviewRow({ item, onCorrect }: { item: ReviewItem; onCorrect: ReviewValuesProps['onCorrect'] }) {
  const [editing, setEditing] = useState(item.needsReview);
  const [draft, setDraft] = useState(item.value);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const fieldId = useId();
  const errorId = useId();

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const value = Number(draft.trim());
    if (!draft.trim() || Number.isNaN(value)) {
      setError('Enter the value as a number, like 7.1.');
      return;
    }
    setSaving(true);
    try {
      await onCorrect(item, value);
      setError(null);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The value could not be saved.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <li className="border-b border-rule-warm py-4">
      <div className="flex items-baseline justify-between gap-4">
        <div>
          <p className="text-[0.9375rem] text-ink">{item.name}</p>
          <p className="mk-caption mk-num text-muted">{item.referenceRange ? `Lab range ${item.referenceRange} ${item.expectedUnit}` : 'No range printed'}</p>
        </div>
        <p className="mk-display mk-num whitespace-nowrap text-[1.375rem] leading-none">
          {item.value} <span className="text-[0.875rem] text-muted">{item.unit}</span>
        </p>
      </div>

      {item.needsReview && item.reason && (
        <p className="mt-2 flex items-start gap-2 text-[0.875rem] font-medium text-amber-deep">
          <AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          {item.reason}
        </p>
      )}
      {item.corrected && !item.needsReview && (
        <p className="mk-caption mt-1 flex items-center gap-1 text-verdigris-deep">
          <Check className="h-3.5 w-3.5" aria-hidden="true" />
          Corrected by you
        </p>
      )}

      {editing ? (
        <form onSubmit={save} className="mc-swap mt-3 flex flex-wrap items-end gap-3">
          <div className="flex flex-col gap-1">
            <label htmlFor={fieldId} className="mk-caption text-muted">
              Correct {item.name}, in {item.expectedUnit}
            </label>
            <input
              id={fieldId}
              inputMode="decimal"
              autoComplete="off"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? errorId : undefined}
              className="mk-num min-h-[44px] w-32 rounded-[3px] border border-rule-strong/50 bg-surface px-3 text-[0.9375rem] text-ink focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
          </div>
          <button type="submit" disabled={saving} aria-label={`Save ${item.name}`} className="mk-btn mk-btn--ghost-light disabled:opacity-60">
            {saving ? 'Saving…' : 'Save'}
          </button>
          {!item.needsReview && (
            <button type="button" onClick={() => setEditing(false)} className="mk-link min-h-[44px] text-[0.9375rem] text-ink">
              Cancel
            </button>
          )}
        </form>
      ) : (
        <button type="button" onClick={() => setEditing(true)} className="mk-link mt-1 min-h-[44px] text-[0.9375rem] text-ink">
          Fix this value <span className="sr-only">for {item.name}</span>
        </button>
      )}
      {error && (
        <p id={errorId} role="alert" className="mt-2 text-[0.875rem] text-vermilion">
          {error}
        </p>
      )}
    </li>
  );
}
