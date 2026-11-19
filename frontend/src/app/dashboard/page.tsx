'use client';

import React, { useMemo, useRef, useState } from 'react';
import { Header, type DashboardTab } from '../../components/Header';
import { HeroTrajectory } from '../../components/HeroTrajectory';
import { ReportDropzone } from '../../components/ReportDropzone';
import { ReportList } from '../../components/ReportList';
import { ReportDetailModal } from '../../components/ReportDetailModal';
import { ReceiptDrawer } from '../../components/ReceiptDrawer';
import { DoctorAccessCard, SharingStrip } from '../../components/DoctorAccessCard';
import { Toast, type ToastMessage } from '../../components/Toast';
import { SealMark } from '../../components/marketing/marks';
import { MOCK_REPORTS, HBA1C_TRAJECTORY, INITIAL_DOCTOR_ACCESS } from '../../data/mockData';
import { LabReport, CryptographicReceipt, DoctorAccess } from '../../types';
import { formatDay, grantAccess, revokeAccess, shareReport } from '../../lib/consent';
import { trendSummary } from '../../lib/trend';
import { Search, X } from 'lucide-react';

const delay = (ms: number) => ({ '--d': `${ms}ms` }) as React.CSSProperties;

export default function DashboardPage() {
  const [currentTab, setCurrentTab] = useState<DashboardTab>('overview');
  const [enter, setEnter] = useState(true); // the masthead entrance plays once, on first load
  const [reports, setReports] = useState<LabReport[]>(MOCK_REPORTS);
  const [freshId, setFreshId] = useState<string | null>(null);
  const [doctorAccess, setDoctorAccess] = useState<DoctorAccess>(INITIAL_DOCTOR_ACCESS);
  const [selectedReportDetail, setSelectedReportDetail] = useState<LabReport | null>(null);
  const [selectedReceipt, setSelectedReceipt] = useState<CryptographicReceipt | null>(null);
  const [toast, setToast] = useState<ToastMessage | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [shareNotice, setShareNotice] = useState<string | null>(null);
  const toastId = useRef(0);

  const showToast = (text: string, tone: ToastMessage['tone'] = 'success') => {
    toastId.current += 1;
    setToast({ id: toastId.current, text, tone });
  };

  const selectTab = (tab: DashboardTab) => {
    setEnter(false);
    setFreshId(null); // the "just added" expansion plays once, not on every return to a tab
    setCurrentTab(tab);
  };

  const handleReportAdded = (newReport: LabReport) => {
    setReports((prev) => [newReport, ...prev]);
    setFreshId(newReport.id);
    showToast(`Added “${newReport.title}”. Not yet verified.`, 'notice');
  };

  const handleRevokeDoctorAccess = () => {
    setDoctorAccess((prev) => revokeAccess(prev, new Date()));
    showToast(`Access stopped. ${doctorAccess.doctorName} can no longer open your reports.`);
  };

  const handleGrantDoctorAccess = () => {
    setDoctorAccess((prev) => grantAccess(prev, new Date()));
    showToast(`Granted 7-day consultation access to ${doctorAccess.doctorName}.`);
  };

  const handleShareWithDoctor = (report: LabReport) => {
    const result = shareReport(doctorAccess, report.title, new Date());
    if (!result.ok) {
      // Shown inside the dialog: a toast would sit underneath the modal's top layer.
      setShareNotice('Sharing is stopped. Give Dr. Rao access before sharing a report.');
      return;
    }
    setDoctorAccess(result.access);
    showToast(`Shared “${report.title}” with ${doctorAccess.doctorName}.`);
    setSelectedReportDetail(null);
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
  const labCount = new Set(sealed.map((r) => r.labName)).size;
  const unverified = reports.length - sealed.length;
  const trend = trendSummary(HBA1C_TRAJECTORY.map((p) => p.value));
  const first = HBA1C_TRAJECTORY[0];
  const latest = HBA1C_TRAJECTORY[HBA1C_TRAJECTORY.length - 1];
  const latestSealed = reports.some((r) => r.verifiedAuthentic && r.date === latest?.date);

  const headline: Record<DashboardTab, { title: string; line: string }> = {
    overview: {
      title: 'Asha’s lab record',
      line: `${sealed.length} sealed reports from ${labCount} labs, ${first?.displayDate} to ${latest?.displayDate}.`,
    },
    reports: {
      title: 'Reports',
      line: `${sealed.length} sealed${unverified ? `, ${unverified} waiting for the lab’s signature` : ''}. Search by test, lab or title.`,
    },
    doctor: {
      title: 'Doctor access',
      line: doctorAccess.active
        ? `${doctorAccess.doctorName} can open your reports for ${doctorAccess.daysRemaining} more days.`
        : 'No doctor can open your reports right now.',
    },
  };
  const { title, line } = headline[currentTab];

  return (
    <>
      <a href="#main" className="mk-skip">
        Skip to content
      </a>

      <Header currentTab={currentTab} onSelectTab={selectTab} reportCount={reports.length}>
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

          {currentTab === 'overview' && latest && trend && (
            <figure
              aria-label={`Latest HbA1c ${latest.value} percent from ${latest.lab}, ${trend.delta < 0 ? 'down' : 'up'} ${Math.abs(trend.delta)} points since ${first.displayDate}`}
              className={`col-span-12 w-full max-w-[21rem] justify-self-start rounded-[3px] bg-paper px-6 pb-5 pt-5 text-ink shadow-[0_44px_80px_-36px_rgb(0_0_0/0.85)] sm:justify-self-end lg:col-span-5 ${enter ? 'mk-fade-up' : ''}`}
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
              {latestSealed && (
                <figcaption className="mt-4 flex items-center gap-2.5 border-t border-dashed border-ink-950/25 pt-4 text-verdigris-deep">
                  <SealMark size={26} delay={enter ? 1250 : 0} animate={enter} />
                  <span className="text-[0.875rem] font-medium">Sealed by the lab on {formatDay(latest.date)}</span>
                </figcaption>
              )}
            </figure>
          )}
        </div>
      </Header>

      <main id="main" key={currentTab} className="mc-swap">
        {currentTab === 'overview' && (
          <>
            <div className="mk-paper-grain bg-paper">
              <div className="mk-container py-14 lg:py-20">
                <HeroTrajectory points={HBA1C_TRAJECTORY} />
              </div>
            </div>
            <div className="mk-paper-grain bg-paper-2">
              <div className="mk-container grid grid-cols-12 gap-x-6 gap-y-14 py-14 lg:py-20">
                <div className="col-span-12 lg:col-span-7">
                  <ReportList reports={reports} freshId={freshId} onSelectReport={openReport} />
                </div>
                <div className="col-span-12 space-y-12 lg:col-span-4 lg:col-start-9">
                  <ReportDropzone onReportAdded={handleReportAdded} />
                  <SharingStrip access={doctorAccess} onManage={() => selectTab('doctor')} />
                </div>
              </div>
            </div>
          </>
        )}

        {currentTab === 'reports' && (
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
                      className="absolute right-1 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-[3px] text-muted transition hover:text-ink active:scale-[0.97]"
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
                />
              </div>
              <div className="col-span-12 lg:col-span-4 lg:col-start-9">
                <ReportDropzone onReportAdded={handleReportAdded} />
              </div>
            </div>
          </div>
        )}

        {currentTab === 'doctor' && (
          <div className="mk-paper-grain bg-paper">
            <div className="mk-container max-w-[56rem] py-14 lg:py-20">
              <DoctorAccessCard access={doctorAccess} onRevokeAccess={handleRevokeDoctorAccess} onGrantAccess={handleGrantDoctorAccess} />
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
        onManageConsent={() => {
          setSelectedReportDetail(null);
          selectTab('doctor');
        }}
      />

      <ReceiptDrawer receipt={selectedReceipt} isOpen={!!selectedReceipt} onClose={() => setSelectedReceipt(null)} />

      <Toast message={toast} onDismiss={() => setToast(null)} />

      <footer className="mk-on-dark bg-ink-950 text-mist">
        <div className="mk-container mk-caption flex flex-col gap-2 py-8 sm:flex-row sm:items-center sm:justify-between">
          <p>MediChain prototype with synthetic patient data and the Polygon Amoy test network.</p>
          <p>
            Photograph via{' '}
            <a href="https://unsplash.com/license" className="underline decoration-mist/50 underline-offset-4 hover:text-paper" rel="noopener noreferrer" target="_blank">
              Unsplash
            </a>
          </p>
        </div>
      </footer>
    </>
  );
}
