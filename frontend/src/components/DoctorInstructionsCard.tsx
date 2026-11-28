'use client';

import React, { useEffect, useState } from 'react';
import { Stethoscope, Volume2 } from 'lucide-react';
import type { ApiDoctorInstruction } from '../lib/api';
import { formatStamp } from '../lib/consent';

interface DoctorInstructionsCardProps {
  instructions: ApiDoctorInstruction[];
  loadAudio: (instructionId: string) => Promise<{ url: string; type: string }>;
}

function PatientVoicePlayer({
  instructionId,
  durationSec,
  loadAudio,
}: {
  instructionId: string;
  durationSec: number | null;
  loadAudio: (id: string) => Promise<{ url: string; type: string }>;
}) {
  const [src, setSrc] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (src) URL.revokeObjectURL(src);
    };
  }, [src]);

  const listen = async () => {
    if (src || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await loadAudio(instructionId);
      setSrc(res.url);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load voice note.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-3">
      {src ? (
        <audio controls src={src} className="h-10 w-full" preload="auto" />
      ) : (
        <button
          type="button"
          onClick={listen}
          disabled={loading}
          className="inline-flex min-h-[40px] items-center gap-2 rounded-[3px] border border-rule-warm bg-paper px-3.5 text-[0.875rem] font-medium text-verdigris-deep transition hover:border-verdigris disabled:opacity-60"
        >
          <Volume2 className="h-4 w-4" aria-hidden="true" />
          {loading ? 'Opening voice note…' : `Listen to voice note${durationSec ? ` (${durationSec}s)` : ''}`}
        </button>
      )}
      {error && (
        <p role="alert" className="mk-caption mt-1 text-vermilion">
          {error}
        </p>
      )}
    </div>
  );
}

/** Displays doctor review notes and playable voice instructions on the patient dashboard. */
export function DoctorInstructionsCard({ instructions, loadAudio }: DoctorInstructionsCardProps) {
  return (
    <section aria-labelledby="patient-doctor-instructions" className="border-t border-ink pt-5">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="flex items-center gap-2">
          <Stethoscope className="h-4 w-4 text-verdigris-deep" aria-hidden="true" />
          <h2 id="patient-doctor-instructions" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
            Doctor review &amp; instructions
          </h2>
        </div>
        <span className="mk-caption mk-num text-muted">
          {instructions.length} {instructions.length === 1 ? 'note' : 'notes'}
        </span>
      </div>

      {instructions.length === 0 ? (
        <p className="mt-3 text-[0.9375rem] leading-relaxed text-ink-950/75">
          When a doctor reviews your shared reports and sends written notes or a voice message, it appears here.
        </p>
      ) : (
        <ul className="mt-4 space-y-3">
          {instructions.map((inst) => (
            <li key={inst.id} className="rounded-[3px] border border-rule-warm bg-surface p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="text-[0.875rem] font-medium text-verdigris-deep">
                  {inst.doctor_name ?? 'Consulting doctor'}
                </span>
                <span className="mk-caption mk-num font-code text-muted">
                  {formatStamp(new Date(inst.created_at))}
                </span>
              </div>
              {inst.message && (
                <p className="mt-2 whitespace-pre-line text-[0.9375rem] leading-relaxed text-ink">
                  {inst.message}
                </p>
              )}
              {inst.has_audio && (
                <PatientVoicePlayer
                  instructionId={inst.id}
                  durationSec={inst.audio_duration_sec}
                  loadAudio={loadAudio}
                />
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
