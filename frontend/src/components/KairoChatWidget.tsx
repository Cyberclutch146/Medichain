'use client';

import React, { useEffect, useRef, useState } from 'react';
import { PhoneCall, RotateCcw, Send, ShieldCheck, X } from 'lucide-react';
import * as api from '../lib/api';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  text: string;
  inScope?: boolean;
  urgencyNumbers?: string[];
  followUps?: string[];
  sources?: string[];
}

const STARTERS = [
  'Give me an overview of my report',
  'How does MediChain verify records?',
  'What does HbA1c measure?',
];

const WELCOME: ChatMessage = {
  id: 'kairo-welcome',
  role: 'assistant',
  text: "Hi, I'm KAIRO. I can explain your uploaded lab reports, prescriptions, medicine receipts, and how MediChain works. Off-topic questions outside MediChain and health records are blocked.",
  inScope: true,
  followUps: STARTERS,
};

interface KairoChatWidgetProps {
  onAsk?: (message: string, history: api.KairoTurn[]) => Promise<api.ApiKairoReply>;
}

/** Floating system-wide KAIRO assistant widget with topic firewall. */
export function KairoChatWidget({ onAsk = api.askKairo }: KairoChatWidgetProps) {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([WELCOME]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
  }, [open]);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages, busy, open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  const sendMessage = async (raw: string) => {
    const text = raw.trim();
    if (!text || busy) return;
    const userMsg: ChatMessage = { id: `u-${Date.now()}`, role: 'user', text };
    const history: api.KairoTurn[] = messages
      .filter((m) => m.id !== 'kairo-welcome')
      .map((m) => ({ role: m.role, content: m.text }));

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setError(null);
    setBusy(true);
    try {
      const res = await onAsk(text, history);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          text: res.reply,
          inScope: res.in_scope,
          urgencyNumbers: res.urgency?.numbers,
          followUps: res.follow_ups,
          sources: res.sources,
        },
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'KAIRO could not respond right now.');
    } finally {
      setBusy(false);
    }
  };

  const resetChat = () => {
    setMessages([WELCOME]);
    setError(null);
    setInput('');
  };

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-3">
      {open && (
        <section
          role="dialog"
          aria-label="KAIRO assistant"
          className="flex max-h-[min(78vh,600px)] w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-[6px] border border-ink-950/20 bg-paper text-ink shadow-[0_32px_70px_-20px_rgb(11_20_22/0.45)] sm:w-[400px]"
        >
          <header className="flex items-center justify-between gap-3 bg-ink-950 px-4 py-3 text-paper">
            <div className="flex min-w-0 items-center gap-2.5">
              <img
                src="/kairo-logo.jpg"
                alt=""
                aria-hidden="true"
                className="h-8 w-8 shrink-0 rounded-full object-cover ring-1 ring-verdigris-bright/40"
              />
              <div className="min-w-0">
                <h2 className="mk-display text-[1.125rem] leading-none tracking-[-0.01em] text-paper">KAIRO</h2>
                <p className="mk-caption mt-0.5 truncate text-mist">Topic-locked medical &amp; MediChain AI</p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={resetChat}
                aria-label="Reset KAIRO conversation"
                title="New conversation"
                className="flex h-9 w-9 items-center justify-center rounded-[3px] text-mist transition hover:bg-paper/10 hover:text-paper"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                aria-label="Close KAIRO"
                className="flex h-9 w-9 items-center justify-center rounded-[3px] text-mist transition hover:bg-paper/10 hover:text-paper"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </header>

          <div className="flex items-center gap-2 border-b border-rule-warm bg-paper-2 px-4 py-2">
            <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-verdigris-deep" aria-hidden="true" />
            <p className="mk-caption text-muted">
              Firewall active: answers only MediChain, lab reports, prescriptions, receipts &amp; health topics.
            </p>
          </div>

          <div ref={listRef} className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
            {messages.map((m) => (
              <div key={m.id} className={m.role === 'user' ? 'flex justify-end' : 'flex justify-start'}>
                <div
                  className={
                    m.role === 'user'
                      ? 'max-w-[85%] rounded-[4px] bg-ink-950 px-3.5 py-2.5 text-[0.9375rem] leading-relaxed text-paper'
                      : `max-w-[92%] rounded-[4px] border px-3.5 py-2.5 text-[0.9375rem] leading-relaxed ${
                          m.urgencyNumbers?.length
                            ? 'border-vermilion/40 bg-vermilion/10 text-ink'
                            : m.inScope === false
                              ? 'border-amber/40 bg-surface text-ink'
                              : 'border-rule-warm bg-surface text-ink'
                        }`
                  }
                >
                  {m.urgencyNumbers && m.urgencyNumbers.length > 0 && (
                    <p className="mk-caption mb-1 flex items-center gap-1 font-medium text-vermilion">
                      <PhoneCall className="h-3.5 w-3.5" aria-hidden="true" />
                      Emergency helpline: {m.urgencyNumbers.join(' · ')}
                    </p>
                  )}
                  {m.inScope === false && (
                    <p className="mk-caption mb-1 font-medium text-amber-deep">Topic firewall</p>
                  )}
                  <p className="whitespace-pre-line">{m.text}</p>
                  {m.sources && m.sources.length > 0 && (
                    <p className="mk-caption mt-1.5 text-muted">Sources: {m.sources.join(' · ')}</p>
                  )}
                  {m.followUps && m.followUps.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {m.followUps.map((f) => (
                        <button
                          key={f}
                          type="button"
                          disabled={busy}
                          onClick={() => sendMessage(f)}
                          className="min-h-[32px] rounded-[3px] border border-rule-warm bg-paper px-2.5 py-1 text-left text-[0.8125rem] text-verdigris-deep transition hover:border-verdigris disabled:opacity-60"
                        >
                          {f}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start">
                <p className="mk-caption rounded-[4px] border border-rule-warm bg-surface px-3.5 py-2 text-muted">
                  KAIRO is thinking…
                </p>
              </div>
            )}
            {error && (
              <p role="alert" className="text-[0.875rem] text-vermilion">
                {error}
              </p>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input);
            }}
            className="flex items-center gap-2 border-t border-rule-warm bg-surface px-3 py-2.5"
          >
            <label htmlFor="kairo-chat-input" className="sr-only">
              Ask KAIRO
            </label>
            <input
              ref={inputRef}
              id="kairo-chat-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask KAIRO about MediChain or your records…"
              className="min-h-[42px] min-w-0 flex-1 rounded-[3px] border border-rule-strong/50 bg-paper px-3 text-[0.9375rem] text-ink placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              aria-label="Send message to KAIRO"
              className="flex h-[42px] w-[42px] shrink-0 items-center justify-center rounded-[3px] bg-ink-950 text-paper transition hover:bg-verdigris-deep disabled:opacity-50"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
            </button>
          </form>
        </section>
      )}

      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label={open ? 'Hide KAIRO assistant' : 'Open KAIRO assistant'}
        className="group flex items-center gap-3.5 text-left focus-visible:outline-none"
      >
        {!open && (
          <span className="relative hidden rounded-2xl border border-paper/20 bg-ink-950/90 px-4 py-2.5 shadow-[0_18px_42px_-12px_rgb(11_20_22/0.6)] backdrop-blur-md transition duration-quick group-hover:border-verdigris-bright/50 sm:block">
            <span className="block text-[0.875rem] font-semibold leading-snug text-paper">
              Hi! I&apos;m KAIRO 👋
            </span>
            <span className="block text-[0.8125rem] leading-snug text-mist">
              How can I help you today?
            </span>
            <span
              aria-hidden="true"
              className="absolute -right-[7px] top-1/2 h-3 w-3 -translate-y-1/2 rotate-45 border-r border-t border-paper/20 bg-ink-950/90"
            />
          </span>
        )}
        <span className="relative flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-ink-950 shadow-[0_0_26px_rgba(124,196,179,0.45),0_14px_30px_-8px_rgb(11_20_22/0.65)] ring-1 ring-verdigris-bright/75 transition duration-quick group-hover:scale-[1.04] group-active:scale-[0.97]">
          <img
            src="/kairo-logo.jpg"
            alt=""
            aria-hidden="true"
            className="h-full w-full rounded-full object-cover"
          />
          <span
            aria-hidden="true"
            className="absolute bottom-0 right-0 h-3.5 w-3.5 rounded-full bg-[#22c55e] shadow-[0_0_8px_rgba(34,197,94,0.85)] ring-2 ring-ink-950"
          />
        </span>
      </button>
    </div>
  );
}
