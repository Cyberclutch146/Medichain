"""SQLAlchemy models: the single source of truth for the schema (Tech Spec §6).
Types are portable (Uuid, LargeBinary, JSON) so tests run on SQLite and production on Postgres."""

import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, LargeBinary, String, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

ROLES = ("patient", "doctor", "lab", "admin")


class User(Base):
    __tablename__ = "users"

    # The Supabase Auth user id (`sub` claim): one identity, no second id to keep in sync.
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="patient")
    email: Mapped[str | None] = mapped_column(String(320))
    full_name: Mapped[str | None] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))  # normalised; set only from a verified source
    has_login: Mapped[bool] = mapped_column(Boolean, default=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # One live account per phone: invites, lab reports and doctor grants are routed by it.
    __table_args__ = (
        Index("uq_users_phone_live", "phone", unique=True, sqlite_where=text("deleted_at IS NULL"), postgresql_where=text("deleted_at IS NULL")),
    )


class UserKey(Base):
    """Per-patient KEK wrapped by MASTER_KEK. Deleting this row crypto-shreds the user's records."""

    __tablename__ = "user_keys"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    kek_enc: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PatientProfile(Base):
    """Demographic and clinical-context inputs (DOB, sex, language, patient-chosen conditions)."""

    __tablename__ = "patient_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    sex_at_birth: Mapped[str | None] = mapped_column(String(16))
    preferred_language: Mapped[str] = mapped_column(String(8), default="en")
    abha_number_enc: Mapped[bytes | None] = mapped_column(LargeBinary)
    abha_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    tracked_conditions: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DoctorProfile(Base):
    """Medical registration and verification state for clinicians."""

    __tablename__ = "doctor_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    registration_number: Mapped[str] = mapped_column(String(64), index=True)
    council: Mapped[str] = mapped_column(String(120))
    specialty: Mapped[str | None] = mapped_column(String(120))
    verification_status: Mapped[str] = mapped_column(String(16), default="pending")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    share_code: Mapped[str] = mapped_column(String(32), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Institution(Base):
    """Verified or pending clinical entity (lab, clinic, hospital) that issues reports."""

    __tablename__ = "institutions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(16))  # lab / clinic / hospital
    name: Mapped[str] = mapped_column(String(200))
    accreditation: Mapped[str | None] = mapped_column(String(120))
    signing_address: Mapped[str | None] = mapped_column(String(42), index=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InstitutionMember(Base):
    """Staff authorized to act for an institution (e.g. issue signed lab reports)."""

    __tablename__ = "institution_members"

    institution_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("institutions.id"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="issuer")  # issuer / admin
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    issuer_inst_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("institutions.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(32), default="lab_report")
    doc_date: Mapped[date | None] = mapped_column(Date)
    content_type: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))  # of the plaintext, hex
    storage_key: Mapped[str] = mapped_column(String(200))
    enc_dek: Mapped[bytes] = mapped_column(LargeBinary)  # DEK wrapped with the KEK
    iv: Mapped[bytes] = mapped_column(LargeBinary)
    salt_enc: Mapped[bytes] = mapped_column(LargeBinary)  # commitment salt, wrapped with the KEK
    commitment: Mapped[bytes | None] = mapped_column(LargeBinary)
    issuer_address: Mapped[str | None] = mapped_column(String(42))
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lab_signature: Mapped[str | None] = mapped_column(String(134))
    issuer_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    matched_issuance_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    forensic_signals: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(24), default="uploaded")
    # proposed: values read and waiting for the patient; manual: nothing machine-readable (scans
    # until OCR exists); failed: the PDF could not be read
    extraction_status: Mapped[str] = mapped_column(String(16), default="manual")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AccessEvent(Base):
    """Append-only and hash-chained per patient: event_hash = sha256(prev_hash ‖ canonical(event))."""

    __tablename__ = "access_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    patient_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    document_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    action: Mapped[str] = mapped_column(String(32))
    consent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    on_behalf_of: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    prev_hash: Mapped[bytes] = mapped_column(LargeBinary)
    event_hash: Mapped[bytes] = mapped_column(LargeBinary)


class AuditAnchor(Base):
    """On-chain Merkle root checkpoint of a patient's access_events hash chain (B6, W4)."""

    __tablename__ = "audit_anchors"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    merkle_root: Mapped[bytes] = mapped_column(LargeBinary)
    event_count: Mapped[int] = mapped_column(Integer)
    last_event_id: Mapped[int] = mapped_column(Integer)
    network: Mapped[str] = mapped_column(String(32))
    contract: Mapped[str] = mapped_column(String(42))
    tx_hash: Mapped[str | None] = mapped_column(String(66))
    block: Mapped[int | None] = mapped_column(Integer)
    anchored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AccessNotification(Base):
    """Patient-facing access receipt notification (email first, SMS later) when records are opened."""

    __tablename__ = "access_notifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    event_id: Mapped[int] = mapped_column(Integer)
    recipient_email: Mapped[str | None] = mapped_column(String(320))
    channel: Mapped[str] = mapped_column(String(16), default="email")
    message: Mapped[str] = mapped_column(String(300))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CareRelationship(Base):
    """Family / caregiver proxy access (view or manage) and guardian-managed dependants."""

    __tablename__ = "care_relationships"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    caregiver_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    caregiver_phone: Mapped[str | None] = mapped_column(String(20), index=True)
    scope: Mapped[str] = mapped_column(String(16), default="view")  # view / manage
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Consent(Base):
    """A patient's grant to a doctor: every report (`all_documents`) or the ones in consent_documents."""

    __tablename__ = "consents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    grantee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    grantee_phone: Mapped[str | None] = mapped_column(String(20), index=True)
    purpose: Mapped[str] = mapped_column(String(64), default="consultation")
    all_documents: Mapped[bool] = mapped_column(Boolean, default=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ConsentDocument(Base):
    __tablename__ = "consent_documents"

    consent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("consents.id"), primary_key=True)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), primary_key=True)


class ChainRegistration(Base):
    """Where and when a document's commitment was written on chain (one per document)."""

    __tablename__ = "chain_registrations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), unique=True)
    network: Mapped[str] = mapped_column(String(32))
    contract: Mapped[str] = mapped_column(String(42))
    tx_hash: Mapped[str | None] = mapped_column(String(66))  # None when found already registered on chain
    block: Mapped[int | None] = mapped_column(Integer)
    block_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Observation(Base):
    """One lab value: the analytic spine (Tech Spec §6). Only `confirmed` rows feed analytics (AI rule R3)."""

    __tablename__ = "observations"
    __table_args__ = (Index("ix_observations_patient_analyte_time", "patient_id", "analyte_code", "observed_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id"), index=True)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    analyte_code: Mapped[str] = mapped_column(String(32))
    value_num: Mapped[float] = mapped_column(Float)
    value_text: Mapped[str | None] = mapped_column(String(16))  # as printed ("7.0"); None once corrected
    unit: Mapped[str] = mapped_column(String(24))
    ref_text: Mapped[str | None] = mapped_column(String(40))  # the range as printed ("< 7.0")
    ref_low: Mapped[float | None] = mapped_column(Float)
    ref_high: Mapped[float | None] = mapped_column(Float)
    flag: Mapped[str | None] = mapped_column(String(8))  # low / normal / high against the printed range
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    method: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float] = mapped_column(Float)
    source_page: Mapped[int] = mapped_column(Integer)
    bbox: Mapped[list | None] = mapped_column(JSON)  # [x0, top, x1, bottom] in PDF points
    status: Mapped[str] = mapped_column(String(16), default="proposed")
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    review_reason: Mapped[str | None] = mapped_column(String(120))
    user_corrected: Mapped[bool] = mapped_column(Boolean, default=False)
    model_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)  # set when a model produced the value (R5)


class ObservationRevision(Base):
    """The value before each correction, so the original reading is never lost."""

    __tablename__ = "observation_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    observation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("observations.id"), index=True)
    revision: Mapped[int] = mapped_column(Integer)
    value_num: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(24))
    reason: Mapped[str | None] = mapped_column(String(200))
    actor_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ModelRun(Base):
    """Metadata for every AI/OCR model call (AI rule R5, R9): no PHI prompt or output stored."""

    __tablename__ = "model_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    purpose: Mapped[str] = mapped_column(String(48), index=True)
    provider: Mapped[str] = mapped_column(String(32))
    model_id: Mapped[str] = mapped_column(String(80))
    prompt_version: Mapped[str] = mapped_column(String(32))
    data_class: Mapped[str] = mapped_column(String(16))  # synthetic / phi
    status: Mapped[str] = mapped_column(String(16))  # succeeded / blocked / failed
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PhoneOtpChallenge(Base):
    """Single-use HMAC-hashed SMS OTP challenge for Twilio phone authentication."""

    __tablename__ = "phone_otp_challenges"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    phone: Mapped[str] = mapped_column(String(24), index=True)
    otp_hash: Mapped[str] = mapped_column(String(64))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DoctorInstruction(Base):
    """Written review notes and optional encrypted voice note sent by a verified doctor to a patient."""

    __tablename__ = "doctor_instructions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    doctor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    message: Mapped[str | None] = mapped_column(Text)
    audio_storage_key: Mapped[str | None] = mapped_column(String(200))
    audio_content_type: Mapped[str | None] = mapped_column(String(64))
    audio_enc_dek: Mapped[bytes | None] = mapped_column(LargeBinary)
    audio_iv: Mapped[bytes | None] = mapped_column(LargeBinary)
    audio_duration_sec: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
