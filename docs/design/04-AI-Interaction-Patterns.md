# Design Plan 04 — AI Interaction Patterns

> **Version:** 1.0 · **Date:** 18 November 2026 · **Status:** Proposed; §5–§6 implemented for the rules-only patient assistant on the dashboard
> **Applies to:** every surface that shows model-derived content — extraction review, summaries, significance lines, clinician brief, assistant, translation, voice, forensic signals, anomaly alerts, consent drafting
> **Pairs with:** [AI/ML Strategy rules R1–R10](../ai-ml/00-AI-ML-Strategy-and-Roadmap.md#2-design-rules-for-every-ai-feature) · [Design 02 components](./02-Design-System-v2-Implementation-Plan.md#52-domain-components-componentsdomain) · [Design 03 motion](./03-Motion-and-Animated-Components-Plan.md#52-domain-components)

---

## 0. Principles

1. **Provenance before polish.** Users should always be able to answer "where did this come from?" in one tap.
2. **Verified before visible.** Generated text appears only after it passes verification — nothing is shown and then retracted.
3. **Honest uncertainty, in words.** Use plain verbal states ("Please check this number") rather than percentages; precise-looking scores invite misplaced precision `[FACT: secondary research]`.
4. **The human decides.** AI proposes values, drafts, and signals; people confirm, grant, revoke, and diagnose.
5. **AI is labelled, not decorated.** No sparkle ✨ icons, gradient "AI" badges, robot avatars, or persona names. A small text label and a provenance line are enough.
6. **Calm under failure.** Refusals, fallbacks, and mismatches are as composed as successes — and always offer a next step.

---

## 1. Provenance Line

**When:** under any generated summary, explanation, brief narrative, or translated block.

```
Written from 3 verified reports · Generated · About this
```

| Part | Rule |
|:---|:---|
| Source count | Links to a sheet listing the source documents with their SealBadge levels |
| "Generated" | Plain text label in `text.subtle`; optional small glyph in `color.ai.provenance` (counts toward the 5% accent budget) |
| "About this" | Disclosure: what the AI did, what it didn't do, last updated time, "Report a problem" |

**Don't:** "✨ AI Insight", "Powered by AI", coloured AI banners, robot icons.

---

## 2. Citation Chips & Source Crop

**When:** every sentence of an assistant answer or clinician brief; every extracted value in review.

```
Your HbA1c was 7.4% on 4 Sep 2026. [City Dx · p1]
```

- Chip text: short source name + page; accessible name: "Source: City Diagnostics report, 4 September 2026, page 1".
- Activation opens `SourceCropViewer` with the exact bbox outlined (outline draws once — Design 03 §5.2).
- Chips are real links (keyboard focusable, visible focus), never tooltips only.
- A chip appears **with** its sentence (sentence-buffered streaming); no "citations loading" placeholders.

---

## 3. Confidence & Review ("Check Answers" pattern)

Adapts the GOV.UK *check answers* pattern for extraction confirmation.

```
┌──────────────────────────────────────────────────────────────┐
│  Check these values from your City Diagnostics report         │
│                                                               │
│  HbA1c                 7.4 %        Read clearly        ✓     │
│  Fasting glucose       128 mg/dL    Read clearly        ✓     │
│  Serum creatinine      1.3 mg/dL    ⚠ Please check     [Fix] │
│     We read this two ways. Is it 1.3 or 13?   [source crop]   │
│                                                               │
│  2 of 3 values look right.                                    │
│  [ Confirm all values ]          Something's wrong? Fix it    │
└──────────────────────────────────────────────────────────────┘
```

| State | Label | Visual | Behaviour |
|:---|:---|:---|:---|
| Auto-accepted (`p ≥ τ`, no rules) | **Read clearly** | `text.subtle`, check icon | Still editable |
| Needs review | **Please check** + reason sentence (from review reason codes, [AI Plan 01 §3.1](../ai-ml/01-Document-Intelligence-v2.md#31-review-reason-codes)) | Amber left rule + caution icon + text | Focus lands on first row needing review |
| Blocking (identity, critical) | **Confirm this is your report** | Inline notice above table | Confirm button disabled until acknowledged |
| Corrected by user | **You corrected this** | Small "edited" tag; original value in history | — |

- **Never** show numeric confidence (e.g. "87%") to patients. Clinicians may see a calibrated score in an "Extraction details" disclosure.
- Batch confirm is allowed only when no blocking reason is open.

---

## 4. Significance Line (statistical, not judgemental)

**When:** under the hero trajectory and in compare views ([AI Plan 02 LB-1](../ai-ml/02-Longitudinal-Biomarker-Intelligence.md#lb-1--reference-change-value-rcv-significance-t2-patient-wording-t1-safe)).

```
7.4 %   HbA1c · 4 Sep 2026
Down from 8.0 % in March.
This change is bigger than normal day-to-day variation.  About this ▸
```

- The lab's own flag (e.g. "Above target range") always outranks the significance line visually.
- "About this" explains in two sentences: "Every test result varies a little from day to day and from machine to machine. We compare the size of your change with that normal variation."
- Banned words on patient surfaces: *better, worse, improving, worsening, risk, dangerous, healthy, unhealthy* (lint-checked in templates).

---

## 5. Streaming Answers (Assistant & Clinician Query)

| Phase | UI |
|:---|:---|
| Submitted | Question echoed; single status line: "Checking your reports…" |
| Tool progress | Status line updates with *non-PHI* step names: "Looking at your HbA1c results…" |
| Verified sentence ready | Sentence fades in with its citation chips (Design 03 §5.2) |
| Complete | Follow-up suggestions (max 3) as quiet text buttons |
| Fallback | "I couldn't check this answer against your reports, so I won't show it. You can open your reports directly." + link |
| Cancel | "Stop" quiet button during generation; focus returns to input |

- `aria-live="polite"` region announces **each completed sentence once**, not token-by-token.
- No fake typewriter effect; no "AI is thinking" animated dots loop beyond 3 cycles.

---

## 6. Refusals

| Class | Copy (patient) | Next step offered |
|:---|:---|:---|
| Dosing | "I can't advise on medicine doses. Dr. Rao can help with that." | "Add to my questions for Dr. Rao" |
| Diagnosis | "I can't tell you what condition you have. I can show what your reports say." | "Show my latest results" |
| Stop/change medication | "Please don't change your medicines without your doctor." | "Add to my questions" |
| Other person | "I can only look at reports in your own records." | — |
| Not in records | "I couldn't find that in your reports." | "Add a report" |

Tone: kind, specific, one sentence + one action. Never apologise repeatedly; never lecture.

---

## 7. Translation & Voice

**Translation toggle** (on any translated block):

```
आपका HbA1c (तीन महीने की औसत शुगर) 4 सितंबर 2026 को 7.4% था।
अनुवादित · मूल देखें (Translated · show original)
```

- Block carries `lang="hi"`; toggle swaps in place (no navigation); preference remembered.
- Numbers remain as printed on the report.

**Voice input:**

```
[🎤 Hold to speak]   →   "मेरा पिछला शुगर टेस्ट कब हुआ था?"   [Edit]  [Send]
```

- Transcript always editable before sending; numbers in transcripts are highlighted for confirmation.
- Voice never completes consent or confirmation actions; a tap is always required.

---

## 8. Urgency Card (red-flag escalation)

Adapted from NHS *care cards* (non-urgent / urgent / immediate action).

```
┌─ IMMEDIATE ACTION REQUIRED ─────────────────────────────────┐
│  Chest pain can be serious.                                  │
│  Call 112 now.                                               │
│  [ Call 112 ]                                                │
│  This app can't help with emergencies.                       │
└──────────────────────────────────────────────────────────────┘
```

| Level | Header text | Colour token | Use |
|:---|:---|:---|:---|
| Immediate | "Immediate action required" | `status.critical` (header bar, white text ≥ 4.5:1) | Emergency symptoms |
| Urgent | "Speak to a doctor today" | `status.caution` | Concerning but non-emergency |
| Routine | "Mention this at your next visit" | `text.subtle` border | Informational |

- Appears instantly (no animation), receives focus, and is announced with `role="alert"` (immediate only).
- Uppercase header is the **one permitted exception** to the "no uppercase eyebrows" rule because it follows a recognised health-service convention for emergencies — documented in DESIGN.md.

---

## 9. Trust Ladder & "Checks We Ran"

Receipt drawer section for every document ([AI Plan 05 §2–3](../ai-ml/05-Trust-Safety-and-Security-ML.md#2-trust-ladder-how-signals-combine-in-the-ui)):

```
Checks we ran
✓ Unchanged since you added it (sealed 4 Sep 2026, 10:14)
⚠ Edited before upload?  This file was saved by a PDF editor after it was created.
○ Not signed by the lab. Only a lab's digital signature proves where a report came from.

What this can and can't prove ▸
```

- Signals use "?" phrasing when evidence is indirect; never "fake" or "forged".
- The limitations disclosure is mandatory whenever a level-2 or level-3 badge is shown.

---

## 10. Anomaly Alerts (access transparency)

```
Unusual access
Dr. Rao's account opened 14 of your reports at 2:10 AM.
[ Stop sharing ]   This was expected
```

- One sentence of explanation using the top contributing feature(s); no scores.
- "Stop sharing" is the primary action (destructive styling) and revokes immediately; "This was expected" is quiet and records feedback.
- Rate-limited (AI Plan 05 TS-3) so alerts stay meaningful.

---

## 11. Natural-Language Consent Drafting

```
You said: "Share my sugar reports with Dr. Rao for a week"

We've filled this in. Please check before sharing.
  Who         Dr. Arvind Rao, Fortis (shared with before)
  What        HbA1c and glucose results — 6 reports
  How long    7 days (until 25 Nov 2026)
  Why         Consultation

[ Share ]   Change something
```

- Drafts always land in the standard GrantDialog with every field visible and editable.
- Ambiguity produces a choice ("Which Dr. Rao?"), never a guess.

---

## 12. Insufficient-Data & Fallback States

| Situation | Copy |
|:---|:---|
| < 3 results for a trend | "Not enough results yet to describe a trend. Add more reports to see one." |
| Different labs | "These results came from different labs, so small differences may not be meaningful." |
| Brief fallback | Clinician sees a template brief with "Narrative unavailable — showing verified facts only." |
| Translation failed | English shown with "Translation unavailable right now." |
| Model offline | Feature hidden or deterministic version shown; never a spinner that never ends |

---

## 13. Feedback Capture

- **"Report a problem"** link in every "About this" disclosure → short form (what's wrong: wrong number / wrong source / confusing / other).
- Corrections in review are the primary feedback signal; no thumbs-up/down on clinical content (encourages popularity over correctness).
- Feedback is linked to `model_run_id`, never to free-text PHI in analytics (TS-5).

---

## 14. Clinician Brief Layout

```
┌ Asha Sharma · 44 F · Access until 25 Nov (consultation) ───────────────┐
│ New since 4 Sep: 1 report (City Diagnostics, 12 Nov)                    │
├ What changed ───────────────────────────────────────────────────────────┤
│ HbA1c fell from 8.0% (18 Mar) to 7.4% (4 Sep), beyond RCV. [2 sources]  │
│ Creatinine 1.3 mg/dL on 4 Sep, flagged high by the lab. [1 source]      │
│ Metformin 500 mg 1-0-1 since 12 Jan 2026. [Rx]                           │
│ Written from 6 verified reports · Generated · Verified ✓                │
├ Key results ────────────────────────────────────────────────────────────┤
│ Analyte      Latest     Δ        RCV      Flag   Trend      Source      │
│ HbA1c        7.4 %      −0.6     beyond   H      ╲_         City p1     │
│ Creatinine   1.3 mg/dL  +0.1     within   H      ─╱         City p1     │
├ Medications ─── timeline strip aligned to results axis ─────────────────┤
├ Report integrity ── 5 × Verified from issuer · 1 × Unchanged since added│
├ Gaps ── UACR: last 2 Aug 2025 (interval 12 months) ─────────────────────┤
└ Non-diagnostic summary of patient-held records · Brief ID b_91f…       ┘
```

- Dense-but-calm: tables over prose; one narrative block; no charts larger than sparklines except on demand.
- "Verified ✓" refers to the brief verifier status; fallback briefs show "Facts only".

---

## 15. Copy Checklist (all AI surfaces)

- [ ] Sentence ≤ 20 words (patient), ≤ 30 words (clinician).
- [ ] No evaluative health words on patient surfaces (see §4 list).
- [ ] Every number has a unit and a date.
- [ ] Every generated block has a provenance line.
- [ ] Every refusal has a next step.
- [ ] Every uncertain signal uses "?" or "may", never an accusation.
- [ ] Hindi copy reviewed by a native-speaking clinician.

---

## 16. Accessibility Checklist

- [ ] Live regions announce completed sentences/results once; urgency uses `role="alert"`.
- [ ] Citation chips and source crops are keyboard-operable with descriptive accessible names.
- [ ] Status never conveyed by colour alone (icon + text on every state).
- [ ] Focus moves predictably: to first review row, to urgency card, back to input after cancel.
- [ ] Translated blocks carry correct `lang`; voice controls have text alternatives.
- [ ] All patterns tested with NVDA + Chrome and TalkBack + Chrome (Android, the primary platform for Indian users).
