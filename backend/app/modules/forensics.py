"""TS-1 PDF structural forensics (AI Plan 05 §2, AI Rule R7).

Inspects raw PDF structure for editing indicators and returns non-verdict signals with
concrete evidence. Never claims tampering as fact."""

import re
from datetime import datetime

_EDITORS = (
    "ilovepdf",
    "smallpdf",
    "sejda",
    "pdfelement",
    "photoshop",
    "foxit",
    "acrobat",
    "libreoffice",
    "canva",
    "pdfescape",
)

_PDF_DATE = re.compile(rb"D:(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})")
_META_FIELD = {
    "producer": re.compile(rb"/Producer\s*\(([^)]{1,200})\)"),
    "creator": re.compile(rb"/Creator\s*\(([^)]{1,200})\)"),
    "creation_date": re.compile(rb"/CreationDate\s*\(([^)]{1,64})\)"),
    "mod_date": re.compile(rb"/ModDate\s*\(([^)]{1,64})\)"),
}


def _parse_pdf_date(raw: bytes) -> datetime | None:
    m = _PDF_DATE.search(raw)
    if not m:
        return None
    try:
        vals = [int(g) for g in m.groups()]
        return datetime(vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])
    except ValueError:
        return None


def analyze_pdf(data: bytes) -> list[dict]:
    """Return structural editing signals with evidence for an unsigned PDF."""
    signals: list[dict] = []

    eof_positions = [m.start() for m in re.finditer(rb"%%EOF", data)]
    if len(eof_positions) > 1:
        signals.append(
            {
                "code": "multiple_eof_markers",
                "label": "File has incremental updates appended after initial export",
                "evidence": {"eof_count": len(eof_positions), "offsets": eof_positions[:10]},
            }
        )

    meta: dict[str, str] = {}
    for key in ("producer", "creator"):
        m = _META_FIELD[key].search(data)
        if m:
            meta[key] = m.group(1).decode("latin-1", errors="replace").strip()

    matched_tools = [
        tool
        for tool in _EDITORS
        if any(tool in val.lower() for val in meta.values())
    ]
    if matched_tools:
        signals.append(
            {
                "code": "editing_software_metadata",
                "label": "PDF metadata names an editing tool",
                "evidence": {**meta, "matched": matched_tools},
            }
        )

    c_match = _META_FIELD["creation_date"].search(data)
    m_match = _META_FIELD["mod_date"].search(data)
    if c_match and m_match:
        c_dt = _parse_pdf_date(c_match.group(1))
        m_dt = _parse_pdf_date(m_match.group(1))
        if c_dt and m_dt and (m_dt - c_dt).total_seconds() > 3600:
            signals.append(
                {
                    "code": "mod_after_creation",
                    "label": "Modification timestamp is more than an hour after creation",
                    "evidence": {
                        "creation_date": c_match.group(1).decode("latin-1", errors="replace"),
                        "mod_date": m_match.group(1).decode("latin-1", errors="replace"),
                    },
                }
            )

    annots = re.findall(rb"/Subtype\s*/(FreeText|Redact|Stamp|Square|Ink)\b", data)
    if annots:
        signals.append(
            {
                "code": "annotation_overlay",
                "label": "Contains overlay or redaction annotations",
                "evidence": {"subtypes": sorted({a.decode("latin-1") for a in annots})},
            }
        )

    return signals
