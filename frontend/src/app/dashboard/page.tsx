'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Header, type DashboardTab } from '../../components/Header';
import { HeroTrajectory } from '../../components/HeroTrajectory';
import { ReportDropzone } from '../../components/ReportDropzone';
import { ReportList } from '../../components/ReportList';
import { ReportDetailModal } from '../../components/ReportDetailModal';
import { ReceiptDrawer } from '../../components/ReceiptDrawer';
import { DoctorAccessCard, SharingStrip } from '../../components/DoctorAccessCard';
import { CaregiverCard } from '../../components/CaregiverCard';
import { OnboardingCard, type OnboardingValues } from '../../components/OnboardingCard';
import { PatientAssistantCard } from '../../components/PatientAssistantCard';
import { DoctorInstructionsCard } from '../../components/DoctorInstructionsCard';
import { ReportCompareCard } from '../../components/ReportCompareCard';
import { SignInCard } from '../../components/SignInCard';
import { Toast, type ToastMessage } from '../../components/Toast';
import { SealMark } from '../../components/marketing/marks';
import { BiomarkerPoint, LabReport, CryptographicReceipt, DoctorAccess, ReviewItem } from '../../types';
import * as api from '../../lib/api';
import { clearStoredToken, completeEmailLinkSignIn, consumeMagicLinkHash, getStoredToken } from '../../lib/auth';
import { formatDay } from '../../lib/consent';
import { trendSummary } from '../../lib/trend';
import { Search, X } from 'lucide-react';

const delay = (ms: number) => ({ '--d': `${ms}ms` }) as React.CSSProperties;

const { plural, errorMessage } = api;

const EMPTY_ACCESS: DoctorAccess = {
  doctorName: api.DEMO_DOCTOR.name,
  title: 'Consulting doctor',
  institution: '',
  specialty: '',
  expiresAt: null,
  daysRemaining: 0,
  active: false,
  auditLog: [],
};

export default function DashboardPage() {
  const [currentTab, setCurrentTab] = useState<DashboardTab>('overview');
  const [enter, setEnter] = useState(true); // the masthead entrance plays once, on first load
  const [reports, setReports] = useState<LabReport[]>([]);
  const [trajectory, setTrajectory] = useState<BiomarkerPoint[]>([]);
  const [significance, setSignificance] = useState<api.ApiSignificance | null>(null);
  const [firstName, setFirstName] = useState('');
  const [userName, setUserName] = useState('');
  const [consents, setConsents] = useState<api.ApiConsent[]>([]);
  const [instructions, setInstructions] = useState<api.ApiDoctorInstruction[]>([]);
  const [institutions, setInstitutions] = useState<api.ApiInstitution[]>([]);
  const [profile, setProfile] = useState<api.ApiPatientProfile | null>(null);
  const [activePatientId, setActivePatientId] = useState<string | null>(null);
  const [careSummary, setCareSummary] = useState<api.ApiCareSummary>({ as_patient: [], as_caregiver: [], incoming_invites: [] });
  const [needsSignIn, setNeedsSignIn] = useState(false);
  const [ready, setReady] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [freshId, setFreshId] = useState<string | null>(null);
  const [doctorAccess, setDoctorAccess] = useState<DoctorAccess>(EMPTY_ACCESS);
  const [selectedReportDetail, setSelectedReportDetail] = useState<LabReport | null>(null);
  const [selectedReceipt, setSelectedReceipt] = useState<CryptographicReceipt | null>(null);
  const [toast, setToast] = useState<ToastMessage | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [shareNotice, setShareNotice] = useState<string | null>(null);
  const [deskShareCode, setDeskShareCode] = useState<string | null>(null);
  const toastId = useRef(0);

  const showToast = (text: string, tone: ToastMessage['tone'] = 'success') => {
    toastId.current += 1;
    setToast({ id: toastId.current, text, tone });
  };

  const refresh = useCallback(async (targetPatientId: string | null = activePatientId) => {
    const [record, care, labs] = await Promise.all([
      api.loadRecord(new Date(), targetPatientId),
      api.loadCareSummary().catch(() => ({ as_patient: [], as_caregiver: [], incoming_invites: [] }) as api.ApiCareSummary),
      api.loadInstitutions('lab').catch(() => [] as api.ApiInstitution[]),
    ]);
    setReports(record.reports);
    setTrajectory(record.trajectory);
    setSignificance(record.significance);
    setFirstName(record.firstName);
    setUserName(record.name);
    setProfile(record.profile);
    setConsents(record.consents);
    setInstructions(record.instructions);
    setDoctorAccess(record.access);
    setCareSummary(care);
    setInstitutions(labs);
    setSelectedReportDetail((open) => (open ? (record.reports.find((r) => r.id === open.id) ?? null) : null)); // an open report shows its new state
    setNeedsSignIn(false);
    setLoadError(null);
    setReady(true);
  }, [activePatientId]);

  useEffect(() => {
    if (typeof window !== 'undefined') {
      const code = new URLSearchParams(window.location.search).get('share');
      if (code && code.trim()) {
        setDeskShareCode(code.trim().toUpperCase());
        setCurrentTab('doctor');
      }
    }
    const tok = getStoredToken('patient') ?? consumeMagicLinkHash('patient');
    if (!tok) {
      completeEmailLinkSignIn('patient')
        .then((fbTok) => {
          if (!fbTok) setNeedsSignIn(true);
          else refresh().catch(() => setNeedsSignIn(true));
        })
        .catch(() => setNeedsSignIn(true));
      return;
    }
    refresh().catch((e) => {
      if (e instanceof api.AuthRequiredError) setNeedsSignIn(true);
      else setLoadError(errorMessage(e));
    });
  }, [refresh]);

  const handleSignOut = () => {
    clearStoredToken('patient');
    setReady(false);
    setNeedsSignIn(true);
    setReports([]);
    setTrajectory([]);
    setProfile(null);
    setConsents([]);
    setUserName('');
    setFirstName('');
  };

  /** Runs an API action; a failure becomes a notice instead of a silent no-op. */
  const run = (action: () => Promise<void>) =>
    action().catch((e) => {
      if (e instanceof api.AuthRequiredError) setNeedsSignIn(true);
      else showToast(errorMessage(e), 'notice');
    });
  const doctorId = consents.find((c) => c.grantee_id)?.grantee_id ?? api.DEMO_DOCTOR.id;
  const pendingInvites = consents.filter((c) => c.status === 'pending');

  const selectTab = (tab: DashboardTab) => {
    setEnter(false);
    setFreshId(null); // the "just added" expansion plays once, not on every return to a tab
    setCurrentTab(tab);
  };

  /** Errors are left to the panel, which shows them beside the file. */
  const handleAddFile = async (file: File, issuer?: { issuerInstId?: string; issuerName?: string }) => {
    const doc = await api.uploadReport(file, activePatientId, issuer);
    let sealed = doc.status === 'registered';
    if (!sealed) {
      try {
        const res = await api.confirmReport(doc.id);
        sealed = res.status === 'registered';
      } catch {
        // Keep unsealed only if an extracted lab value explicitly needs manual review.
      }
    }
    await refresh();
    setFreshId(doc.id);
    showToast(sealed ? `Added and verified “${doc.title}”.` : `Added “${doc.title}”.`);
    return sealed;
  };

  const handleDeleteReport = (report: LabReport) => {
    run(async () => {
      await api.deleteReport(report.id);
      if (selectedReportDetail?.id === report.id) setSelectedReportDetail(null);
      await refresh();
      showToast(`Removed “${report.title}”.`);
    });
  };

  /** Both throw to the dialog, which shows the API's reason beside the value or the button. */
  const handleCorrect = async (item: ReviewItem, value: number) => {
    await api.correctValue(item.id, value, item.expectedUnit);
    await refresh();
  };

  const handleConfirm = async (report: LabReport) => {
    const { status } = await api.confirmReport(report.id);
    await refresh();
    if (status !== 'registered') return 'Your values are confirmed, but the chain didn’t answer, so the seal is waiting. Press Confirm and seal again to retry.';
  };

  const handleSaveOnboarding = async (values: OnboardingValues) => {
    await api.saveProfile(values);
    await refresh();
    showToast('Your health profile is saved.');
  };

  const handleRevokeDoctorAccess = () => {
    const done = () => showToast(`Access stopped. ${doctorAccess.doctorName} can no longer open your reports.`);
    run(async () => {
      await api.revokeAccess(consents.filter((c) => c.status === 'active').map((c) => c.id));
      await refresh();
      done();
    });
  };

  const handleGrantDoctorAccess = () => {
    const done = () => showToast(`Granted 7-day consultation access to ${doctorAccess.doctorName}.`);
    run(async () => {
      await api.grantAccess(doctorId);
      await refresh();
      done();
    });
  };

  const handleShareWithDoctor = (report: LabReport) => {
    if (!doctorAccess.active) {
      // Shown inside the dialog: a toast would sit underneath the modal's top layer.
      setShareNotice(`Sharing is stopped. Give ${doctorAccess.doctorName} access before sharing a report.`);
      return;
    }
    const covered = api.isShared(consents, report.id);
    run(async () => {
      if (!covered) {
        await api.grantAccess(doctorId, doctorAccess.daysRemaining || 7, [report.id]);
        await refresh();
      }
      showToast(covered ? `${doctorAccess.doctorName} can already open “${report.title}”.` : `Shared “${report.title}” with ${doctorAccess.doctorName}.`);
      setSelectedReportDetail(null);
    });
  };

  const filteredReports = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return reports;
    return reports.filter(
      (r) =>
        r.title.toLowerCase().includes(q) ||
        r.labName.toLowerCase().includes(q) ||
        r.keyBiomarkers.some((b) => b.name.toLowerCase().includes(q))
    );
  }, [reports, searchQuery]);

  const openReport = (rep: LabReport) => {
    setShareNotice(null);
    setSelectedReportDetail(rep);
  };

  // Every number in the masthead is computed from the record (AI rule R1).
  const sealed = reports.filter((r) => r.verifiedAuthentic);
  const labCount = new Set(sealed.map((r) => r.labName).filter((name) => name !== api.LAB_UNKNOWN)).size;
  const unverified = reports.length - sealed.length;
  const trend = trendSummary(trajectory.map((p) => p.value));
  const first = trajectory[0];
  const latest = trajectory[trajectory.length - 1];
  const latestSealed = reports.some((r) => r.verifiedAuthentic && r.date === latest?.date);

  const headline: Record<DashboardTab, { title: string; line: string }> = {
    overview: {
      title: firstName ? `${firstName}’s lab record` : 'Your lab record',
      line: `${plural(sealed.length, 'sealed report')}${labCount ? ` from ${plural(labCount, 'lab')}` : ''}${
        first && latest ? `, ${first.displayDate} to ${latest.displayDate}` : ''
      }.`,
    },
    reports: {
      title: 'Reports',
      line: `${sealed.length} sealed${unverified ? `, ${unverified} not yet sealed` : ''}. Search by test, lab or title.`,
    },
    doctor: {
      title: 'Doctor access',
      line: doctorAccess.active
        ? `${doctorAccess.doctorName} can open your reports for ${doctorAccess.daysRemaining} more days.`
        : 'No doctor can open your reports right now.',
    },
    family: {
      title: 'Family & dependants',
      line: activePatientId ? `Currently viewing ${userName || 'a family member'}’s record.` : 'Manage caregiver access and dependant profiles.',
    },
  };
  const { title, line } = ready
    ? headline[currentTab]
    : needsSignIn
      ? { title: 'Your lab record', line: 'Sign in with your mobile number or email to open your health record.' }
      : { title: 'Your lab record', line: loadError ?? 'Loading your record…' };

  return (
    <>
      <a href="#main" className="mk-skip">
        Skip to content
      </a>

      <Header
        tabs={[
          { id: 'overview', label: 'Overview' },
          { id: 'reports', label: 'Reports', badge: reports.length },
          { id: 'doctor', label: 'Doctor access' },
          { id: 'family', label: 'Family' },
        ]}
        currentTab={currentTab}
        onSelectTab={selectTab}
        userName={userName}
        onSignOut={ready ? handleSignOut : undefined}
      >
        <div className={`grid grid-cols-12 items-end gap-x-6 gap-y-10 ${currentTab === 'overview' ? 'pb-14 pt-12 lg:pb-20 lg:pt-16' : 'pb-12 pt-10'}`}>
          <div key={currentTab} className={`col-span-12 lg:col-span-7 ${enter ? '' : 'mc-swap'}`}>
            <h1 className="mk-display text-[clamp(2.5rem,5.4vw,4.5rem)] font-[360] leading-[0.98] tracking-[-0.03em] text-paper">
              <span className={enter ? 'mk-line' : undefined} style={{ '--i': 0 } as React.CSSProperties}>
                <span>{title}</span>
              </span>
            </h1>
            <p className={`mk-lede mt-5 max-w-[34rem] text-mist ${enter ? 'mk-fade-up' : ''}`} style={delay(420)}>
              {line}
            </p>
          </div>

          {ready && currentTab === 'overview' && latest && trend && (
            <figure
              aria-label={`Latest HbA1c ${latest.value} percent from ${latest.lab}, ${trend.delta < 0 ? 'down' : 'up'} ${Math.abs(trend.delta)} points since ${first.displayDate}`}
              className={`col-span-12 w-full max-w-[21rem] justify-self-start rounded-[3px] bg-paper px-6 pb-5 pt-5 text-ink shadow-sheet sm:justify-self-end lg:col-span-5 ${enter ? 'mk-fade-up' : ''}`}
              style={delay(560)}
            >
              <div className="flex items-baseline justify-between gap-4">
                <span className="mk-caption font-semibold">{latest.lab}</span>
                <span className="mk-caption mk-num font-code text-muted">{formatDay(latest.date)}</span>
              </div>
              <p className="mk-caption text-muted">Latest HbA1c</p>
              <p className="mk-display mk-num mt-5 text-[3.25rem] font-[380] leading-[0.9] tracking-[-0.03em]">
                {latest.value.toFixed(1)}
                <span className="ml-1 text-[1.375rem] tracking-normal">%</span>
              </p>
              <p className="mt-2 text-[0.9375rem] text-ink-950/80">
                {trend.delta === 0
                  ? `Same as ${first.displayDate}.`
                  : `${Math.abs(trend.delta).toFixed(1)} points ${trend.delta < 0 ? 'lower' : 'higher'} than ${first.displayDate}.`}
              </p>
              {/* Whether the change is real is said once, beside the chart that shows it. */}
              {latestSealed && (
                <figcaption className="mt-4 flex items-center gap-2.5 border-t border-dashed border-ink-950/25 pt-4 text-verdigris-deep">
                  <SealMark size={26} delay={enter ? 1250 : 0} animate={enter} />
                  <span className="text-[0.875rem] font-medium">Sealed on {formatDay(latest.date)}</span>
                </figcaption>
              )}
            </figure>
          )}
        </div>
      </Header>

      <main id="main" key={currentTab} className="mc-swap">
        {needsSignIn && (
          <div className="mk-paper-grain bg-paper-2">
            <div className="mk-container py-14 lg:py-20">
              <SignInCard role="patient" onSignedIn={refresh} />
            </div>
          </div>
        )}
        {ready && currentTab === 'overview' && (
          <>
            <div className="mk-paper-grain bg-paper">
              <div className={`mk-container ${trajectory.length > 0 ? 'py-14 lg:py-20' : 'py-10 lg:py-12'}`}>
                <HeroTrajectory points={trajectory} significance={significance} />
              </div>
            </div>
            {/* Below the trajectory, so the record leads and the form waits its turn. */}
            {profile && !profile.onboarding_complete && (
              <div className="mk-paper-grain bg-paper">
                <div className="mk-container pb-14 lg:pb-20">
                  <OnboardingCard
                    initialName={profile.full_name ?? ''}
                    initialLanguage={profile.preferred_language}
                    onSubmit={handleSaveOnboarding}
                  />
                </div>
              </div>
            )}
            <div className="mk-paper-grain bg-paper-2">
              {/* The upload, the screen's one primary action, leads on a phone; on desktop it tops the side column. */}
              <div className="mk-container grid grid-cols-12 items-start gap-x-6 gap-y-14 py-14 lg:grid-rows-[auto_1fr] lg:gap-y-12 lg:py-20">
                <div className="col-span-12 lg:col-span-4 lg:col-start-9 lg:row-start-1">
                  <ReportDropzone onAddFile={handleAddFile} institutions={institutions} />
                </div>
                <div className="col-span-12 space-y-12 lg:col-span-7 lg:col-start-1 lg:row-span-2 lg:row-start-1">
                  <ReportList reports={reports} freshId={freshId} onSelectReport={openReport} onDeleteReport={handleDeleteReport} />
                  <DoctorInstructionsCard
                    instructions={instructions}
                    loadAudio={(id) => api.fetchInstructionAudio(id, 'patient')}
                  />
                </div>
                <div className="col-span-12 space-y-12 lg:col-span-4 lg:col-start-9 lg:row-start-2">
                  <SharingStrip access={doctorAccess} onManage={() => selectTab('doctor')} />
                  <PatientAssistantCard
                    language={profile?.preferred_language ?? 'en'}
                    onAsk={api.askAssistant}
                  />
                </div>
              </div>
            </div>
          </>
        )}

        {ready && currentTab === 'reports' && (
          <div className="mk-paper-grain bg-paper-2">
            <div className="mk-container grid grid-cols-12 gap-x-6 gap-y-12 py-14 lg:py-20">
              <div className="col-span-12 lg:col-span-7">
                <label htmlFor="report-search" className="mk-caption font-medium text-muted">
                  Search reports
                </label>
                <div className="relative mt-2 mb-10">
                  <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" aria-hidden="true" />
                  <input
                    id="report-search"
                    type="search"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder="Test, lab or report title"
                    className="min-h-[52px] w-full rounded-[3px] border border-rule-strong/50 bg-surface py-3 pl-11 pr-12 text-[0.9375rem] text-ink transition-colors placeholder:text-muted focus:border-verdigris focus:outline-none focus:ring-1 focus:ring-verdigris [&::-webkit-search-cancel-button]:hidden"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      className="absolute right-1 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-[3px] text-muted transition duration-quick ease-standard hover:text-ink active:scale-[0.97]"
                      aria-label="Clear search"
                    >
                      <X className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
                <ReportList
                  reports={filteredReports}
                  total={reports.length}
                  query={searchQuery}
                  onClearSearch={() => setSearchQuery('')}
                  freshId={freshId}
                  onSelectReport={openReport}
                  onDeleteReport={handleDeleteReport}
                />
                <ReportCompareCard
                  reports={sealed.map((r) => ({ id: r.id, title: r.title, displayDate: r.displayDate }))}
                  onCompare={(aId, bId) => api.compareReports(aId, bId, 'patient')}
                />
              </div>
              <div className="order-first col-span-12 lg:order-none lg:col-span-4 lg:col-start-9">
                <ReportDropzone onAddFile={handleAddFile} institutions={institutions} />
              </div>
            </div>
          </div>
        )}

        {ready && currentTab === 'doctor' && (
          <div className="mk-paper-grain bg-paper">
            <div className="mk-container max-w-[56rem] py-14 lg:py-20">
              <DoctorAccessCard
                access={doctorAccess}
                onRevokeAccess={handleRevokeDoctorAccess}
                onGrantAccess={handleGrantDoctorAccess}
                onLookupDoctor={api.lookupDoctor}
                reports={reports}
                initialShareCode={deskShareCode}
                onShareWithOptions={async (opts) => {
                  await api.grantAccessByCode(opts.shareCode, opts.days, opts.documentIds, {
                    sinceMonths: opts.sinceMonths,
                    purpose: opts.purpose,
                  });
                  setDeskShareCode(null);
                  await refresh();
                  showToast(`Granted ${opts.days === 1 ? '1-day' : `${opts.days}-day`} consultation access.`);
                }}
                onShareByCode={async (code) => {
                  await api.grantAccessByCode(code);
                  await refresh();
                  showToast('Granted 7-day consultation access.');
                }}
                onInviteByPhone={async (phone) => {
                  await api.inviteDoctorByPhone(phone);
                  await refresh();
                  showToast('Invite created. Access activates once your doctor signs up and passes verification.');
                }}
                pendingInvites={pendingInvites}
              />
            </div>
          </div>
        )}

        {ready && currentTab === 'family' && (
          <div className="mk-paper-grain bg-paper">
            <div className="mk-container max-w-[56rem] py-14 lg:py-20">
              <CaregiverCard
                summary={careSummary}
                activePatientId={activePatientId}
                onSelectPatient={(id) => {
                  setActivePatientId(id);
                  refresh(id).catch((e) => showToast(errorMessage(e), 'notice'));
                }}
                onInviteCaregiver={async (phone, scope) => {
                  await api.inviteCaregiver(phone, scope);
                  await refresh();
                  showToast('Caregiver invite sent.');
                }}
                onAcceptInvite={async (relId) => {
                  await api.acceptCareInvite(relId);
                  await refresh();
                  showToast('Care invite accepted.');
                }}
                onRevokeRelationship={async (relId) => {
                  await api.revokeCareRelationship(relId);
                  await refresh();
                  showToast('Care access removed.');
                }}
                onCreateDependant={async (payload) => {
                  const created = await api.createDependant(payload);
                  setActivePatientId(created.patient_id);
                  await refresh(created.patient_id);
                  showToast(`Added ${created.patient_name ?? 'dependant'}’s profile.`);
                }}
              />
            </div>
          </div>
        )}
      </main>

      <ReportDetailModal
        report={selectedReportDetail}
        isOpen={!!selectedReportDetail}
        onClose={() => setSelectedReportDetail(null)}
        onOpenReceipt={(rep) => rep.receipt && setSelectedReceipt(rep.receipt)}
        onShareWithDoctor={handleShareWithDoctor}
        notice={shareNotice}
        doctorName={doctorAccess.doctorName}
        significanceNote={significance?.text ?? null}
        loadOriginal={api.fetchOriginal}
        onCorrect={handleCorrect}
        onConfirm={handleConfirm}
        onManageConsent={() => {
          setSelectedReportDetail(null);
          selectTab('doctor');
        }}
      />

      <ReceiptDrawer receipt={selectedReceipt} isOpen={!!selectedReceipt} onClose={() => setSelectedReceipt(null)} />

      <Toast message={toast} onDismiss={() => setToast(null)} />

      <footer className="mk-on-dark bg-ink-950 text-mist">
        <div className="mk-container mk-caption flex flex-col gap-2 py-8 sm:flex-row sm:items-center sm:justify-between">
          <p>
            MediChain prototype with synthetic patient data on a test blockchain network.{' '}
            <a href="/doctor" className="inline-flex min-h-[44px] items-center underline decoration-mist/50 underline-offset-4 hover:text-paper">
              Doctor workspace
            </a>
          </p>
          <p>
            Photograph via{' '}
            <a href="https://unsplash.com/license" className="inline-flex min-h-[44px] items-center underline decoration-mist/50 underline-offset-4 hover:text-paper" rel="noopener noreferrer" target="_blank">
              Unsplash
            </a>
          </p>
        </div>
      </footer>
    </>
  );
}
