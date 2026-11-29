import { afterEach, describe, expect, it, vi } from 'vitest';
import { setStoredToken } from './auth';
import {
  DEMO_DOCTOR,
  errorMessage,
  lookupDoctor,
  isShared,
  toSheet,
  type ApiSummary,
  LAB_UNKNOWN,
  rangeText,
  toAuditLog,
  toDoctorAccess,
  toLabReport,
  toTrajectory,
  type ApiConsent,
  type ApiDocument,
  type ApiEvent,
  type ApiExtraction,
  type ApiObservation,
  type ApiVerification,
} from './api';

const doc = (over: Partial<ApiDocument> = {}): ApiDocument => ({
  id: 'd1',
  title: 'Diabetes panel, September',
  doc_date: '2026-09-04',
  status: 'registered',
  created_at: '2026-11-20T10:00:00Z',
  ...over,
});
const obs = (over: Partial<ApiObservation> = {}): ApiObservation => ({
  id: 'o1',
  analyte_code: 'hba1c',
  name: 'HbA1c',
  value_num: 7.4,
  value_text: null,
  unit: '%',
  ref_text: null,
  ref_low: null,
  ref_high: 5.7,
  flag: 'high',
  status: 'confirmed',
  source_page: 1,
  needs_review: false,
  review_reason: null,
  expected_unit: '%',
  user_corrected: false,
  ...over,
});
const extraction = (observations: ApiObservation[], extraction_status = 'proposed'): ApiExtraction => ({ extraction_status, observations });
const verification: ApiVerification = {
  sha256: 'ab'.repeat(32),
  salt: 'cd'.repeat(32),
  commitment: '0x' + 'ef'.repeat(32),
  registration: { network: 'local-evm', contract: '0xC0ffee', tx_hash: '0x' + '12'.repeat(32), block: 3, block_time: '2026-11-20T10:00:05Z' },
};

describe('rangeText', () => {
  it('prints ranges the way labs do', () => {
    expect(rangeText(70, 99)).toBe('70 – 99');
    expect(rangeText(null, 5.7)).toBe('< 5.7');
    expect(rangeText(60, null)).toBe('> 60');
    expect(rangeText(null, null)).toBe('');
  });
});

describe('toLabReport', () => {
  it('shows confirmed values with the lab flag and a receipt once sealed', () => {
    const egfr = obs({ id: 'o2', analyte_code: 'egfr', name: 'eGFR', value_num: 78, unit: 'mL/min/1.73m2', ref_low: 60, ref_high: null, flag: 'normal' });
    const report = toLabReport(doc(), extraction([obs(), egfr]), verification);
    expect(report).toMatchObject({ id: 'd1', date: '2026-09-04', displayDate: '4 Sep 2026', labName: LAB_UNKNOWN, verifiedAuthentic: true });
    expect(report.keyBiomarkers[0]).toEqual({ id: 'o1', sourcePage: 1, name: 'HbA1c', value: '7.4', unit: '%', referenceRange: '< 5.7', status: 'High' });
    expect(report.keyBiomarkers[1].status).toBe('Normal');
    expect(report.summary).toBe('1 of 2 values is outside the lab’s range.');
    expect(report.receipt).toMatchObject({ fileHashSha256: '0x' + 'ab'.repeat(32), saltHex: '0x' + 'cd'.repeat(32), blockNumber: 3, networkName: 'Local test chain' });
  });

  it('keeps unconfirmed values out and says what is waiting (AI rule R3)', () => {
    const waiting = toLabReport(doc({ status: 'uploaded' }), extraction([obs({ status: 'proposed', needs_review: true })]));
    expect(waiting.verifiedAuthentic).toBe(false);
    expect(waiting.keyBiomarkers).toEqual([]);
    expect(waiting.receipt).toBeUndefined();
    expect(waiting.summary).toBe('1 value needs checking before you confirm this report.');

    const scan = toLabReport(doc({ status: 'uploaded', doc_date: null, created_at: '2026-11-20T19:00:00Z' }), extraction([], 'manual'));
    expect(scan.displayDate).toBe('21 Nov 2026'); // already the 21st in India
    expect(scan.summary).toBe('No values could be read from this file yet.');
  });

  it('lists every read value for review until the report is sealed', () => {
    const misread = obs({ id: 'o9', value_num: 71, status: 'proposed', needs_review: true, review_reason: 'Not a plausible value for this test; check the decimal point', expected_unit: '%', user_corrected: false });
    const waiting = toLabReport(doc({ status: 'uploaded' }), extraction([misread]));
    expect(waiting.review).toEqual([
      { id: 'o9', name: 'HbA1c', value: '71', unit: '%', expectedUnit: '%', referenceRange: '< 5.7', needsReview: true, reason: 'Not a plausible value for this test; check the decimal point', corrected: false },
    ]);
    expect(toLabReport(doc(), extraction([obs()]), verification).review).toBeUndefined(); // sealed: nothing to review
  });

  it('shows the value and range as the report printed them', () => {
    const report = toLabReport(doc(), extraction([obs({ value_num: 7, value_text: '7.0', ref_text: '4.0 - 5.6', ref_low: 4, ref_high: 5.6 })]), verification);
    expect(report.keyBiomarkers[0]).toMatchObject({ value: '7.0', referenceRange: '4.0 – 5.6' }); // not "7" and "4 – 5.6"
  });

  it('never invents a flag the lab did not print', () => {
    const report = toLabReport(doc(), extraction([obs({ ref_high: null, flag: null })]), verification);
    expect(report.keyBiomarkers[0]).toMatchObject({ referenceRange: '', status: 'Not flagged' });
    expect(report.summary).toBe('1 value, none outside the lab’s range.');
  });
});

describe('toTrajectory', () => {
  it('turns the HbA1c series into chart points labelled by report', () => {
    const titles = new Map([['d1', 'Diabetes panel, March']]);
    const points = toTrajectory({ unit: '%', points: [{ document_id: 'd1', observed_at: '2026-03-12T00:00:00Z', value_num: 8.1, flag: 'high' }] }, titles);
    expect(points).toEqual([{ date: '2026-03-12', displayDate: 'Mar 2026', value: 8.1, unit: '%', lab: 'Diabetes panel, March', status: 'high' }]);
  });
});

const consent = (over: Partial<ApiConsent> = {}): ApiConsent => ({
  id: 'c1',
  grantee_id: 'doc-1',
  grantee_name: 'Dr. Meera Rao (demo)',
  all_documents: true,
  document_ids: [],
  expires_at: '2026-11-27T12:00:00Z',
  status: 'active',
  ...over,
});

describe('toDoctorAccess', () => {
  const now = new Date('2026-11-20T12:00:00Z');

  it('reads the active consent', () => {
    const access = toDoctorAccess([consent()], [], new Map(), 'pat-1', now);
    expect(access).toMatchObject({ doctorName: 'Dr. Meera Rao (demo)', active: true, daysRemaining: 7, expiresAt: '2026-11-27T12:00:00Z' });
  });

  it('keeps the length of the grant that ends last, so the access bar can drain against it', () => {
    const month = consent({ id: 'c2', starts_at: '2026-11-15T12:00:00Z', expires_at: '2026-12-15T12:00:00Z' });
    const week = consent({ starts_at: '2026-11-20T12:00:00Z' });
    expect(toDoctorAccess([week, month], [], new Map(), 'pat-1', now)).toMatchObject({ daysRemaining: 25, grantDays: 30 });
    expect(toDoctorAccess([consent()], [], new Map(), 'pat-1', now).grantDays).toBeUndefined();
  });

  it('falls back to the last doctor, or the demo doctor, when nothing is active', () => {
    expect(toDoctorAccess([consent({ status: 'revoked' })], [], new Map(), 'pat-1', now)).toMatchObject({ doctorName: 'Dr. Meera Rao (demo)', active: false });
    expect(toDoctorAccess([], [], new Map(), 'pat-1', now)).toMatchObject({ doctorName: DEMO_DOCTOR.name, active: false });
  });
});

describe('toAuditLog', () => {
  const ev = (over: Partial<ApiEvent>): ApiEvent => ({ ts: '2026-11-20T10:00:00Z', action: 'view', actor_id: 'pat-1', actor_name: 'Asha', actor_role: 'patient', document_id: null, ...over });

  it("shows other people's reads and the patient's own changes, not the patient's own reads", () => {
    const titles = new Map([['d1', 'Diabetes panel, September']]);
    const log = toAuditLog(
      [
        ev({ action: 'view_summary', actor_id: 'doc-1', actor_name: 'Dr. Meera Rao (demo)', actor_role: 'doctor' }),
        ev({ action: 'view', document_id: 'd1' }),
        ev({ action: 'confirm', document_id: 'd1' }),
      ],
      titles,
      'pat-1'
    );
    expect(log.map((e) => [e.actor, e.action])).toEqual([
      ['Dr. Meera Rao (demo)', 'Opened your summary'],
      ['Asha', 'Confirmed and sealed “Diabetes panel, September”'],
    ]);
  });
});

describe('toSheet', () => {
  const point = (over: Record<string, unknown>) => ({ observation_id: 'o', document_id: 'd2', observed_at: '2026-09-04T00:00:00Z', value_num: 7.4, value_text: null, ref_text: null, user_corrected: false, ref_low: null, ref_high: 7, flag: 'high', source_page: 1, ...over });
  const summary: ApiSummary = {
    patient_id: 'pat-1',
    full_name: 'Asha Sharma (demo)',
    access_until: '2026-11-28T12:00:00Z',
    tests: [
      { analyte_code: 'hba1c', name: 'HbA1c', unit: '%', latest: point({ user_corrected: true }), previous: point({ document_id: 'd1', observed_at: '2026-03-12T00:00:00Z', value_num: 8.1, source_page: 2 }), delta: -0.7, direction: 'down', values_count: 2 },
      { analyte_code: 'hdl', name: 'HDL cholesterol', unit: 'mg/dL', latest: point({ value_num: 44, ref_low: 40, ref_high: null, flag: 'normal' }), previous: null, delta: null, direction: null, values_count: 1 },
    ],
  };
  const titles = new Map([['d1', 'Diabetes panel, March'], ['d2', 'Diabetes panel, September']]);

  it('gives each test its latest value, flag, previous value and change, each with its source', () => {
    const [hba1c, hdl] = toSheet(summary, titles);
    expect(hba1c).toEqual({
      code: 'hba1c',
      name: 'HbA1c',
      unit: '%',
      count: 2,
      latest: { value: '7.4', status: 'High', referenceRange: '< 7', date: '4 Sep 2026', corrected: true, source: { documentId: 'd2', title: 'Diabetes panel, September', page: 1 } },
      previous: { value: '8.1', status: 'High', referenceRange: '< 7', date: '12 Mar 2026', corrected: false, source: { documentId: 'd1', title: 'Diabetes panel, March', page: 2 } },
      change: '−0.7 %',
    });
    expect(hdl.previous).toBeNull();
    expect(hdl.change).toBeNull();
  });

  it('writes rises with a plus sign and no change as zero', () => {
    const rows = toSheet({ ...summary, tests: [{ ...summary.tests[0], delta: 0.2, direction: 'up' }, { ...summary.tests[0], delta: 0, direction: 'same' }] }, titles);
    expect(rows.map((r) => r.change)).toEqual(['+0.2 %', '0 %']);
  });
});

describe('isShared', () => {
  const c = (over: Partial<ApiConsent>) => consent({ all_documents: false, document_ids: [], ...over });

  it('is true only for an active consent that covers the report', () => {
    expect(isShared([c({ all_documents: true })], 'd1')).toBe(true);
    expect(isShared([c({ document_ids: ['d1'] })], 'd1')).toBe(true);
    expect(isShared([c({ document_ids: ['d2'] })], 'd1')).toBe(false);
    expect(isShared([c({ all_documents: true, status: 'revoked' }), c({ document_ids: ['d1'], status: 'expired' })], 'd1')).toBe(false);
  });
});

describe('errorMessage', () => {
  it('turns every browser network failure into one plain sentence', () => {
    for (const raw of ['Failed to fetch', 'NetworkError when attempting to fetch resource.', 'Load failed']) {
      expect(errorMessage(new Error(raw))).toMatch(/^Couldn’t reach the MediChain API/);
    }
    expect(errorMessage(new Error('That share code has expired.'))).toBe('That share code has expired.');
  });
});

describe('API calls', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('explains a missing route instead of showing "Not Found"', async () => {
    setStoredToken('patient', 't');
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ error: { message: 'Not Found' } }), { status: 404 })));
    await expect(lookupDoctor('DR-1')).rejects.toThrow(/older version/);
  });

  it('keeps a specific 404 message from the API', async () => {
    setStoredToken('patient', 't');
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ error: { message: 'No doctor has that share code.' } }), { status: 404 })));
    await expect(lookupDoctor('DR-1')).rejects.toThrow('No doctor has that share code.');
  });
});
