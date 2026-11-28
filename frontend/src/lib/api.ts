import type { AccessAnomaly, AccessNotificationItem, AuditEntry, BiomarkerPoint, CryptographicReceipt, DoctorAccess, ForensicSignal, LabReport, LabResultItem, ReviewItem, TrustState } from '../types';
import { clearStoredToken, consumeMagicLinkHash, getStoredToken, setStoredToken, type AuthRole } from './auth';
import { formatDay, formatStamp } from './consent';
import { sha256Hex } from './sha256';

/**
 * The MediChain API client and the mapping from its JSON to the dashboard's view types.
 * API mode is the default for /dashboard and /doctor. Every number shown comes from the API
 * unchanged (AI rule R1).
 */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '');
export const LAB_UNKNOWN = 'Lab not recorded';
// Demo doctor fallback used only when no consent exists yet.
export const DEMO_DOCTOR = { id: '00000000-0000-4000-8000-0000000d0c01', name: 'Dr. Meera Rao (demo)' };

const DAY_MS = 86_400_000;
const NETWORKS: Record<string, string> = { 'polygon-amoy': 'Polygon Amoy testnet', 'local-evm': 'Local test chain' };

// API shapes: only the fields the dashboard reads.
export interface ApiDocument {
  id: string;
  title: string;
  category?: string;
  doc_date: string | null;
  status: string;
  issuer_inst_id?: string | null;
  issuer_name?: string | null;
  issuer_verified?: boolean;
  issuer_address?: string | null;
  issued_at?: string | null;
  forensic_signals?: ForensicSignal[];
  trust_state?: TrustState;
  created_at: string;
}
export interface ApiInstitution {
  id: string;
  kind: string;
  name: string;
  accreditation: string | null;
  signing_address: string | null;
  verified_at: string | null;
}
export interface ApiObservation {
  id: string;
  analyte_code: string;
  name: string;
  value_num: number;
  value_text: string | null;
  unit: string;
  ref_text: string | null;
  ref_low: number | null;
  ref_high: number | null;
  flag: string | null;
  status: string;
  source_page: number;
  needs_review: boolean;
  review_reason: string | null;
  expected_unit: string;
  user_corrected: boolean;
}
export interface ApiExtraction {
  extraction_status: string;
  observations: ApiObservation[];
}
export interface ApiVerification {
  sha256: string;
  salt: string;
  commitment: string;
  issuer_verified?: boolean;
  issuer_name?: string | null;
  issuer_address?: string | null;
  issued_at?: string | null;
  registration: { network: string; contract: string; tx_hash: string | null; block: number | null; block_time: string } | null;
}
export interface ApiSeries {
  unit: string;
  points: { document_id: string; observed_at: string; value_num: number; flag: string | null }[];
  personal_baseline?: ApiPersonalBaseline | null;
}
export interface ApiPersonalBaseline {
  count: number;
  median: number;
  spread: number;
  band_low: number;
  band_high: number;
  outside_usual_band: boolean;
}
export interface ApiSignificance {
  analyte: string;
  pct_change: number;
  verdict: 'exceeds_rcv_up' | 'exceeds_rcv_down' | 'within_rcv';
  comparability: { same_unit: boolean | null; same_lab: boolean | null };
  text: string;
  rcv: { method: string; z: number; up: number; down: number; cv_a: number; cv_i: number; cv_i_source: string };
  personal_baseline?: ApiPersonalBaseline | null;
}
export interface ApiConsent {
  id: string;
  grantee_id: string | null;
  grantee_phone?: string | null;
  grantee_name: string | null;
  all_documents: boolean;
  document_ids: string[];
  expires_at: string;
  status: string;
}
export interface ApiEvent {
  ts: string;
  action: string;
  actor_id: string;
  actor_name: string | null;
  actor_display?: string | null;
  actor_role: string | null;
  document_id: string | null;
  on_behalf_of?: string | null;
}
export interface ApiCareRelationship {
  id: string;
  patient_id: string;
  patient_name: string | null;
  caregiver_id: string | null;
  caregiver_name: string | null;
  caregiver_phone: string | null;
  scope: 'view' | 'manage';
  status: 'pending' | 'active' | 'revoked';
  has_login: boolean;
  accepted_at: string | null;
  revoked_at: string | null;
}
export interface ApiCareSummary {
  as_patient: ApiCareRelationship[];
  as_caregiver: ApiCareRelationship[];
  incoming_invites: ApiCareRelationship[];
}
export interface ApiPatientProfile {
  user_id: string;
  full_name: string | null;
  phone: string | null;
  date_of_birth: string | null;
  sex_at_birth: string | null;
  preferred_language: 'en' | 'hi';
  abha_number: string | null;
  tracked_conditions: string[];
  onboarding_complete: boolean;
}

export function rangeText(low: number | null, high: number | null): string {
  if (low !== null && high !== null) return `${low} – ${high}`;
  if (high !== null) return `< ${high}`;
  if (low !== null) return `> ${low}`;
  return '';
}

/** The value and range as the report printed them ("7.0", "70 – 99"), else rebuilt from the numbers. */
const printed = (p: { value_num: number; value_text: string | null; ref_text: string | null; ref_low: number | null; ref_high: number | null }) => ({
  value: p.value_text ?? String(p.value_num),
  referenceRange: p.ref_text ? p.ref_text.replace(/\s-\s/, ' – ') : rangeText(p.ref_low, p.ref_high),
});

const STATUS: Record<string, LabResultItem['status']> = { high: 'High', low: 'Low', normal: 'Normal' };
export const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`;

/** A failed API call as one sentence for the screen. */
export const errorMessage = (e: unknown) =>
  e instanceof TypeError
    ? `Couldn’t reach the MediChain API at ${API_URL}. Start the backend, then reload this page.`
    : e instanceof Error
      ? e.message
      : 'Something went wrong.';

/** Whether an active consent already lets the doctor open this report. */
export const isShared = (consents: ApiConsent[], reportId: string) =>
  consents.some((c) => c.status === 'active' && (c.all_documents || c.document_ids.includes(reportId)));

function toResult(o: ApiObservation): LabResultItem {
  return {
    id: o.id,
    sourcePage: o.source_page,
    name: o.name,
    ...printed(o),
    unit: o.unit,
    status: (o.flag && STATUS[o.flag]) || 'Not flagged', // no printed range: no flag invented
  };
}

function toReviewItem(o: ApiObservation): ReviewItem {
  return {
    id: o.id,
    name: o.name,
    ...printed(o),
    unit: o.unit,
    expectedUnit: o.expected_unit,
    needsReview: o.needs_review,
    reason: o.review_reason,
    corrected: o.user_corrected,
  };
}

function summaryOf(sealed: boolean, ext: ApiExtraction, confirmed: ApiObservation[]): string {
  if (confirmed.length) {
    const out = confirmed.filter((o) => o.flag === 'high' || o.flag === 'low').length;
    return out
      ? `${out} of ${plural(confirmed.length, 'value')} ${out === 1 ? 'is' : 'are'} outside the lab’s range.`
      : `${plural(confirmed.length, 'value')}, none outside the lab’s range.`;
  }
  if (sealed) return 'Sealed. No values were read from this file.';
  const needs = ext.observations.filter((o) => o.needs_review).length;
  if (needs) return `${plural(needs, 'value')} ${needs === 1 ? 'needs' : 'need'} checking before you confirm this report.`;
  if (ext.observations.length) return `${plural(ext.observations.length, 'value')} read from the report, waiting for you to confirm them.`;
  return 'No values could be read from this file yet.';
}

function toReceipt(id: string, v: ApiVerification): CryptographicReceipt | undefined {
  const reg = v.registration;
  if (!reg) return undefined;
  return {
    reportId: id,
    fileHashSha256: `0x${v.sha256}`,
    saltHex: `0x${v.salt}`,
    saltedCommitmentKeccak256: v.commitment,
    smartContractAddress: reg.contract,
    transactionHash: reg.tx_hash ?? '',
    blockNumber: reg.block ?? 0,
    blockTimestamp: formatStamp(new Date(reg.block_time)),
    labSignerAddress: v.issuer_address ?? '',
    networkName: NETWORKS[reg.network] ?? reg.network,
    verifiedInBrowser: false,
  };
}

export function toLabReport(doc: ApiDocument, ext: ApiExtraction, verification?: ApiVerification): LabReport {
  const date = doc.doc_date ?? doc.created_at; // an upload without a report date: when it was added, in India time
  const sealed = doc.status === 'registered';
  const confirmed = ext.observations.filter((o) => o.status === 'confirmed'); // AI rule R3; the API sends them in catalogue order
  const trustState: TrustState =
    doc.trust_state ??
    (doc.issuer_verified
      ? 'lab_signed'
      : doc.forensic_signals?.length
        ? 'signs_of_editing'
        : sealed
          ? 'unchanged_since_upload'
          : 'pending');
  return {
    id: doc.id,
    title: doc.title,
    category: doc.category,
    date,
    displayDate: formatDay(date),
    labName: doc.issuer_name ?? LAB_UNKNOWN,
    summary: summaryOf(sealed, ext, confirmed),
    keyBiomarkers: confirmed.map(toResult),
    verifiedAuthentic: sealed,
    trustState,
    forensicSignals: doc.forensic_signals,
    receipt: sealed && verification ? toReceipt(doc.id, verification) : undefined,
    review: sealed ? undefined : ext.observations.map(toReviewItem),
  };
}

export function toTrajectory(series: ApiSeries, titles: Map<string, string>, labs?: Map<string, string>): BiomarkerPoint[] {
  return series.points.map((p) => {
    const date = p.observed_at.slice(0, 10);
    return {
      date,
      displayDate: formatDay(date).split(' ').slice(1).join(' '),
      value: p.value_num,
      unit: series.unit,
      lab: labs?.get(p.document_id) ?? titles.get(p.document_id) ?? LAB_UNKNOWN,
      status: p.flag === 'high' ? 'high' : p.flag === 'low' ? 'review' : 'normal',
    };
  });
}

// The patient's own reads are logged too, but the card shows who else looked and what changed.
const OWN_READS = new Set(['list', 'view', 'download', 'view_extraction', 'verify', 'view_series', 'compare', 'view_significance', 'assistant_query']);
const ACTIONS: Record<string, (title?: string) => string> = {
  upload: (t) => (t ? `Added “${t}”` : 'Added a report'),
  delete: (t) => (t ? `Removed “${t}”` : 'Removed a report'),
  confirm: (t) => (t ? `Confirmed and sealed “${t}”` : 'Confirmed and sealed a report'),
  doctor_instruction: () => 'Sent doctor review & instructions',
  consent_grant: () => 'Granted access',
  consent_revoke: () => 'Stopped access',
  correct_observation: (t) => (t ? `Corrected a value in “${t}”` : 'Corrected a value'),
  list: () => 'Listed your reports',
  view: (t) => (t ? `Opened “${t}”` : 'Opened a report'),
  download: (t) => (t ? `Downloaded the file of “${t}”` : 'Downloaded a report file'),
  view_extraction: (t) => (t ? `Read the values in “${t}”` : 'Read a report’s values'),
  verify: (t) => (t ? `Checked the seal of “${t}”` : 'Checked a report’s seal'),
  view_series: () => 'Looked at a test over time',
  compare: (t) => (t ? `Compared “${t}” with another report` : 'Compared two reports'),
  view_significance: () => 'Checked whether a change is significant',
  view_summary: () => 'Opened your summary',
};

export function toAuditLog(events: ApiEvent[], titles: Map<string, string>, patientId: string, limit = 12): AuditEntry[] {
  return events
    .filter((e) => !(e.actor_id === patientId && OWN_READS.has(e.action)))
    .slice(0, limit)
    .map((e, i) => ({
      id: `${e.ts}-${i}`,
      timestamp: formatStamp(new Date(e.ts)),
      action: (ACTIONS[e.action] ?? (() => e.action))(e.document_id ? titles.get(e.document_id) : undefined),
      actor: e.actor_display ?? (e.on_behalf_of ? `${e.actor_name ?? 'Caregiver'}, on your behalf` : e.actor_name ?? (e.actor_role === 'doctor' ? 'A doctor' : 'Someone')),
    }));
}

export function toDoctorAccess(
  consents: ApiConsent[],
  events: ApiEvent[],
  titles: Map<string, string>,
  patientId: string,
  now: Date,
  extras?: {
    chain_intact?: boolean;
    anchor_intact?: boolean | null;
    notifications?: { id: string; channel: string; message: string; sent_at: string }[];
    anomalies?: AccessAnomaly[];
  }
): DoctorAccess {
  const active = consents.filter((c) => c.status === 'active');
  const shown = active[0] ?? consents[0];
  const expiresAt = active.length ? active.map((c) => c.expires_at).sort().at(-1)! : null;
  const notifications: AccessNotificationItem[] | undefined = extras?.notifications?.map((n) => ({
    id: n.id,
    channel: n.channel,
    message: n.message,
    sentAt: formatStamp(new Date(n.sent_at)),
  }));
  return {
    doctorName: shown?.grantee_name ?? DEMO_DOCTOR.name,
    title: 'Consulting doctor',
    institution: '',
    specialty: '',
    expiresAt,
    daysRemaining: expiresAt ? Math.max(0, Math.ceil((new Date(expiresAt).getTime() - now.getTime()) / DAY_MS)) : 0,
    active: active.length > 0,
    auditLog: toAuditLog(events, titles, patientId),
    ...(extras?.chain_intact !== undefined ? { chainIntact: extras.chain_intact } : {}),
    ...(extras?.anchor_intact !== undefined ? { anchorIntact: extras.anchor_intact } : {}),
    ...(notifications ? { notifications } : {}),
    ...(extras?.anomalies ? { anomalies: extras.anomalies } : {}),
  };
}

// ---- Doctor view ----

interface ApiPoint {
  document_id: string;
  observed_at: string;
  value_num: number;
  value_text: string | null;
  ref_text: string | null;
  user_corrected: boolean;
  ref_low: number | null;
  ref_high: number | null;
  flag: string | null;
  source_page: number;
  bbox?: number[] | null;
}
export interface ApiSummary {
  patient_id: string;
  full_name: string | null;
  access_until: string;
  last_visit_at?: string | null;
  new_since_last_visit?: number;
  tests: {
    analyte_code: string;
    name: string;
    unit: string;
    latest: ApiPoint;
    previous: ApiPoint | null;
    delta: number | null;
    direction: string | null;
    values_count: number;
    since_last_visit?: boolean;
    significance_text?: string | null;
    same_lab?: boolean | null;
  }[];
}

export interface SheetSource {
  documentId: string;
  title: string;
  page: number;
  labName?: string;
  bbox?: number[] | null;
}
export interface SheetValue {
  value: string;
  status: LabResultItem['status'];
  referenceRange: string;
  date: string;
  /** The patient changed this value from what the cited page shows. */
  corrected: boolean;
  source: SheetSource;
}
export interface SheetRow {
  code: string;
  name: string;
  unit: string;
  count: number;
  latest: SheetValue;
  previous: SheetValue | null;
  /** latest − previous, signed, with the unit; null with one result. */
  change: string | null;
  sinceLastVisit?: boolean;
  significanceText?: string | null;
  significance?: ApiSignificance | null;
}

/** The doctor's one-page sheet: every value cites its report and page (AI rule R2). */
export function toSheet(summary: ApiSummary, titles: Map<string, string>, labs?: Map<string, string>): SheetRow[] {
  const value = (p: ApiPoint): SheetValue => ({
    ...printed(p),
    status: (p.flag && STATUS[p.flag]) || 'Not flagged',
    date: formatDay(p.observed_at),
    corrected: p.user_corrected,
    source: {
      documentId: p.document_id,
      title: titles.get(p.document_id) ?? 'A shared report',
      page: p.source_page,
      ...(labs?.get(p.document_id) ? { labName: labs.get(p.document_id) } : {}),
      ...(p.bbox ? { bbox: p.bbox } : {}),
    },
  });
  return summary.tests.map((t) => ({
    code: t.analyte_code,
    name: t.name,
    unit: t.unit,
    count: t.values_count,
    latest: value(t.latest),
    previous: t.previous ? value(t.previous) : null,
    change: t.delta === null ? null : `${t.delta > 0 ? '+' : t.delta < 0 ? '−' : ''}${Math.abs(t.delta)} ${t.unit}`,
    ...(t.since_last_visit !== undefined ? { sinceLastVisit: t.since_last_visit } : {}),
    ...(t.significance_text ? { significanceText: t.significance_text } : {}),
  }));
}

// ---- Network ----

export type Role = AuthRole;

export class AuthRequiredError extends Error {
  constructor() {
    super('Please sign in to continue.');
    this.name = 'AuthRequiredError';
  }
}

async function errorText(r: Response): Promise<string> {
  try {
    return (await r.json()).error?.message ?? `Request failed (${r.status})`;
  } catch {
    return `Request failed (${r.status})`;
  }
}

/** Demo-only token exchange; enabled on the backend only when DEV_LOGIN=true. */
export async function devSignIn(as: Role): Promise<string> {
  const r = await fetch(`${API_URL}/dev/token`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ as }) });
  if (!r.ok) throw new Error(r.status === 404 ? 'Demo sign-in is disabled on this server.' : await errorText(r));
  const token = (await r.json()).access_token as string;
  setStoredToken(as, token);
  return token;
}

function requireToken(as: Role): string {
  const token = getStoredToken(as) ?? consumeMagicLinkHash(as);
  if (!token) throw new AuthRequiredError();
  return token;
}

async function call<T>(path: string, init: RequestInit = {}, as: Role = 'patient'): Promise<T> {
  const t = requireToken(as);
  const r = await fetch(`${API_URL}${path}`, { ...init, headers: { ...init.headers, Authorization: `Bearer ${t}` } });
  if (r.status === 401) {
    clearStoredToken(as);
    throw new AuthRequiredError();
  }
  if (!r.ok) throw new Error(await errorText(r));
  return (r.status === 204 ? undefined : await r.json()) as T;
}

export function exchangeSession(as: Role = 'patient'): Promise<{ id: string; role: string; email: string | null; full_name: string | null; phone: string | null }> {
  return call('/auth/session/exchange', { method: 'POST' }, as);
}

const json = (body: unknown): RequestInit => ({ headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export interface ApiDoctorInstruction {
  id: string;
  patient_id: string;
  doctor_id: string;
  doctor_name: string | null;
  message: string | null;
  has_audio: boolean;
  audio_content_type: string | null;
  audio_duration_sec: number | null;
  created_at: string;
}

export interface LiveRecord {
  patientId: string;
  name: string;
  firstName: string;
  profile: ApiPatientProfile;
  reports: LabReport[];
  trajectory: BiomarkerPoint[];
  significance: ApiSignificance | null;
  consents: ApiConsent[];
  access: DoctorAccess;
  instructions: ApiDoctorInstruction[];
}

export async function fetchSignificance(
  analyte: string,
  patientId?: string | null,
  as: Role = 'patient'
): Promise<ApiSignificance | null> {
  const qp = new URLSearchParams({ analyte });
  if (patientId) qp.set('patient_id', patientId);
  try {
    return await call<ApiSignificance>(`/analytics/significance?${qp.toString()}`, {}, as);
  } catch {
    return null;
  }
}

export async function loadRecord(now = new Date(), patientId?: string | null): Promise<LiveRecord> {
  const qp = patientId ? `?patient_id=${encodeURIComponent(patientId)}` : '';
  const me = await call<{ id: string; full_name: string | null }>('/me');
  const profile = await call<ApiPatientProfile>(`/me/profile${qp}`);
  const docs = await call<ApiDocument[]>(`/documents${qp}`);
  const reports = await Promise.all(
    docs.map(async (d) =>
      toLabReport(
        d,
        await call<ApiExtraction>(`/documents/${d.id}/extraction`),
        d.status === 'registered' ? await call<ApiVerification>(`/documents/${d.id}/verification`) : undefined
      )
    )
  );
  reports.sort((a, b) => b.date.localeCompare(a.date)); // newest report first, as the mock list reads
  const titles = new Map(docs.map((d) => [d.id, d.title]));
  const labs = new Map(docs.flatMap((d) => (d.issuer_name ? [[d.id, d.issuer_name] as const] : [])));
  const series = await call<ApiSeries>(`/analytics/series?analyte=hba1c${patientId ? `&patient_id=${encodeURIComponent(patientId)}` : ''}`);
  const significance = series.points.length >= 2 ? await fetchSignificance('hba1c', patientId, 'patient') : null;
  const consents = await call<ApiConsent[]>('/consents');
  const instructions = await fetchPatientInstructions(patientId).catch(() => [] as ApiDoctorInstruction[]);
  const log = await call<{
    chain_intact: boolean;
    anchor_intact: boolean | null;
    notifications: { id: string; channel: string; message: string; sent_at: string }[];
    anomalies: AccessAnomaly[];
    events: ApiEvent[];
  }>(`/access-log?limit=50${patientId ? `&patient_id=${encodeURIComponent(patientId)}` : ''}`); // last, so it includes the reads above
  return {
    patientId: profile.user_id,
    name: profile.full_name ?? me.full_name ?? '',
    firstName: (profile.full_name ?? me.full_name)?.split(' ')[0] ?? '',
    profile,
    reports,
    trajectory: toTrajectory(series, titles, labs),
    significance,
    consents,
    access: toDoctorAccess(consents, log.events, titles, profile.user_id, now, log),
    instructions,
  };
}

export function loadInstitutions(kind: 'lab' | 'clinic' | 'hospital' = 'lab'): Promise<ApiInstitution[]> {
  return call<ApiInstitution[]>(`/institutions?kind=${kind}`);
}

export function loadCareSummary(): Promise<ApiCareSummary> {
  return call<ApiCareSummary>('/care/relationships');
}

export function inviteCaregiver(caregiverPhone: string, scope: 'view' | 'manage' = 'view'): Promise<ApiCareRelationship> {
  return call<ApiCareRelationship>('/care/invites', { method: 'POST', ...json({ caregiver_phone: caregiverPhone.trim(), scope }) });
}

export function acceptCareInvite(relationshipId: string): Promise<ApiCareRelationship> {
  return call<ApiCareRelationship>(`/care/invites/${relationshipId}/accept`, { method: 'POST' });
}

export function createDependant(payload: {
  full_name: string;
  date_of_birth?: string;
  sex_at_birth?: 'female' | 'male' | 'other' | 'prefer_not_to_say';
  preferred_language?: 'en' | 'hi';
}): Promise<ApiCareRelationship> {
  return call<ApiCareRelationship>('/care/dependants', { method: 'POST', ...json(payload) });
}

export function revokeCareRelationship(relationshipId: string): Promise<void> {
  return call<void>(`/care/relationships/${relationshipId}`, { method: 'DELETE' });
}

export function saveProfile(payload: {
  full_name?: string;
  date_of_birth?: string;
  sex_at_birth?: string;
  preferred_language?: 'en' | 'hi';
  abha_number?: string;
  tracked_conditions?: string[];
}): Promise<ApiPatientProfile> {
  return call<ApiPatientProfile>('/me/profile', { method: 'PUT', ...json(payload) });
}

/** The original file, as an object URL the caller revokes when done. */
export async function fetchOriginal(documentId: string, as: Role = 'patient'): Promise<{ url: string; type: string }> {
  const t = requireToken(as);
  const r = await fetch(`${API_URL}/documents/${documentId}/file`, { headers: { Authorization: `Bearer ${t}` } });
  if (r.status === 401) {
    clearStoredToken(as);
    throw new AuthRequiredError();
  }
  if (!r.ok) throw new Error(await errorText(r));
  const blob = await r.blob();
  return { url: URL.createObjectURL(blob), type: blob.type };
}

export async function uploadReport(
  file: File,
  patientId?: string | null,
  issuer?: { issuerInstId?: string; issuerName?: string }
): Promise<ApiDocument> {
  const form = new FormData();
  form.append('file', file);
  form.append('title', file.name.replace(/\.[^/.]+$/, '') || 'Lab report');
  if (patientId) form.append('patient_id', patientId);
  if (issuer?.issuerInstId) form.append('issuer_inst_id', issuer.issuerInstId);
  if (issuer?.issuerName) form.append('issuer_name', issuer.issuerName);
  const sha = await sha256Hex(new Uint8Array(await file.arrayBuffer()));
  return call<ApiDocument>('/documents', { method: 'POST', body: form, headers: { 'X-Content-SHA256': sha } });
}

/** A corrected value, saved in the test's expected unit; the API keeps the old one as a revision. */
export function correctValue(observationId: string, value: number, unit: string): Promise<ApiObservation> {
  return call<ApiObservation>(`/observations/${observationId}`, { method: 'PATCH', ...json({ value_num: value, unit }) });
}

/** Confirms the values and seals the report; `registration_pending` when the chain is unreachable. */
export function confirmReport(documentId: string): Promise<{ status: string }> {
  return call<{ status: string }>(`/documents/${documentId}/confirm`, { method: 'POST' });
}

export function deleteReport(documentId: string): Promise<void> {
  return call<void>(`/documents/${documentId}`, { method: 'DELETE' });
}

export function grantAccess(doctorId: string, days = 7, documentIds?: string[]): Promise<ApiConsent> {
  const expires_at = new Date(Date.now() + days * DAY_MS).toISOString();
  return call<ApiConsent>('/consents', { method: 'POST', ...json({ grantee_id: doctorId, expires_at, ...(documentIds ? { document_ids: documentIds } : {}) }) });
}

export function lookupDoctor(code: string): Promise<ApiDoctorProfile> {
  return call<ApiDoctorProfile>(`/doctors/lookup?code=${encodeURIComponent(code.trim())}`);
}

export function grantAccessByCode(
  shareCode: string,
  days = 7,
  documentIds?: string[],
  options?: { sinceMonths?: number; purpose?: string }
): Promise<ApiConsent> {
  const expires_at = new Date(Date.now() + days * DAY_MS).toISOString();
  return call<ApiConsent>('/consents', {
    method: 'POST',
    ...json({
      share_code: shareCode.trim(),
      expires_at,
      ...(documentIds && documentIds.length ? { document_ids: documentIds } : {}),
      ...(options?.sinceMonths ? { since_months: options.sinceMonths } : {}),
      ...(options?.purpose?.trim() ? { purpose: options.purpose.trim() } : {}),
    }),
  });
}

export function inviteDoctorByPhone(doctorPhone: string, days = 7, documentIds?: string[]): Promise<ApiConsent> {
  const expires_at = new Date(Date.now() + days * DAY_MS).toISOString();
  return call<ApiConsent>('/consents', { method: 'POST', ...json({ doctor_phone: doctorPhone.trim(), expires_at, ...(documentIds ? { document_ids: documentIds } : {}) }) });
}

export async function revokeAccess(consentIds: string[]): Promise<void> {
  for (const id of consentIds) await call(`/consents/${id}`, { method: 'DELETE' });
}

export interface ApiDoctorProfile {
  user_id: string;
  full_name: string | null;
  registration_number: string;
  council: string;
  specialty: string | null;
  verification_status: 'pending' | 'verified' | 'rejected';
  verified_at: string | null;
  share_code: string;
}

export function applyAsDoctor(payload: {
  full_name: string;
  registration_number: string;
  council: string;
  specialty?: string;
}): Promise<ApiDoctorProfile> {
  return call<ApiDoctorProfile>('/doctors/apply', { method: 'POST', ...json(payload) }, 'doctor');
}

export function fetchMyDoctorProfile(): Promise<ApiDoctorProfile> {
  return call<ApiDoctorProfile>('/doctors/me', {}, 'doctor');
}

export interface DoctorPatient {
  id: string;
  name: string;
  accessUntil: string;
}

export async function loadDoctor(): Promise<{ name: string; patients: DoctorPatient[] }> {
  const me = await call<{ full_name: string | null }>('/me', {}, 'doctor');
  const patients = await call<{ id: string; full_name: string | null; access_until: string }[]>('/doctor/patients', {}, 'doctor');
  return {
    name: me.full_name ?? 'Doctor',
    patients: patients.map((p) => ({ id: p.id, name: p.full_name ?? 'Unnamed patient', accessUntil: p.access_until })),
  };
}

export interface SharedReport {
  id: string;
  title: string;
  category?: string;
  labName: string;
  date: string;
  displayDate: string;
  sealed: boolean;
}

export interface PatientFile {
  name: string;
  accessUntil: string;
  lastVisitAt: string | null;
  newSinceLastVisit: number;
  rows: SheetRow[];
  reports: SharedReport[];
}

/** What a doctor may see of one patient: the shared reports and the summary built from them. */
export async function loadPatientFile(patientId: string): Promise<PatientFile> {
  const docs = await call<ApiDocument[]>(`/doctor/patients/${patientId}/documents`, {}, 'doctor');
  const summary = await call<ApiSummary>(`/doctor/patients/${patientId}/summary`, {}, 'doctor');
  const reports = docs
    .map((d) => {
      const date = d.doc_date ?? d.created_at;
      return { id: d.id, title: d.title, category: d.category, labName: d.issuer_name ?? LAB_UNKNOWN, date, displayDate: formatDay(date), sealed: d.status === 'registered' };
    })
    .sort((a, b) => b.date.localeCompare(a.date));
  const titles = new Map(docs.map((d) => [d.id, d.title]));
  const labs = new Map(docs.flatMap((d) => (d.issuer_name ? [[d.id, d.issuer_name] as const] : [])));
  const rows = toSheet(summary, titles, labs);
  await Promise.all(
    rows.map(async (row) => {
      if (row.count >= 2 && !row.significanceText) {
        row.significance = await fetchSignificance(row.code, patientId, 'doctor');
      }
    })
  );
  return {
    name: summary.full_name ?? 'Patient',
    accessUntil: summary.access_until,
    lastVisitAt: summary.last_visit_at ?? null,
    newSinceLastVisit: summary.new_since_last_visit ?? rows.length,
    rows,
    reports,
  };
}

export interface ApiCompareRow {
  analyte_code: string;
  unit: string;
  a_value: number;
  b_value: number;
  a_flag: string | null;
  b_flag: string | null;
  delta: number;
  direction: string;
}

export interface ApiCompare {
  a: string;
  b: string;
  same_lab: boolean | null;
  rows: ApiCompareRow[];
  only_in_a: string[];
  only_in_b: string[];
}

export function compareReports(aId: string, bId: string, as: Role = 'patient'): Promise<ApiCompare> {
  return call<ApiCompare>(`/analytics/compare?a=${encodeURIComponent(aId)}&b=${encodeURIComponent(bId)}`, {}, as);
}

export interface ApiAssistantSentence {
  text: string;
  cites: string[];
}

export interface ApiAssistantAnswer {
  answer: ApiAssistantSentence[];
  follow_ups: string[];
  refusal: { kind: string; text: string } | null;
  urgency: { kind: string; text: string; numbers: string[] } | null;
  scope_note: string;
  mode: string;
}

export function fetchPatientInstructions(patientId?: string | null): Promise<ApiDoctorInstruction[]> {
  const qp = patientId ? `?patient_id=${encodeURIComponent(patientId)}` : '';
  return call<ApiDoctorInstruction[]>(`/instructions${qp}`, {}, 'patient');
}

export function fetchDoctorInstructions(patientId: string): Promise<ApiDoctorInstruction[]> {
  return call<ApiDoctorInstruction[]>(`/doctor/patients/${encodeURIComponent(patientId)}/instructions`, {}, 'doctor');
}

export function sendDoctorInstruction(
  patientId: string,
  payload: { message?: string; audio?: Blob; durationSec?: number }
): Promise<ApiDoctorInstruction> {
  const form = new FormData();
  if (payload.message?.trim()) form.append('message', payload.message.trim());
  if (payload.audio) {
    const ext = payload.audio.type.includes('mp4') ? 'm4a' : payload.audio.type.includes('ogg') ? 'ogg' : 'webm';
    form.append('audio', payload.audio, `voice-note.${ext}`);
  }
  if (payload.durationSec !== undefined) form.append('duration_sec', String(Math.max(0, Math.round(payload.durationSec))));
  return call<ApiDoctorInstruction>(`/doctor/patients/${encodeURIComponent(patientId)}/instructions`, {
    method: 'POST',
    body: form,
  }, 'doctor');
}

export async function fetchInstructionAudio(instructionId: string, as: Role = 'patient'): Promise<{ url: string; type: string }> {
  const t = requireToken(as);
  const r = await fetch(`${API_URL}/instructions/${encodeURIComponent(instructionId)}/audio`, {
    headers: { Authorization: `Bearer ${t}` },
  });
  if (r.status === 401) {
    clearStoredToken(as);
    throw new AuthRequiredError();
  }
  if (!r.ok) throw new Error(await errorText(r));
  const blob = await r.blob();
  return { url: URL.createObjectURL(blob), type: blob.type };
}

export function askAssistant(question: string, lang?: 'en' | 'hi'): Promise<ApiAssistantAnswer> {
  return call<ApiAssistantAnswer>('/assistant/query', {
    method: 'POST',
    ...json({ question: question.trim(), ...(lang ? { lang } : {}) }),
  });
}

export interface KairoTurn {
  role: 'user' | 'assistant';
  content: string;
}

export interface ApiKairoReply {
  name: string;
  reply: string;
  in_scope: boolean;
  follow_ups: string[];
  refusal: { kind: string; text: string } | null;
  urgency: { kind: string; text: string; numbers: string[] } | null;
  scope_note: string;
}

/** System-wide KAIRO assistant: sends bearer token when signed in, and also works on public pages. */
export async function askKairo(message: string, history: KairoTurn[] = [], lang?: 'en' | 'hi'): Promise<ApiKairoReply> {
  const token = getStoredToken('patient') ?? getStoredToken('doctor');
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  const r = await fetch(`${API_URL}/assistant/kairo`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      message: message.trim(),
      history: history.slice(-10),
      ...(lang ? { lang } : {}),
    }),
  });
  if (!r.ok) throw new Error(await errorText(r));
  return (await r.json()) as ApiKairoReply;
}
