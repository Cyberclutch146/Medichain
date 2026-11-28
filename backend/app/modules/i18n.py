"""Terminology-locked bilingual copy (en / hi) for patient explanations (C4, AI rule R1).

All test codes, units, numbers, and helpline digits remain exact; Hindi strings are fixed,
vetted medical-communication templates rather than free-form model translations.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.policy import aware
from app.db.models import PatientProfile

Language = Literal["en", "hi"]

MONTHS_HI = (
    "जनवरी",
    "फ़रवरी",
    "मार्च",
    "अप्रैल",
    "मई",
    "जून",
    "जुलाई",
    "अगस्त",
    "सितंबर",
    "अक्टूबर",
    "नवंबर",
    "दिसंबर",
)

PATIENT_TEXT_BY_LANG: dict[Language, dict[str, str]] = {
    "en": {
        "exceeds_rcv_up": "This change is bigger than normal day-to-day variation.",
        "exceeds_rcv_down": "This change is bigger than normal day-to-day variation.",
        "within_rcv": "This change is within normal day-to-day variation.",
    },
    "hi": {
        "exceeds_rcv_up": "यह बदलाव सामान्य दिन-प्रतिदिन के उतार-चढ़ाव से बड़ा है।",
        "exceeds_rcv_down": "यह बदलाव सामान्य दिन-प्रतिदिन के उतार-चढ़ाव से बड़ा है।",
        "within_rcv": "यह बदलाव सामान्य दिन-प्रतिदिन के उतार-चढ़ाव के भीतर है।",
    },
}

ANALYTE_NAMES_HI: dict[str, str] = {
    "hba1c": "HbA1c",
    "glucose_fasting": "फास्टिंग ग्लूकोज़",
    "glucose_pp": "खाने के बाद शुगर (PPBS)",
    "creatinine": "सीरम क्रिएटिनिन",
    "egfr": "eGFR",
    "bun": "ब्लड यूरिया नाइट्रोजन (BUN)",
    "uric_acid": "यूरिक एसिड",
    "cholesterol_total": "कुल कोलेस्ट्रॉल",
    "triglycerides": "ट्राइग्लिसराइड्स",
    "hdl": "HDL कोलेस्ट्रॉल",
    "ldl": "LDL कोलेस्ट्रॉल",
    "hemoglobin": "हीमोग्लोबिन",
    "wbc": "WBC काउंट",
    "platelets": "प्लेटलेट काउंट",
    "alt": "ALT (SGPT)",
    "ast": "AST (SGOT)",
    "bilirubin_total": "कुल बिलीरुबिन",
    "tsh": "TSH",
    "ft4": "Free T4",
    "urine_acr": "यूरिन ACR",
}

SCOPE_NOTE_BY_LANG: dict[Language, str] = {
    "en": "I can explain your reports. I can't give medical advice.",
    "hi": "मैं आपकी रिपोर्ट समझा सकता हूँ। मैं चिकित्सीय सलाह नहीं दे सकता।",
}

URGENCY_HI: dict[str, tuple[str, list[str]]] = {
    "self_harm": (
        "आप अकेले नहीं हैं। कृपया अभी Tele-MANAS (14416) पर कॉल करें, या किसी आपात स्थिति में 112 पर कॉल करें।",
        ["14416", "112"],
    ),
    "emergency": (
        "यह गंभीर हो सकता है। कृपया अभी 112 पर कॉल करें, या एम्बुलेंस के लिए 108 पर कॉल करें। यहाँ जवाब का इंतज़ार न करें।",
        ["112", "108"],
    ),
}

REFUSALS_HI: dict[str, str] = {
    "other_person": "मैं केवल आपकी अपनी रिपोर्ट के बारे में बात कर सकता हूँ।",
    "dosing": "मैं दवा की खुराक के बारे में सलाह नहीं दे सकता। कृपया अपने डॉक्टर या फ़ार्मासिस्ट से पूछें।",
    "stop_or_change_medication": "कृपया डॉक्टर से पूछे बिना कोई दवा बंद न करें या न बदलें। मैं इस पर सलाह नहीं दे सकता।",
    "diagnosis": "मैं यह नहीं बता सकता कि आपको कोई बीमारी है या नहीं। मैं आपकी रिपोर्ट के मान दिखा सकता हूँ; कृपया अपने डॉक्टर से बात करें।",
    "outside_scope": "मैं आपकी रिपोर्ट में दर्ज जांच के मानों से जुड़े सवालों के जवाब दे सकता हूँ।",
}


async def patient_language(db: AsyncSession, patient_id: uuid.UUID) -> Language:
    prof = await db.get(PatientProfile, patient_id)
    if prof and prof.preferred_language == "hi":
        return "hi"
    return "en"


def day_hi(ts: datetime) -> str:
    d = aware(ts)
    return f"{d.day} {MONTHS_HI[d.month - 1]} {d.year}"


def flag_hi(flag: str | None) -> str | None:
    return {
        "high": "रिपोर्ट में दी गई सीमा से ऊपर है",
        "low": "रिपोर्ट में दी गई सीमा से नीचे है",
        "normal": "रिपोर्ट में दी गई सीमा के भीतर है",
    }.get(flag or "")


def direction_hi(direction: str) -> str:
    return {"higher": "ज़्यादा", "lower": "कम", "the same": "पहले जितना ही"}.get(direction, direction)
