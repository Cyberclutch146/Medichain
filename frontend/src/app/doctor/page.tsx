'use client';

import React, { useEffect, useState } from 'react';
import { Header } from '../../components/Header';
import { TrendSheet } from '../../components/doctor/TrendSheet';
import { SourceDialog } from '../../components/doctor/SourceDialog';
import { ClinicQrCard } from '../../components/doctor/ClinicQrCard';
import { ReportCompareCard } from '../../components/ReportCompareCard';
import { DoctorInstructionBox } from '../../components/doctor/DoctorInstructionBox';
import { DoctorApplicationCard } from '../../components/DoctorApplicationCard';
import { SignInCard } from '../../components/SignInCard';
import { SealMark, Arrow } from '../../components/marketing/marks';
import { clearStoredToken, completeEmailLinkSignIn, consumeMagicLinkHash, getStoredToken } from '../../lib/auth';
import { formatDay } from '../../lib/consent';
import * as api from '../../lib/api';

type DoctorTab = 'summary' | 'reports';

const { plural, errorMessage } = api;
const loadAsDoctor: (documentId: string) => ReturnType<typeof api.fetchOriginal> = (id) => api.fetchOriginal(id, 'doctor');
const loadInstructionAudioAsDoctor = (instructionId: string) => api.fetchInstructionAudio(instructionId, 'doctor');

/**
 * The doctor's workspace (Implementation Plans slice 7): patients who shared their record, and
 * for one of them the one-page summary and the shared reports. Live data only; every read here
 * lands in the patient's access log.
 */
export default function DoctorPage() {
  const [tab, setTab] = useState<DoctorTab>('summary');
  const [sinceLastOnly, setSinceLastOnly] = useState(false);
  const [doctor, setDoctor] = useState<{ name: string; patients: api.DoctorPatient[] } | null>(null);
  const [doctorProfile, setDoctorProfile] = useState<api.ApiDoctorProfile | null>(null);
  const [needsApplication, setNeedsApplication] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [file, setFile] = useState<api.PatientFile | null>(null);
  const [instructions, setInstructions] = useState<api.ApiDoctorInstruction[]>([]);
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [source, setSource] = useState<api.SheetSource | null>(null);

  const loadWorkspace = React.useCallback(() => {
    setError(null);
    setNeedsApplication(false);
    return api
      .loadDoctor()
      .then((d) => {
        setNeedsSignIn(false);
        setDoctor(d);
        setSelected(d.patients[0]?.id ?? null);
        api.fetchMyDoctorProfile().then(setDoctorProfile).catch(() => {});
      })
      .catch(async (e) => {
        if (e instanceof api.AuthRequiredError) {
          setNeedsSignIn(true);
          return;
        }
        try {
          const prof = await api.fetchMyDoctorProfile();
          setDoctorProfile(prof);
          if (prof.verification_status !== 'verified') {
            setNeedsApplication(true);
            return;
          }
        } catch {
          // no doctor application yet
          setNeedsApplication(true);
          return;
        }
        setError(errorMessage(e));
      });
  }, []);

  useEffect(() => {
    const tok = getStoredToken('doctor') ?? consumeMagicLinkHash('doctor');
    if (!tok) {
      completeEmailLinkSignIn('doctor')
        .then((fbTok) => {
          if (!fbTok) setNeedsSignIn(true);
          else loadWorkspace();
        })
        .catch(() => setNeedsSignIn(true));
      return;
    }
    loadWorkspace();
  }, [loadWorkspace]);

  const handleSignOut = () => {
    clearStoredToken('doctor');
    setDoctor(null);
    setDoctorProfile(null);
    setNeedsApplication(false);
    setSelected(null);
    setFile(null);
    setNeedsSignIn(true);
  };

  useEffect(() => {
    if (!selected) return;
    let gone = false; // a slower answer for the previous patient must not replace this one
    setFile(null);
    setInstructions([]);
    api
      .loadPatientFile(selected)
      .then((f) => !gone && setFile(f))
      .catch((e) => !gone && setError(errorMessage(e)));
    api
      .fetchDoctorInstructions(selected)
      .then((list) => !gone && setInstructions(list))
      .catch(() => !gone && setInstructions([]));
    return () => {
      gone = true;
    };
  }, [selected]);

  const firstName = file?.name.split(' ')[0] ?? 'the patient';
  const title = needsApplication ? 'Doctor verification' : (file?.name ?? 'Your patients');
  const line = needsSignIn
    ? 'Sign in as a verified doctor to view patients who shared their records with you.'
    : needsApplication
      ? 'Apply with your medical council registration to receive shared patient records.'
      : error
        ? error
        : file
          ? `Shared with you until ${formatDay(file.accessUntil)}: ${plural(file.reports.length, 'report')}. Every view is logged in ${firstName}’s access log.`
          : doctor && doctor.patients.length === 0
            ? 'No patient has shared their record with you yet.'
            : 'Loading…';

  return (
    <>
      <a href="#main" className="mk-skip">
        Skip to content
      </a>

      <Header
        tabs={[
          { id: 'summary', label: 'Summary' },
          { id: 'reports', label: 'Reports', badge: file?.reports.length },
        ]}
        currentTab={tab}
        onSelectTab={setTab}
        userName={doctor?.name ?? ''}
        onSignOut={doctor ? handleSignOut : undefined}
      >
        <div className="pb-12 pt-10">
          <h1 className="mk-display text-[clamp(2.25rem,4.6vw,3.75rem)] font-[360] leading-[0.98] tracking-[-0.03em] text-paper">{title}</h1>
          <p className="mk-lede mt-5 max-w-[40rem] text-mist">{line}</p>
        </div>
      </Header>

      <main id="main" className="mk-paper-grain bg-paper">
        <div className="mk-container grid grid-cols-12 gap-x-6 gap-y-12 py-14 lg:py-20">
          {needsSignIn && (
            <div className="col-span-12">
              <SignInCard role="doctor" onSignedIn={loadWorkspace} />
            </div>
          )}
          {needsApplication && !needsSignIn && (
            <div className="col-span-12">
              <DoctorApplicationCard
                existing={doctorProfile}
                onSubmit={async (payload) => {
                  const saved = await api.applyAsDoctor(payload);
                  setDoctorProfile(saved);
                  if (saved.verification_status === 'verified') {
                    await loadWorkspace();
                  }
                  return saved;
                }}
              />
            </div>
          )}
          {doctorProfile?.verification_status === 'verified' && (!doctor || doctor.patients.length === 0) && !needsSignIn && !needsApplication && (
            <div className="col-span-12 max-w-[22rem]">
              <ClinicQrCard profile={doctorProfile} />
            </div>
          )}
          {doctor && doctor.patients.length > 0 && (
            // One patient: on a phone the list would only push the summary below the fold.
            <nav aria-labelledby="patients-title" className={`col-span-12 space-y-6 lg:col-span-3 print:hidden ${doctor.patients.length === 1 && doctorProfile?.verification_status !== 'verified' ? 'hidden lg:block' : ''}`}>
              {doctorProfile?.verification_status === 'verified' && <ClinicQrCard profile={doctorProfile} />}
              <div>
                <h2 id="patients-title" className="mk-caption font-medium text-muted">
                  Patients
                </h2>
                <ul className="mt-2 border-t border-rule-warm">
                  {doctor.patients.map((p) => (
                    <li key={p.id} className="border-b border-rule-warm">
                      <button
                        type="button"
                        onClick={() => setSelected(p.id)}
                        aria-current={p.id === selected ? 'true' : undefined}
                        className={`flex min-h-[56px] w-full flex-col items-start justify-center py-3 text-left transition-colors ${
                          p.id === selected ? 'text-ink' : 'text-ink-950/70 hover:text-ink'
                        }`}
                      >
                        <span className={`text-[0.9375rem] ${p.id === selected ? 'font-medium' : ''}`}>{p.name}</span>
                        <span className="mk-caption mk-num text-muted">Until {formatDay(p.accessUntil)}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            </nav>
          )}

          {file && (
            <section aria-labelledby="workspace-title" key={tab} className="mc-swap col-span-12 lg:col-span-8 lg:col-start-5 print:col-span-12 print:col-start-1">
              {tab === 'summary' ? (
                <>
                  <div className="flex flex-wrap items-baseline justify-between gap-4">
                    <h2 id="workspace-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
                      Pre-consult brief
                    </h2>
                    <div className="flex flex-wrap items-center gap-3 print:hidden">
                      {file.lastVisitAt && (
                        <button
                          type="button"
                          aria-pressed={sinceLastOnly}
                          onClick={() => setSinceLastOnly(!sinceLastOnly)}
                          className={`min-h-[44px] rounded-[3px] border px-3.5 text-[0.875rem] transition-colors ${
                            sinceLastOnly ? 'border-ink bg-ink text-paper' : 'border-rule-warm bg-surface text-ink hover:border-ink'
                          }`}
                        >
                          {sinceLastOnly ? `Showing new since ${formatDay(file.lastVisitAt)}` : `Filter: since ${formatDay(file.lastVisitAt)} (${file.newSinceLastVisit})`}
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => window.print()}
                        className="mk-btn mk-btn--ghost-light min-h-[44px]"
                      >
                        Print / Save PDF
                      </button>
                    </div>
                  </div>
                  <p className="mb-6 mt-2 max-w-[36rem] text-[0.9375rem] leading-relaxed text-ink-950/75">
                    The latest confirmed value of each test, with the lab’s flag, RCV significance, and the change since the one before. Each value links to its source page and box.
                  </p>
                  <TrendSheet
                    rows={sinceLastOnly ? file.rows.filter((r) => r.sinceLastVisit) : file.rows}
                    onOpenSource={setSource}
                  />
                </>
              ) : (
                <>
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-ink pb-4">
                    <div>
                      <h2 id="workspace-title" className="mk-display text-[1.625rem] font-[400] leading-tight tracking-[-0.015em]">
                        Shared reports
                      </h2>
                      <p className="mk-caption mt-1 text-muted">
                        Select any report to inspect the original file.
                      </p>
                    </div>
                    <span className="mk-caption mk-num text-muted">
                      {plural(file.reports.length, 'report')} shared
                    </span>
                  </div>
                  <ul className="border-t-0">
                    {file.reports.map((r) => {
                      const catLabel =
                        r.category === 'prescription'
                          ? 'Prescription'
                          : r.category === 'medicine_receipt'
                            ? 'Medicine receipt'
                            : r.category === 'lab_report'
                              ? 'Lab report'
                              : null;
                      return (
                        <li key={r.id} className="border-b border-ink-950/10">
                          <button
                            type="button"
                            onClick={() => setSource({ documentId: r.id, title: r.title, page: 1 })}
                            aria-label={`Open ${r.title}, issued ${r.displayDate}, ${r.sealed ? 'sealed' : 'not yet confirmed by the patient'}`}
                            className="group grid min-h-[68px] w-full grid-cols-[1fr_auto] items-center gap-x-5 gap-y-1 rounded-[3px] px-3 py-4 text-left transition-colors duration-quick hover:bg-surface/80 focus-visible:outline-offset-0 sm:grid-cols-[7.5rem_1fr_auto]"
                          >
                            <span className="mk-caption mk-num hidden font-code text-muted sm:block">{r.displayDate}</span>
                            <span className="min-w-0">
                              <span className="mk-display block break-words text-[1.125rem] leading-snug text-ink">{r.title}</span>
                              <span className="mk-caption mt-0.5 block text-muted">
                                <span className="mk-num font-code sm:hidden">{r.displayDate} · </span>
                                {catLabel ? `${catLabel} · ` : ''}
                                {r.labName}
                              </span>
                            </span>
                            <span className="flex items-center gap-3">
                              <span className={`flex items-center gap-1.5 text-[0.8125rem] font-medium whitespace-nowrap ${r.sealed ? 'text-verdigris-deep' : 'text-muted'}`}>
                                {r.sealed ? <SealMark size={20} animate={false} /> : null}
                                {r.sealed ? 'Sealed' : 'Not confirmed yet'}
                              </span>
                              <Arrow size={16} className="text-muted transition-transform duration-quick ease-enter group-hover:translate-x-[3px] group-hover:text-ink" />
                            </span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                  <ReportCompareCard
                    reports={file.reports.filter((r) => r.sealed).map((r) => ({ id: r.id, title: r.title, displayDate: r.displayDate }))}
                    onCompare={(aId, bId) => api.compareReports(aId, bId, 'doctor')}
                  />
                </>
              )}
              {selected && (
                <DoctorInstructionBox
                  patientName={firstName}
                  instructions={instructions}
                  loadAudio={loadInstructionAudioAsDoctor}
                  onSend={async (payload) => {
                    const created = await api.sendDoctorInstruction(selected, payload);
                    setInstructions((prev) => [...prev, created]);
                  }}
                />
              )}
            </section>
          )}
        </div>
      </main>

      <SourceDialog source={source} load={loadAsDoctor} onClose={() => setSource(null)} />

      <footer className="mk-on-dark bg-ink-950 text-mist">
        <div className="mk-container mk-caption py-8">
          <p>
            MediChain prototype with synthetic patient data.{' '}
            <a href="/dashboard" className="underline decoration-mist/50 underline-offset-4 hover:text-paper">
              See the patient’s view (demo)
            </a>
          </p>
        </div>
      </footer>
    </>
  );
}
