export interface BiomarkerPoint {
  date: string;
  displayDate: string;
  value: number;
  unit: string;
  lab: string;
  status: 'normal' | 'improving' | 'high' | 'review';
}

export interface LabResultItem {
  /** Live observation id, used by the assistant's citation chips. */
  id?: string;
  /** Page in the source report that printed this value. */
  sourcePage?: number;
  name: string;
  value: string;
  unit: string;
  referenceRange: string;
  /** As flagged by the issuing lab; the app never derives it. */
  status: 'Normal' | 'High' | 'Low' | 'Not flagged' | 'Doctor Review';
}

export interface AssistantSentence {
  text: string;
  cites: string[];
}

export interface AssistantRefusal {
  kind: string;
  text: string;
}

export interface AssistantUrgency {
  kind: string;
  text: string;
  numbers: string[];
}

/** One policy-checked, rules-only answer from `/assistant/query`. */
export interface AssistantAnswer {
  answer: AssistantSentence[];
  follow_ups: string[];
  refusal: AssistantRefusal | null;
  urgency: AssistantUrgency | null;
  scope_note: string;
  mode: string;
}

export interface AssistantSource {
  reportId: string;
  title: string;
  page: number;
}

export interface CryptographicReceipt {
  reportId: string;
  fileHashSha256: string;
  saltHex: string;
  saltedCommitmentKeccak256: string;
  smartContractAddress: string;
  transactionHash: string;
  blockNumber: number;
  blockTimestamp: string;
  labSignerAddress: string;
  networkName: string;
  verifiedInBrowser: boolean;
}

/** A value read from an unsealed report, waiting for the patient to check it (AI rule R3). */
export interface ReviewItem {
  id: string;
  name: string;
  value: string;
  unit: string;
  /** The unit a correction must use. */
  expectedUnit: string;
  referenceRange: string;
  needsReview: boolean;
  reason: string | null;
  corrected: boolean;
}

export type TrustState = 'lab_signed' | 'unchanged_since_upload' | 'signs_of_editing' | 'pending';

export interface ForensicSignal {
  code: string;
  label: string;
  evidence: Record<string, unknown>;
}

export interface LabReport {
  id: string;
  title: string;
  category?: string;
  date: string;
  displayDate: string;
  labName: string;
  summary: string;
  /** Empty until values are read and confirmed by the patient (AI rule R3). */
  keyBiomarkers: LabResultItem[];
  /** True only when the issuing lab's signature and the on-chain commitment were checked. */
  verifiedAuthentic: boolean;
  /** B3 3-state trust ladder (absent on static landing/mock specimens). */
  trustState?: TrustState;
  forensicSignals?: ForensicSignal[];
  /** Absent until the report has been anchored. */
  receipt?: CryptographicReceipt;
  /** Live data only: values waiting to be checked and confirmed; absent once sealed. */
  review?: ReviewItem[];
}

export interface AuditEntry {
  id: string;
  timestamp: string;
  action: string;
  actor: string;
}

export interface AccessAnomaly {
  code: string;
  label: string;
  evidence: Record<string, unknown>;
}

export interface AccessNotificationItem {
  id: string;
  channel: string;
  message: string;
  sentAt: string;
}

export interface DoctorAccess {
  doctorName: string;
  title: string;
  institution: string;
  specialty: string;
  /** ISO timestamp; null when the expiry is only known relatively (seed data). */
  expiresAt: string | null;
  daysRemaining: number;
  /** Length in days of the grant that ends last; undefined when the API gave no start. */
  grantDays?: number;
  active: boolean;
  auditLog: AuditEntry[];
  chainIntact?: boolean;
  anchorIntact?: boolean | null;
  notifications?: AccessNotificationItem[];
  anomalies?: AccessAnomaly[];
}
