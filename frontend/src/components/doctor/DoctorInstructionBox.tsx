'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Mic, Send, Square, Trash2, Volume2 } from 'lucide-react';
import type { ApiDoctorInstruction } from '../../lib/api';
import { formatStamp } from '../../lib/consent';

interface DoctorInstructionBoxProps {
  patientName: string;
  instructions: ApiDoctorInstruction[];
  onSend: (payload: { message?: string; audio?: Blob; durationSec?: number }) => Promise<void>;
  loadAudio: (instructionId: string) => Promise<{ url: string; type: string }>;
}

function VoicePlayer({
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

  const load = async () => {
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
    <div className="mt-2">
      {src ? (
        <audio controls src={src} className="h-9 w-full max-w-xs" preload="auto" />
      ) : (
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="inline-flex min-h-[36px] items-center gap-2 rounded-[3px] border border-rule-warm bg-paper px-3 text-[0.8125rem] font-medium text-ink transition hover:border-verdigris disabled:opacity-60"
        >
          <Volume2 className="h-3.5 w-3.5 text-verdigris-deep" aria-hidden="true" />
          {loading ? 'Loading voice…' : `Play voice note${durationSec ? ` (${durationSec}s)` : ''}`}
        </button>
      )}
      {error && <p className="mk-caption mt-1 text-vermilion">{error}</p>}
    </div>
  );
}

/** Chat-style composer for doctors to send written instructions and voice notes to a patient. */
export function DoctorInstructionBox({ patientName, instructions, onSend, loadAudio }: DoctorInstructionBoxProps) {
  const [text, setText] = useState('');
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const timerRef = useRef<number | null>(null);
  const secondsRef = useRef(0);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [previewUrl]);

  const clearRecording = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setRecordedBlob(null);
    setSeconds(0);
    secondsRef.current = 0;
  };

  const startRecording = async () => {
    setError(null);
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      setError('Voice recording is not supported in this browser.');
      return;
    }
    try {
      clearRecording();
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        const mimeType = recorder.mimeType || 'audio/webm';
        const blob = new Blob(chunksRef.current, { type: mimeType });
        if (blob.size > 0) {
          setRecordedBlob(blob);
          setPreviewUrl(URL.createObjectURL(blob));
        }
        stream.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      };
      recorder.start();
      recorderRef.current = recorder;
      setRecording(true);
      secondsRef.current = 0;
      setSeconds(0);
      timerRef.current = window.setInterval(() => {
        secondsRef.current += 1;
        setSeconds(secondsRef.current);
      }, 1000);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Microphone permission denied.');
    }
  };

  const stopRecording = () => {
    if (timerRef.current) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop();
    }
    setRecording(false);
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || recording) return;
    if (!text.trim() && !recordedBlob) {
      setError('Write an instruction or record a voice note first.');
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSend({
        message: text.trim() || undefined,
        audio: recordedBlob ?? undefined,
        durationSec: recordedBlob ? secondsRef.current : undefined,
      });
      setText('');
      clearRecording();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send instruction.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby="doc-instructions-title" className="mt-10 rounded-[3px] border border-rule-warm bg-white p-6 print:hidden">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-rule-warm pb-4">
        <div>
          <h2 id="doc-instructions-title" className="mk-display text-[1.375rem] font-[400] leading-tight text-ink">
            Doctor review &amp; instructions
          </h2>
          <p className="mk-caption mt-1 text-muted">
            Send written notes or a voice note directly to {patientName}’s dashboard.
          </p>
        </div>
        <span className="mk-caption mk-num text-muted">{instructions.length} sent</span>
      </div>

      <div className="mt-4 max-h-72 space-y-3 overflow-y-auto pr-1">
        {instructions.length === 0 ? (
          <p className="rounded-[3px] border border-dashed border-rule-warm bg-paper/60 px-4 py-4 text-[0.875rem] text-muted">
            No instructions sent yet. Write a review note or record a voice message below.
          </p>
        ) : (
          instructions.map((inst) => (
            <div key={inst.id} className="rounded-[3px] border border-rule-warm bg-paper px-4 py-3">
              <div className="flex items-baseline justify-between gap-3">
                <span className="mk-caption font-medium text-verdigris-deep">{inst.doctor_name ?? 'You'}</span>
                <span className="mk-caption mk-num font-code text-muted">{formatStamp(new Date(inst.created_at))}</span>
              </div>
              {inst.message && (
                <p className="mt-1.5 whitespace-pre-line text-[0.9375rem] leading-relaxed text-ink">{inst.message}</p>
              )}
              {inst.has_audio && (
                <VoicePlayer instructionId={inst.id} durationSec={inst.audio_duration_sec} loadAudio={loadAudio} />
              )}
            </div>
          ))
        )}
      </div>

      <form onSubmit={submit} className="mt-4 space-y-3 border-t border-rule-warm pt-4">
        <label htmlFor="doctor-instruction-input" className="sr-only">
          Instruction or review for patient
        </label>
        <textarea
          id="doctor-instruction-input"
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write review notes, follow-up steps, or instructions for the patient…"
          className="w-full rounded-[3px] border border-rule-strong/50 bg-paper px-3.5 py-2.5 text-[0.9375rem] text-ink placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
        />

        {previewUrl && (
          <div className="flex flex-wrap items-center gap-3 rounded-[3px] border border-rule-warm bg-paper-2 px-3 py-2">
            <audio controls src={previewUrl} className="h-9 flex-1" />
            <span className="mk-caption mk-num font-code text-muted">{seconds}s</span>
            <button
              type="button"
              onClick={clearRecording}
              aria-label="Discard recorded voice note"
              className="flex h-9 w-9 items-center justify-center rounded-[3px] text-muted transition hover:text-vermilion"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        )}

        {error && (
          <p role="alert" className="text-[0.875rem] text-vermilion">
            {error}
          </p>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3">
          {recording ? (
            <button
              type="button"
              onClick={stopRecording}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[3px] border border-vermilion bg-vermilion/10 px-4 text-[0.875rem] font-medium text-vermilion transition hover:bg-vermilion/15"
            >
              <Square className="h-4 w-4 fill-current" aria-hidden="true" />
              Stop recording ({seconds}s)
            </button>
          ) : (
            <button
              type="button"
              onClick={startRecording}
              disabled={busy}
              className="inline-flex min-h-[44px] items-center gap-2 rounded-[3px] border border-rule-strong/50 bg-paper px-4 text-[0.875rem] font-medium text-ink transition hover:border-verdigris disabled:opacity-60"
            >
              <Mic className="h-4 w-4 text-verdigris-deep" aria-hidden="true" />
              {recordedBlob ? 'Re-record voice note' : 'Record voice note'}
            </button>
          )}

          <button
            type="submit"
            disabled={busy || recording || (!text.trim() && !recordedBlob)}
            className="mk-btn mk-btn--dark min-h-[44px] disabled:opacity-60"
          >
            {busy ? 'Sending…' : 'Send to patient'}
            <Send className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </form>
    </section>
  );
}
