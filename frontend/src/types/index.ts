export interface BiomarkerPoint {
  date: string;
  displayDate: string;
  value: number;
  unit: string;
  lab: string;
  status: 'normal' | 'improving' | 'high' | 'review';
}

export interface LabResultItem {
  name: string;
  value: string;
  unit: string;
  referenceRange: string;
  /** As flagged by the issuing lab; the app never derives it. */
  status: 'Normal' | 'High' | 'Low' | 'Not flagged' | 'Doctor Review';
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

export interface LabReport {
  id: string;
  title: string;
  date: string;
  displayDate: string;
  labName: string;
  summary: string;
  /** Empty until values are read and confirmed by the patient (AI rule R3). */
  keyBiomarkers: LabResultItem[];
  /** True only when the issuing lab's signature and the on-chain commitment were checked. */
  verifiedAuthentic: boolean;
  /** Absent until the report has been anchored. */
  receipt?: CryptographicReceipt;
}

export interface AuditEntry {
  id: string;
  timestamp: string;
  action: string;
  actor: string;
}

export interface DoctorAccess {
  doctorName: string;
  title: string;
  institution: string;
  specialty: string;
  /** ISO timestamp; null when the expiry is only known relatively (seed data). */
  expiresAt: string | null;
  daysRemaining: number;
  active: boolean;
  auditLog: AuditEntry[];
}
