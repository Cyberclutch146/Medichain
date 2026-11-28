'use client';

import React, { useId, useRef, useState } from 'react';
import { AlertCircle } from 'lucide-react';
import { LabReport } from '../types';
import { Arrow } from './marketing/marks';

import type { ApiInstitution } from '../lib/api';

interface ReportDropzoneProps {
  /** Called with a checked file and optional confirmed lab; a rejected promise shows its message on the panel. */
  onAddFile: (file: File, issuer?: { issuerInstId?: string; issuerName?: string }) => void | Promise<void>;
  institutions?: ApiInstitution[];
}

const ACCEPTED_TYPES = ['application/pdf', 'image/png', 'image/jpeg'];
const ACCEPTED_EXT = /\.(pdf|png|jpe?g)$/i;
const MAX_BYTES = 15 * 1024 * 1024; // the API's limit (backend MAX_UPLOAD_BYTES)

/** Returns a reason the file can't be added, or null. `accept` only filters the picker, never a drop. */
export function checkReportFile(file: File): string | null {
  const typeOk = ACCEPTED_TYPES.includes(file.type) || (file.type === '' && ACCEPTED_EXT.test(file.name));
  if (!typeOk) return `“${file.name}” isn’t a PDF or image. Add a PDF, PNG or JPEG of the report.`;
  if (file.size > MAX_BYTES) return `“${file.name}” is larger than 15 MB. Add a smaller scan or the lab’s PDF.`;
  return null;
}

/**
 * Mock data only: the report is added to the vault immediately and marked unverified. With the
 * API, the file is uploaded and the dashboard reloads the record instead.
 */
export function toUnverifiedReport(file: File): LabReport {
  return {
    id: `rep-${Date.now()}`,
    title: file.name.replace(/\.[^/.]+$/, '') || 'Lab report',
    date: new Date().toISOString().split('T')[0],
    displayDate: 'Today',
    labName: 'Lab not identified yet',
    summary: 'Values have not been read yet, and the report is not sealed.',
    verifiedAuthentic: false,
    keyBiomarkers: [],
  };
}

/** A dashed slip: the screen's one primary action. Drop anywhere on it, or choose a file. */
export function ReportDropzone({ onAddFile, institutions = [] }: ReportDropzoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [labInput, setLabInput] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [lastAdded, setLastAdded] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const hintId = useId();
  const labListId = useId();
  const labInputId = useId();

  const addFile = async (file: File) => {
    const problem = checkReportFile(file);
    setError(problem);
    if (problem || busy) return;
    setBusy(true);
    try {
      const cleanLab = labInput.trim();
      const matched = institutions.find((i) => i.name.toLowerCase() === cleanLab.toLowerCase());
      const issuer = matched ? { issuerInstId: matched.id } : cleanLab ? { issuerName: cleanLab } : undefined;
      await onAddFile(file, issuer);
      setLastAdded(file.name);
      setLabInput('');
    } catch (e) {
      setError(e instanceof Error ? e.message : `“${file.name}” could not be added.`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section
      aria-labelledby="add-title"
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        const file = e.dataTransfer.files?.[0];
        if (file) addFile(file);
      }}
      className={`rounded-[3px] border border-dashed p-6 transition-colors duration-quick ease-standard sm:p-8 ${
        isDragging ? 'border-verdigris bg-sage/40' : 'border-rule-strong/60 bg-surface'
      }`}
    >
      <h2 id="add-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
        Add a report
      </h2>
      <p id={hintId} className="mt-2 text-[0.9375rem] leading-relaxed text-ink-950/75 [text-wrap:pretty]">
        Lab reports, prescriptions, or medicine receipts (PDF, PNG or JPEG up to 15 MB). Verified automatically on upload.
      </p>

      <div className="mt-4">
        <label htmlFor={labInputId} className="mk-caption block font-medium text-muted">
          Issuing lab (optional)
        </label>
        <input
          id={labInputId}
          type="text"
          list={labListId}
          value={labInput}
          onChange={(e) => setLabInput(e.target.value)}
          placeholder="e.g. City Diagnostics"
          className="mt-1 min-h-[44px] w-full rounded-[3px] border border-rule-strong/50 bg-paper px-3.5 text-[0.9375rem] text-ink placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris"
        />
        <datalist id={labListId}>
          {institutions.map((inst) => (
            <option key={inst.id} value={inst.name} />
          ))}
        </datalist>
      </div>

      <input
        type="file"
        ref={fileInputRef}
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) addFile(file);
          e.target.value = ''; // allow choosing the same file again
        }}
        accept=".pdf,.png,.jpg,.jpeg"
        className="hidden"
        tabIndex={-1}
        aria-hidden="true"
      />

      <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-3">
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          aria-describedby={hintId}
          disabled={busy}
          aria-busy={busy}
          className="mk-btn mk-btn--dark disabled:opacity-60"
        >
          {busy ? 'Adding…' : 'Choose a file'}
          <Arrow size={16} />
        </button>
        <span className="mk-caption text-muted">or drop it on this panel</span>
      </div>

      {error && (
        <p role="alert" className="mc-swap mt-5 flex items-start gap-2 text-[0.9375rem] text-vermilion">
          <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0" aria-hidden="true" />
          {error}
        </p>
      )}
      {!error && lastAdded && (
        <p key={lastAdded} className="mc-swap mt-5 text-[0.9375rem] text-ink">
          <strong className="font-medium">{lastAdded}</strong> is verified and saved in your vault.
        </p>
      )}
    </section>
  );
}
