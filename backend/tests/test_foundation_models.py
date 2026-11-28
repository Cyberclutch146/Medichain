"""Foundation schema tests (F1-F4): profile, institution, and care-relationship models."""

import uuid
from datetime import date

import pytest

from app.core import crypto
from app.db.models import CareRelationship, DoctorProfile, Document, Institution, InstitutionMember, PatientProfile, User
from app.db.session import Base, SessionLocal, engine
from app.modules import audit

pytestmark = pytest.mark.anyio


@pytest.fixture
async def db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as session:
        yield session


async def test_patient_profile_roundtrip_and_encrypted_abha(db):
    uid = uuid.uuid4()
    db.add(User(id=uid, role="patient", full_name="Asha Sharma"))
    kek = crypto.master_kek()
    abha_enc = crypto.wrap_key(kek, b"12-3456-7890-1234")
    profile = PatientProfile(
        user_id=uid,
        date_of_birth=date(1982, 4, 15),
        sex_at_birth="female",
        preferred_language="hi",
        abha_number_enc=abha_enc,
        tracked_conditions=["type_2_diabetes"],
    )
    db.add(profile)
    await db.commit()

    loaded = await db.get(PatientProfile, uid)
    assert loaded is not None
    assert loaded.date_of_birth == date(1982, 4, 15)
    assert loaded.sex_at_birth == "female"
    assert loaded.preferred_language == "hi"
    assert loaded.tracked_conditions == ["type_2_diabetes"]
    assert b"12-3456" not in loaded.abha_number_enc
    assert crypto.unwrap_key(kek, loaded.abha_number_enc).decode() == "12-3456-7890-1234"


async def test_doctor_profile_verification_fields(db):
    doc_uid, admin_uid = uuid.uuid4(), uuid.uuid4()
    db.add_all([User(id=doc_uid, role="patient", full_name="Dr. Meera Rao"), User(id=admin_uid, role="admin")])
    await db.flush()
    profile = DoctorProfile(
        user_id=doc_uid,
        registration_number="NMC-123456",
        council="National Medical Commission",
        specialty="Endocrinology",
        share_code="RAO-7421",
    )
    db.add(profile)
    await db.commit()

    loaded = await db.get(DoctorProfile, doc_uid)
    assert loaded is not None
    assert loaded.verification_status == "pending"
    assert loaded.registration_number == "NMC-123456"
    assert loaded.council == "National Medical Commission"
    assert loaded.specialty == "Endocrinology"
    assert loaded.share_code == "RAO-7421"
    assert loaded.verified_at is None and loaded.verified_by is None


async def test_institutions_members_and_document_issuer(db):
    pat_id, staff_id, inst_id, doc_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    db.add_all([User(id=pat_id, role="patient"), User(id=staff_id, role="lab")])
    inst = Institution(
        id=inst_id,
        kind="lab",
        name="MediChain Demo Lab",
        accreditation="NABL-MC-0001",
        signing_address="0x1111111111111111111111111111111111111111",
    )
    db.add(inst)
    await db.flush()
    db.add(InstitutionMember(institution_id=inst_id, user_id=staff_id, role="issuer"))
    db.add(
        Document(
            id=doc_id,
            patient_id=pat_id,
            uploaded_by=staff_id,
            issuer_inst_id=inst_id,
            title="HbA1c Panel",
            content_type="application/pdf",
            size_bytes=128,
            sha256="a" * 64,
            storage_key=f"{pat_id}/{doc_id}",
            enc_dek=b"dek",
            iv=b"0" * 12,
            salt_enc=b"salt",
        )
    )
    await db.commit()

    doc = await db.get(Document, doc_id)
    member = await db.get(InstitutionMember, (inst_id, staff_id))
    assert doc is not None and doc.issuer_inst_id == inst_id
    assert member is not None and member.role == "issuer"


async def test_care_relationships_and_on_behalf_of_audit_hash(db):
    caregiver_id, dependant_id = uuid.uuid4(), uuid.uuid4()
    db.add_all(
        [
            User(id=caregiver_id, role="patient", full_name="Rahul Sharma"),
            User(id=dependant_id, role="patient", full_name="Sita Sharma", has_login=False),
        ]
    )
    await db.flush()
    rel = CareRelationship(
        patient_id=dependant_id,
        caregiver_id=caregiver_id,
        scope="manage",
        created_by=caregiver_id,
    )
    db.add(rel)
    ev = await audit.record(
        db,
        actor_id=caregiver_id,
        patient_id=dependant_id,
        action="upload",
        on_behalf_of=dependant_id,
    )
    await db.commit()

    loaded_rel = await db.get(CareRelationship, rel.id)
    assert loaded_rel is not None and loaded_rel.scope == "manage" and loaded_rel.revoked_at is None
    loaded_dep = await db.get(User, dependant_id)
    assert loaded_dep is not None and loaded_dep.has_login is False
    events = await audit.events_for_patient(db, dependant_id)
    assert len(events) == 1 and events[0].on_behalf_of == dependant_id
    assert audit.chain_is_intact(events) is True

    # Tampering with on_behalf_of breaks the hash chain.
    events[0].on_behalf_of = uuid.uuid4()
    assert audit.chain_is_intact(events) is False
