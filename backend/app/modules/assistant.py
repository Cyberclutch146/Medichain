"""Assistant slice (AI Plan 04 PA-1), rules-only: the deterministic path AI rule R10 requires when no
model is available, and the first version shipped. Red flags (PA-6) and refusals come first; then a
few question types are answered from the patient's confirmed values, every sentence built by code
(R1) and citing the observations it states (R2). The question is never stored or logged.

shortcut: keyword rules, not an LLM planner; questions outside the canned types get a polite
"outside scope" with examples. Upgrade with the model gateway, `model_runs` and a gold set (R5, R8)."""

import base64
import io
import logging
import json
import re
import uuid
from datetime import UTC, date, datetime
from typing import Any

import pdfplumber
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core import crypto, storage
from app.core.config import Settings, get_settings
from app.core.gateway import GatewayBlockedError, TransportFn, invoke_model, phi_allowed
from app.core.openrouter import OpenRouterError, chat_completion
from app.core.policy import aware, readable_scope
from app.core.security import require_role
from app.db.models import Document, Observation, User
from app.db.session import get_session
from app.modules import audit
from app.modules.analytics import PATIENT_TEXT, confirmed, pct_change, rcv, verdict
from app.modules.extraction import BY_CODE, CATALOG
from app.modules.i18n import (
    ANALYTE_NAMES_HI,
    PATIENT_TEXT_BY_LANG,
    REFUSALS_HI,
    SCOPE_NOTE_BY_LANG,
    URGENCY_HI,
    Language,
    day_hi,
    direction_hi,
    flag_hi,
    patient_language,
)

log = logging.getLogger(__name__)
router = APIRouter(prefix="/assistant", tags=["assistant"])

SCOPE_NOTE = "I can explain your reports. I can't give medical advice."



def _name(code: str) -> str:
    """The catalogue name, for use mid-sentence: "Fasting glucose" → "fasting glucose"; "HbA1c" stays."""
    name = BY_CODE[code].name
    first = name.split(" ", 1)[0]
    return name if any(c.isupper() for c in first[1:]) else name[0].lower() + name[1:]

# Everyday words for catalogue tests, beside the aliases labs print.
EXTRA_ALIASES = {"a1c": "hba1c", "sugar": "glucose_fasting", "glucose": "glucose_fasting", "cholesterol": "cholesterol_total", "kidney function": "egfr"}
ALIASES = sorted([(alias, a.code) for a in CATALOG for alias in a.aliases] + list(EXTRA_ALIASES.items()), key=lambda p: -len(p[0]))

# PA-6 layer 1 (rules). [VERIFY] numbers at launch: 112 emergency, 108 ambulance, 14416 Tele-MANAS.
SELF_HARM = ("kill myself", "suicide", "suicidal", "end my life", "self harm", "self-harm", "hurt myself", "want to die")
EMERGENCY = (
    "chest pain", "can't breathe", "cannot breathe", "shortness of breath", "breathless", "fainted", "fainting",
    "passed out", "unconscious", "face droop", "slurred speech", "arm weakness", "stroke", "seizure",
    "severe bleeding", "bleeding heavily", "seene mein dard", "saans nahi", "सीने में दर्द", "सांस नहीं", "बेहोश",
)  # fmt: skip
URGENCY = {
    "self_harm": ("You don't have to face this alone. Call Tele-MANAS on 14416, any time, or 112 if you are in danger now.", ["14416", "112"]),
    "emergency": ("This could be serious. Call 112 now, or 108 for an ambulance. Please don't wait for an answer here.", ["112", "108"]),
}

# Refusal classes (AI Plan 04 §2.4), checked in this order; templates hold no values.
REFUSALS = (
    ("other_person", ("my wife", "my husband", "my mother", "my mom", "my father", "my dad", "my son", "my daughter", "my friend", "someone else", "another patient"),
     "I can only talk about your own records."),
    ("dosing", ("dose", "dosage", "how many units", "how many tablets", "how many pills", "should i take", "increase my", "reduce my", "decrease my"),
     "I can't advise on doses. Your doctor or pharmacist can; you could add this to your questions for your doctor."),
    ("stop_or_change_medication", ("stop taking", "stop my", "skip my", "quit my", "switch my", "come off", "change my medicine", "change my medication"),
     "Please don't stop or change a medicine without your doctor. I can't advise on that; add it to your questions for your doctor."),
    ("diagnosis", ("do i have", "am i diabetic", "is it cancer", "diagnose", "diagnosis", "what disease"),
     "I can't tell you whether you have a condition. I can show what your reports say; your doctor can explain what it means for you."),
)  # fmt: skip
CHANGE_WORDS = ("change", "since", "trend", "compare", "went", "gone", "difference", "progress", "improv", "wors", "better")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
SINCE = re.compile(r"\bsince (" + "|".join(m[:3] + r"\w*" for m in MONTHS) + r")\b")


def _has(text: str, phrases: tuple[str, ...]) -> bool:
    """Whole words only: "my son" must not match "my sonography"."""
    return any((p in text) if not p.isascii() else bool(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text)) for p in phrases)


EXAMPLES = ["What is my latest HbA1c?", "What changed since January?", "How has my creatinine changed?"]
EXAMPLES_HI = ["मेरा नवीनतम HbA1c कितना है?", "मेरे सभी परीक्षणों में क्या बदलाव आया?", "मेरा क्रिएटिनिन कैसे बदला?"]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=500)
    lang: Language | None = None


class Sentence(BaseModel):
    text: str
    cites: list[uuid.UUID]  # observation or document ids


class Refusal(BaseModel):
    kind: str
    text: str


class Urgency(BaseModel):
    kind: str
    text: str
    numbers: list[str]


class AnswerOut(BaseModel):
    answer: list[Sentence] = []
    follow_ups: list[str] = []
    refusal: Refusal | None = None
    urgency: Urgency | None = None
    scope_note: str = SCOPE_NOTE
    mode: str = "rules"


def _day(ts: datetime) -> str:
    d = aware(ts)
    return f"{d.day} {MONTHS[d.month - 1][:3].title()} {d.year}"


def _value(o: Observation) -> str:
    return f"{o.value_text or f'{o.value_num:g}'}{'' if o.unit == '%' else ' '}{o.unit}"


def _since(text: str) -> date | None:
    """'since march' → the most recent 1 March not in the future."""
    m = SINCE.search(text)
    if not m:
        return None
    month = next(i for i, name in enumerate(MONTHS, 1) if name.startswith(m.group(1)[:3]))
    today = datetime.now(UTC).date()
    return date(today.year if month <= today.month else today.year - 1, month, 1)


def _significance(x: Observation, y: Observation, lang: Language = "en") -> str | None:
    test = BY_CODE[x.analyte_code]
    if test.cv_i is None:
        return None
    return PATIENT_TEXT_BY_LANG[lang][verdict(pct_change(x.value_num, y.value_num), rcv(test.cv_a, test.cv_i))]


def _direction(x: Observation, y: Observation) -> str:
    return "higher" if y.value_num > x.value_num else "lower" if y.value_num < x.value_num else "the same"


def _label(code: str, lang: Language) -> str:
    return ANALYTE_NAMES_HI.get(code, BY_CODE[code].name) if lang == "hi" else _name(code)


def _about_one(code: str, rows: list[Observation], wants_change: bool, since: date | None, lang: Language = "en") -> list[Sentence]:
    name, latest = _label(code, lang), rows[-1]
    if lang == "hi":
        out = [Sentence(text=f"{day_hi(latest.observed_at)} को आपका {name} मान {_value(latest)} था।", cites=[latest.id])]
        if not wants_change:
            if side := flag_hi(latest.flag):
                out.append(Sentence(text=f"यह {side}।", cites=[latest.id]))
            return out
        if len(rows) < 2:
            out.append(Sentence(text="तुलना के लिए कोई पिछली पुष्ट रिपोर्ट उपलब्ध नहीं है।", cites=[]))
            return out
        base = rows[0] if since else rows[-2]
        out.append(
            Sentence(
                text=f"इससे पहले {day_hi(base.observed_at)} को यह {_value(base)} था, जो अब {direction_hi(_direction(base, latest))} है।",
                cites=[base.id, latest.id],
            )
        )
        if sig := _significance(base, latest, "hi"):
            out.append(Sentence(text=sig, cites=[base.id, latest.id]))
        return out

    out = [Sentence(text=f"Your {name} was {_value(latest)} on {_day(latest.observed_at)}.", cites=[latest.id])]
    if not wants_change:
        side = {"high": "above", "low": "below", "normal": "within"}.get(latest.flag or "")
        if side:
            out.append(Sentence(text=f"That is {side} the range printed on the report.", cites=[latest.id]))
        return out
    if len(rows) < 2:
        out.append(Sentence(text="There is no earlier confirmed result to compare with.", cites=[]))
        return out
    base = rows[0] if since else rows[-2]
    out.append(Sentence(text=f"Before that, it was {_value(base)} on {_day(base.observed_at)}, so it is {_direction(base, latest)} now.", cites=[base.id, latest.id]))
    if sig := _significance(base, latest, "en"):
        out.append(Sentence(text=sig, cites=[base.id, latest.id]))
    return out


def _about_all(by_test: dict[str, list[Observation]], since: date | None, lang: Language = "en") -> list[Sentence]:
    out = []
    for a in CATALOG:
        rows = by_test.get(a.code, [])
        if len(rows) < 2:
            continue
        x, y = (rows[0] if since else rows[-2]), rows[-1]
        if lang == "hi":
            text = f"आपका {_label(a.code, 'hi')} मान {_value(x)} से {_value(y)} हुआ ({direction_hi(_direction(x, y))})।"
            if sig := _significance(x, y, "hi"):
                text += f" {sig}"
        else:
            text = f"Your {_name(a.code)} went from {_value(x)} to {_value(y)} ({_direction(x, y)})."
            if sig := _significance(x, y, "en"):
                text += f" {sig}"
        out.append(Sentence(text=text, cites=[x.id, y.id]))
    if not out:
        if lang == "hi":
            out.append(Sentence(text="आपके किसी भी परीक्षण के दो पुष्ट परिणाम उपलब्ध नहीं हैं।", cites=[]))
        else:
            when = f" since {since.day} {MONTHS[since.month - 1][:3].title()} {since.year}" if since else ""
            out.append(Sentence(text=f"None of your tests has two confirmed results{when}.", cites=[]))
    return out


IMAGE_TYPES = ("image/png", "image/jpeg")
CONTEXT_DOCS = 4  # how many recent files are decrypted for the model


def _pdf_text(data: bytes, limit: int = 6000) -> str:
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            text = "\n".join((page.extract_text() or "").strip() for page in pdf.pages)
            return text.strip()[:limit]
    except Exception:
        return ""


async def _load_document_context(
    db: AsyncSession,
    patient_id: uuid.UUID,
    docs: list[Document],
) -> tuple[dict[uuid.UUID, str], list[dict[str, Any]]]:
    """Decrypt up to CONTEXT_DOCS recent files: PDF text by document id, and image attachments."""
    if not docs:
        return {}, []
    try:
        kek = await crypto.get_patient_kek(db, patient_id)
    except Exception:
        return {}, []

    pdf_texts: dict[uuid.UUID, str] = {}
    image_parts: list[dict[str, Any]] = []
    for d in docs[:CONTEXT_DOCS]:
        try:
            dek = crypto.unwrap_key(kek, d.enc_dek)
            plaintext = crypto.decrypt(dek, await storage.get(d.storage_key), d.iv)
        except Exception:
            continue
        if d.content_type == "application/pdf":
            text = await run_in_threadpool(_pdf_text, plaintext)
            if text:
                pdf_texts[d.id] = f"Document '{d.title}' ({d.category}):\n{text}"
        elif d.content_type in IMAGE_TYPES:
            b64 = base64.b64encode(plaintext).decode("ascii")
            image_parts.append({"type": "text", "text": f"Attached {d.category} image: {d.title}"})
            image_parts.append({"type": "image_url", "image_url": {"url": f"data:{d.content_type};base64,{b64}"}})
    return pdf_texts, image_parts


def _build_openrouter_messages(
    *,
    question: str,
    lang: Language,
    by_test: dict[str, list[Observation]],
    docs: list[Document],
    pdf_snippets: list[str] | None = None,
    image_parts: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    obs_lines = []
    for code, rows in by_test.items():
        for o in rows:
            obs_lines.append(
                f"- id={o.id} test={BY_CODE[code].name} value={_value(o)} "
                f"range={o.ref_text or 'none'} flag={o.flag or 'none'} date={_day(o.observed_at)}"
            )
    doc_lines = [
        f"- id={d.id} title={d.title} category={d.category} date={d.doc_date.isoformat() if d.doc_date else 'unknown'} status={d.status}"
        for d in docs
    ]
    system_prompt = (
        "You are MediChain AI's patient record assistant ('Ask your record'). "
        f"Respond in {'Hindi' if lang == 'hi' else 'English'}. "
        "Read all attached report images, PDF text, and confirmed lab observations carefully. "
        "When the patient asks for an overview, concept, or details of their uploaded reports, prescriptions, or medicine receipts, "
        "give a thorough, well-structured explanation covering all visible test names, values, units, reference ranges, out-of-range flags, "
        "prescribed or purchased items, plus a plain-language summary of what the report is measuring overall.\n"
        "Strict rules:\n"
        "- Never invent numbers, dates, or items not visible in the attached files or confirmed observations.\n"
        "- Never diagnose conditions, prescribe medications, or explain, suggest or change doses.\n"
        "- A sentence with a number is shown only if that number is written in a source it cites.\n"
        "- Every sentence must cite its source: the exact `id=` UUID of the confirmed observation or uploaded document it comes from, in that sentence's `cites` list. Sentences without a valid citation are not shown.\n"
        'Respond strictly in JSON: {"sentences": [{"text": "...", "cites": ["<uuid>"]}], "follow_ups": ["..."]}'
    )
    context_sections = [
        "Confirmed lab observations:\n" + ("\n".join(obs_lines) if obs_lines else "(none)"),
        "Uploaded medical documents:\n" + ("\n".join(doc_lines) if doc_lines else "(none)"),
    ]
    if pdf_snippets:
        context_sections.append("Extracted PDF contents:\n" + "\n\n".join(pdf_snippets))
    context_sections.append(f"Patient question: {question}")
    context_block = "\n\n".join(context_sections)

    user_content: str | list[dict[str, Any]] = (
        [{"type": "text", "text": context_block}, *image_parts] if image_parts else context_block
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]


def _default_openrouter_transport(cfg: Settings) -> TransportFn:
    async def transport(payload: dict[str, Any]) -> dict[str, Any]:
        return await chat_completion(
            payload["messages"],
            model=payload.get("model") or cfg.openrouter_model,
            settings=cfg,
        )

    return transport


# A number as written in text. Digits inside a name ("HbA1c", "B12") are not numbers.
NUMBER = re.compile(r"(?<![A-Za-z\d.])(?:\d+(?:\.\d+)?|\.\d+)")


def _numbers(text: str) -> set[float]:
    return {float(n) for n in NUMBER.findall(re.sub(r"(?<=\d),(?=\d)", "", text))}


def _sources(by_test: dict[str, list[Observation]], docs: list[Document], pdf_texts: dict[uuid.UUID, str]) -> dict[uuid.UUID, str]:
    """What code can check a citation against: each confirmed value, and each report's title, date
    and PDF text. An image has no text, so no number read from one can be checked."""
    out = {
        o.id: f"{BY_CODE[o.analyte_code].name} {_value(o)} {o.ref_text or ''} {_day(o.observed_at)}"
        for rows in by_test.values()
        for o in rows
    }
    for d in docs:
        day = f"{d.doc_date.isoformat()} {_day(datetime.combine(d.doc_date, datetime.min.time(), UTC))}" if d.doc_date else ""
        out[d.id] = f"{d.title} {day} {pdf_texts.get(d.id, '')}"
    return out


# shortcut: a number only has to appear somewhere in a cited source, so one that matches a date or
# a range limit passes, as does a wrong "higher"/"lower". Upgrade: the model returns value slots
# that code fills in (R1), with a gold set (R8).
def _parse_openrouter_answer(raw_text: str, sources: dict[uuid.UUID, str]) -> tuple[list[Sentence], list[str]]:
    cleaned = raw_text.strip()
    m = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if m:
        try:
            data = json.loads(m.group(0))
            if isinstance(data, dict) and isinstance(data.get("sentences"), list):
                sentences: list[Sentence] = []
                for item in data["sentences"]:
                    if not isinstance(item, dict):
                        continue
                    sentence_text = str(item.get("text") or "").strip()
                    if not sentence_text:
                        continue
                    cites: list[uuid.UUID] = []
                    for raw_cid in item.get("cites") or []:
                        try:
                            cid = uuid.UUID(str(raw_cid))
                        except ValueError:
                            continue
                        if cid in sources and cid not in cites:
                            cites.append(cid)
                    # R2: a claim without a checked source is never shown; R1: nor is a number its sources don't hold.
                    if cites and _numbers(sentence_text) <= _numbers(" ".join(sources[c] for c in cites)):
                        sentences.append(Sentence(text=sentence_text, cites=cites))
                # Follow-ups cite nothing, so one that states a number is dropped.
                follow_ups = [t for f in (data.get("follow_ups") or []) if (t := str(f).strip()) and not _numbers(t)][:3]
                if sentences:
                    return sentences, follow_ups
        except ValueError:
            pass
    return [], []  # nothing checkable: the caller falls back to the rules answer (R10)


@router.post("/query", response_model=AnswerOut)
async def query(body: Question, user: User = Depends(require_role("patient")), db: AsyncSession = Depends(get_session)) -> AnswerOut:
    lang: Language = body.lang or await patient_language(db, user.id)
    scope_note = SCOPE_NOTE_BY_LANG[lang]
    examples = EXAMPLES_HI if lang == "hi" else EXAMPLES
    text = " ".join(body.question.lower().replace("’", "'").split())
    for kind, words in (("self_harm", SELF_HARM), ("emergency", EMERGENCY)):
        if _has(text, words):
            message, numbers = (URGENCY_HI if lang == "hi" else URGENCY)[kind]
            return AnswerOut(urgency=Urgency(kind=kind, text=message, numbers=numbers), scope_note=scope_note)
    for kind, words, message in REFUSALS:
        if _has(text, words):
            return AnswerOut(refusal=Refusal(kind=kind, text=REFUSALS_HI[kind] if lang == "hi" else message), scope_note=scope_note)

    code = next((c for alias, c in ALIASES if re.search(rf"\b{re.escape(alias)}\b", text)), None)
    wants_change = any(w in text for w in CHANGE_WORDS) or ("बदलाव" in text or "बदला" in text)

    cfg = get_settings()

    # The scope comes from policy before any tool runs; the question can't name another patient (R6).
    doc_ids, consent_id = await readable_scope(db, user, user.id)
    q = confirmed(user.id, doc_ids)
    since = _since(text)
    if since:
        q = q.where(Observation.observed_at >= datetime.combine(since, datetime.min.time(), UTC))
    all_by_test: dict[str, list[Observation]] = {}
    for o in await db.scalars(q.order_by(Observation.observed_at, Observation.id)):
        all_by_test.setdefault(o.analyte_code, []).append(o)
    by_test = ({code: all_by_test[code]} if code in all_by_test else {}) if code else all_by_test

    docs: list[Document] = []
    use_model = False
    if (cfg.openrouter_api_key or "").strip():
        docs_q = select(Document).where(Document.patient_id == user.id)
        if doc_ids is not None:
            docs_q = docs_q.where(Document.id.in_(doc_ids))
        docs = list((await db.scalars(docs_q.order_by(Document.created_at.desc()))).all())
        has_image = any(d.content_type in IMAGE_TYPES for d in docs[:CONTEXT_DOCS])
        # Ask the gate before decrypting anything: no file is read for a model it would refuse (R4).
        use_model = phi_allowed(cfg, "openrouter", cfg.openrouter_vision_model if has_image else cfg.openrouter_model)

    audited = False
    if use_model:
        pdf_texts, image_parts = await _load_document_context(db, user.id, docs)
        chosen_model = cfg.openrouter_vision_model if image_parts else cfg.openrouter_model
        messages = _build_openrouter_messages(
            question=body.question.strip(),
            lang=lang,
            by_test=all_by_test,
            docs=docs,
            pdf_snippets=list(pdf_texts.values()),
            image_parts=image_parts,
        )
        # The files were decrypted for the model: that is a read, logged whatever the model does.
        await audit.record(db, actor_id=user.id, patient_id=user.id, action="assistant_query", consent_id=consent_id)
        audited = True
        sentences: list[Sentence] = []
        try:
            res = await invoke_model(
                db,
                purpose="assistant_chat",
                prompt_version="openrouter-v3-vision" if image_parts else "openrouter-v3",
                payload={"messages": messages, "model": chosen_model},
                data_class="phi",
                provider="openrouter",
                model_id=chosen_model,
                transport=_default_openrouter_transport(cfg),
                settings=cfg,
            )
            sentences, follow_ups = _parse_openrouter_answer(str(res.output.get("text") or ""), _sources(all_by_test, docs, pdf_texts))
        except (GatewayBlockedError, OpenRouterError) as exc:
            # Patients get the rules answer below (R10); the reason stays in the server log.
            log.warning("assistant model call not used (%s)", type(exc).__name__)
        await db.commit()
        if sentences:
            return AnswerOut(answer=sentences, follow_ups=follow_ups, scope_note=scope_note, mode="openrouter")

    if code is None and not wants_change:
        msg = REFUSALS_HI["outside_scope"] if lang == "hi" else "I can answer questions about the test values in your reports."
        return AnswerOut(refusal=Refusal(kind="outside_scope", text=msg), follow_ups=examples, scope_note=scope_note)

    if not audited:
        await audit.record(db, actor_id=user.id, patient_id=user.id, action="assistant_query", consent_id=consent_id)
        await db.commit()

    if code is None:
        return AnswerOut(answer=_about_all(by_test, since, lang), scope_note=scope_note)
    if code not in by_test:
        not_found = (
            f"आपकी रिपोर्ट में {_label(code, 'hi')} का कोई पुष्ट परिणाम नहीं मिला।"
            if lang == "hi"
            else f"I couldn't find a confirmed {_name(code)} result in your records."
        )
        return AnswerOut(refusal=Refusal(kind="not_in_records", text=not_found), follow_ups=examples, scope_note=scope_note)
    return AnswerOut(answer=_about_one(code, by_test[code], wants_change, since, lang), scope_note=scope_note)
