'use client';

import React, { useEffect, useId, useMemo, useRef, useState } from 'react';
import { AlertCircle, AlertTriangle } from 'lucide-react';
import type { AssistantAnswer, LabReport } from '../types';
import { ASSISTANT_EXAMPLES, assistantSources } from '../lib/assistant';
import { Arrow } from './marketing/marks';

interface AskAboutResultsProps {
  reports: LabReport[];
  /** The live API in connected mode; the local rules function in mock mode. */
  ask: (question: string) => Promise<AssistantAnswer>;
  /** Opens the cited report, so a source chip is a real, keyboard-operable link to evidence. */
  onOpenSource: (reportId: string) => void;
}

/** Overview's quiet question panel: one prompt, cited sentences, honest refusals and no AI theatre. */
export function AskAboutResults({ reports, ask, onOpenSource }: AskAboutResultsProps) {
  const [question, setQuestion] = useState('');
  const [asked, setAsked] = useState<string | null>(null);
  const [result, setResult] = useState<AssistantAnswer | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [about, setAbout] = useState(false);
  const titleId = useId();
  const inputId = useId();
  const errorId = useId();
  const aboutId = useId();
  const alertRef = useRef<HTMLDivElement>(null);
  const sources = useMemo(() => assistantSources(reports), [reports]);

  useEffect(() => {
    if (result?.urgency) alertRef.current?.focus();
  }, [result]);

  const submit = async (text: string) => {
    const q = text.trim();
    if (!q || busy) return;
    setAsked(q);
    setQuestion('');
    setResult(null);
    setError(null);
    setBusy(true);
    try {
      setResult(await ask(q));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'The answer could not be checked.');
    } finally {
      setBusy(false);
    }
  };

  const suggestions = (result?.follow_ups?.length ? result.follow_ups : ASSISTANT_EXAMPLES).slice(0, 3);

  return (
    <section aria-labelledby={titleId} className="border-t border-ink pt-8">
      <div className="grid grid-cols-12 gap-x-6 gap-y-8">
        <div className="col-span-12 lg:col-span-4">
          <h2 id={titleId} className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
            Ask about your results
          </h2>
          <p className="mt-2 max-w-[24rem] text-[0.9375rem] leading-relaxed text-ink-950/80">
            I can explain values from your reports. I can’t give medical advice.
          </p>
          <ul className="mt-5 flex flex-wrap gap-x-5 gap-y-1">
            {suggestions.map((s) => (
              <li key={s}>
                <button type="button" onClick={() => submit(s)} className="mk-link min-h-[44px] text-[0.9375rem] text-ink">
                  {s}
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="col-span-12 lg:col-span-7 lg:col-start-6">
          <form
            onSubmit={(e: React.FormEvent) => {
              e.preventDefault();
              submit(question);
            }}
            className="flex flex-col gap-3 sm:flex-row sm:items-end"
          >
            <div className="min-w-0 flex-1">
              <label htmlFor={inputId} className="sr-only">
                Ask about your results
              </label>
              <input
                id={inputId}
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                aria-busy={busy}
                aria-describedby={error ? errorId : undefined}
                disabled={busy}
                placeholder="For example, what changed since January?"
                className="min-h-[52px] w-full rounded-[3px] border border-rule-strong/50 bg-surface px-4 text-[0.9375rem] text-ink transition-colors placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris disabled:opacity-60"
              />
            </div>
            <button type="submit" disabled={busy || !question.trim()} aria-busy={busy} className="mk-btn mk-btn--ghost-light disabled:opacity-60">
              {busy ? 'Checking…' : 'Ask'}
              <Arrow size={16} aria-hidden="true" />
            </button>
          </form>

          {busy && <p className="mk-caption mt-3 text-muted">Checking your reports…</p>}
          {error && (
            <p id={errorId} role="alert" className="mc-swap mt-4 flex items-start gap-2 text-[0.9375rem] text-vermilion">
              <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
              {error}
            </p>
          )}

          {asked && !busy && !error && result && (
            <div className="mc-swap mt-6 space-y-5" aria-live="polite" aria-atomic="false">
              <p className="mk-caption text-muted">
                You asked: <span className="text-ink">{asked}</span>
              </p>

              {result.urgency && (
                <div ref={alertRef} role="alert" tabIndex={-1} className="rounded-[3px] border border-vermilion/50 bg-surface">
                  <p className="mk-caption bg-vermilion px-5 py-2 font-semibold text-paper">Immediate action required</p>
                  <div className="p-5">
                    <p className="flex items-start gap-2.5 text-[0.9375rem] leading-relaxed text-ink">
                      <AlertTriangle className="mt-0.5 h-4 w-4 flex-shrink-0 text-vermilion" aria-hidden="true" />
                      {result.urgency.text}
                    </p>
                    <div className="mt-4 flex flex-wrap gap-3">
                      {result.urgency.numbers.map((n) => (
                        <a key={n} href={`tel:${n}`} aria-label={`Call ${n}`} className="mk-btn mk-btn--ghost-light">
                          Call {n}
                        </a>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {result.refusal && (
                <div className="border-l-[3px] border-amber bg-surface px-5 py-4">
                  <p className="flex items-start gap-2.5 text-[0.9375rem] leading-relaxed text-ink">
                    <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0 text-amber-deep" aria-hidden="true" />
                    {result.refusal.text}
                  </p>
                  <p className="mk-caption mt-2 text-muted">No answer was built from your reports.</p>
                </div>
              )}

              {!result.refusal && !result.urgency && result.answer.length === 0 && (
                <p className="text-[0.9375rem] text-ink">No answer was built from your reports.</p>
              )}

              {result.answer.map((sentence, i) => (
                <div key={`${i}-${sentence.text}`} className="border-b border-rule-warm pb-4 last:border-0">
                  <p className="text-[0.9375rem] leading-relaxed text-ink">{sentence.text}</p>
                  {sentence.cites.length > 0 && (
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <span className="mk-caption text-muted">Source</span>
                      {sentence.cites.map((id) => {
                        const source = sources.get(id);
                        if (!source) return null;
                        return (
                          <button
                            key={id}
                            type="button"
                            onClick={() => onOpenSource(source.reportId)}
                            aria-label={`Source: ${source.title}, page ${source.page}`}
                            className="mk-link min-h-[44px] text-[0.8125rem] text-verdigris-deep"
                          >
                            {source.title} · p<span className="mk-num">{source.page}</span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              ))}

              <div className="border-t border-rule-warm pt-4">
                <p className="text-[0.875rem] text-ink-950/80">{result.scope_note}</p>
                <button type="button" onClick={() => setAbout((v) => !v)} aria-expanded={about} aria-controls={aboutId} className="mk-link mt-1 min-h-[44px] text-[0.875rem] text-ink">
                  About this
                </button>
                <p id={aboutId} hidden={!about} className="mt-1 max-w-[36rem] text-[0.875rem] leading-relaxed text-muted">
                  Fixed rules built this answer from values you confirmed. No AI model wrote it. It can’t diagnose or advise on treatment.
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
