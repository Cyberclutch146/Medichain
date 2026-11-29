'use client';

import React, { useState } from 'react';
import { AlertTriangle, PhoneCall } from 'lucide-react';
import type { ApiAssistantAnswer } from '../lib/api';
import { Arrow } from './marketing/marks';

interface PatientAssistantCardProps {
  language?: 'en' | 'hi';
  onAsk: (question: string, lang?: 'en' | 'hi') => Promise<ApiAssistantAnswer>;
}

const SUGGESTIONS_EN = [
  'What is my latest HbA1c?',
  'What changed across my reports?',
  'How has my creatinine changed?',
];

const SUGGESTIONS_HI = [
  'मेरा नवीनतम HbA1c कितना है?',
  'मेरी रिपोर्ट में क्या बदलाव आया?',
  'मेरा क्रिएटिनिन कैसे बदला?',
];

/**
 * Deterministic patient assistant backed by POST /assistant/query (rules/cited values only).
 * Honest scope boundary first; red-flag urgency cards carry clear helpline numbers; zero sparkle glyphs.
 */
export function PatientAssistantCard({ language = 'en', onAsk }: PatientAssistantCardProps) {
  const [question, setQuestion] = useState('');
  const [result, setResult] = useState<ApiAssistantAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const suggestions = language === 'hi' ? SUGGESTIONS_HI : SUGGESTIONS_EN;

  const submitQuestion = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) {
      setError(language === 'hi' ? 'अपना सवाल लिखें।' : 'Enter a question about your reports.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const answer = await onAsk(trimmed, language);
      setResult(answer);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not answer right now.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby="assistant-title" className="border-t border-ink pt-5">
      <h2 id="assistant-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
        {language === 'hi' ? 'रिपोर्ट समझें' : 'Ask your record'}
      </h2>
      <p className="mk-caption mt-2 text-muted">
        {result?.scope_note ??
          (language === 'hi'
            ? 'मैं आपकी रिपोर्ट समझा सकता हूँ। मैं चिकित्सीय सलाह नहीं दे सकता।'
            : "I can explain your reports. I can't give medical advice.")}
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitQuestion(question);
        }}
        className="mt-4 space-y-2.5"
        noValidate
      >
        <label htmlFor="assistant-question-input" className="sr-only">
          {language === 'hi' ? 'अपनी रिपोर्ट के बारे में पूछें' : 'Ask a question about your confirmed lab reports'}
        </label>
        <div className="flex gap-2">
          <input
            id="assistant-question-input"
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={language === 'hi' ? 'रिपोर्ट के बारे में पूछें' : 'Ask about your reports'}
            className="min-h-[44px] min-w-0 flex-1 rounded-[3px] border border-rule-strong/50 bg-surface px-3.5 text-[0.9375rem] text-ink placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
          />
          <button type="submit" disabled={busy} aria-busy={busy} className="mk-btn mk-btn--ghost-light min-h-[44px] shrink-0">
            {language === 'hi' ? 'पूछें' : 'Ask'}
            <Arrow size={16} />
          </button>
        </div>
      </form>

      {busy && (
        <p role="status" className="mk-caption mt-3 text-muted">
          {language === 'hi' ? 'आपकी रिपोर्ट देख रहे हैं…' : 'Looking through your reports…'}
        </p>
      )}

      {!result && !busy && (
        <ul className="mt-3" aria-label={language === 'hi' ? 'उदाहरण सवाल' : 'Example questions'}>
          {suggestions.map((q) => (
            <li key={q}>
              <button
                type="button"
                onClick={() => {
                  setQuestion(q);
                  submitQuestion(q);
                }}
                className="mk-link min-h-[44px] text-left text-[0.9375rem] font-normal text-ink-950/85"
              >
                {q}
              </button>
            </li>
          ))}
        </ul>
      )}

      {error && (
        <p role="alert" className="mt-3 text-[0.875rem] text-vermilion">
          {error}
        </p>
      )}

      {result?.urgency && (
        <div role="alert" className="mt-4 rounded-[3px] border border-vermilion/40 bg-vermilion/10 p-3.5 text-ink">
          <div className="flex items-start gap-2.5">
            <PhoneCall className="mt-0.5 h-4 w-4 shrink-0 text-vermilion" aria-hidden="true" />
            <div>
              <p className="text-[0.9375rem] font-medium text-ink">{result.urgency.text}</p>
              <p className="mk-caption mk-num mt-1 font-code text-vermilion">
                Helpline: {result.urgency.numbers.join(' · ')}
              </p>
            </div>
          </div>
        </div>
      )}

      {result?.refusal && (
        <div className="mt-4 rounded-[3px] border border-rule-warm bg-surface p-3.5">
          <div className="flex items-start gap-2">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-muted" aria-hidden="true" />
            <p className="text-[0.9375rem] text-ink">{result.refusal.text}</p>
          </div>
          {result.follow_ups.length > 0 && (
            <ul className="mt-1.5 pl-6">
              {result.follow_ups.map((f) => (
                <li key={f}>
                  <button
                    type="button"
                    onClick={() => {
                      setQuestion(f);
                      submitQuestion(f);
                    }}
                    className="mk-link min-h-[44px] text-left text-[0.9375rem] font-normal text-ink-950/85"
                  >
                    {f}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {result && result.answer.length > 0 && (
        <ul className="mt-4 space-y-2 rounded-[3px] border border-rule-warm bg-surface p-4">
          {result.answer.map((s, idx) => (
            <li key={idx} className="text-[0.9375rem] leading-relaxed text-ink">
              <p className="whitespace-pre-line">{s.text}</p>
              {s.cites.length > 0 && (
                <p className="mk-caption mt-0.5 text-verdigris-deep">
                  Based on {s.cites.length} confirmed {s.cites.length === 1 ? 'result' : 'results'} in your reports
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
