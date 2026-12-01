# MediChain: Product Requirements Document

**Status:** Draft for the hackathon pitch
**Date:** 1 Dec 2026
**Companion docs:** [STATUS.md](./STATUS.md) (where the project stands today), [ROADMAP.md](./ROADMAP.md) (the detailed plan)

---

## 1. The problem

Many people in India aged 40 and above get blood tests every few months. Each report is a page of numbers, units and small print. Most people cannot tell whether a number moved in the wrong direction, and what it means over several years. Reports get lost between clinics. Each doctor visit starts from scratch, and the doctor often has no time to show the trend.

The people who feel this most are middle-aged and older patients who visit doctors often, read English slowly or not at all, and rely on family to explain their reports.

## 2. The idea

MediChain is a safe digital folder for a patient's lab reports. It:

1. reads the numbers from each report,
2. keeps them in order over time,
3. shows the trend in plain language and in charts,
4. lets the patient share chosen reports with their doctor for a set time,
5. proves that a report has not been changed since it was filed.

The longer-term vision adds AI that reads prescriptions and handwritten notes, a mobile app in local languages, and a paid service for clinics, hospitals and other institutions.

**One-line pitch:** *Every lab report you have ever had, in one safe place, explained in your language, and ready for your doctor.*

## 3. Who it is for

| Who | What they need |
|:---|:---|
| **Patients** (main audience, 40+, mostly in India) | To understand their numbers, keep their history in one place, and share it with doctors without carrying paper. |
| **Family and carers** | To help an older parent manage their reports, with permission. |
| **Doctors** | To see a patient's trend before the visit, without hunting through paper or PDFs. |
| **Institutions** (hospitals, clinics, labs, insurers, employers) | To offer their patients or staff a safer record system. They pay for access. |

---

## 4. What exists today

These features are built and work as a demo on one computer, using made-up ("synthetic") patients.

| Feature | What it does today |
|:---|:---|
| **Report reading** | Reads 9 common blood tests from typed PDF reports: HbA1c, fasting and after-meal blood sugar, creatinine, eGFR, total, HDL and LDL cholesterol, and triglycerides. It does not yet read scans or phone photos. |
| **Checking the numbers** | Marks anything unusual (wrong unit, impossible value) for the patient to confirm. Original values are kept on record. |
| **Patient dashboard** | Upload a report, check the numbers, seal it, see the HbA1c trend, share with a doctor, stop sharing at any time. |
| **Doctor view** | A doctor sees only patients who shared with them, and only the reports shared. A one-page summary shows each test's latest value, the change, and whether the lab flagged it. |
| **Encrypted storage** | Each report is locked with its own key before it is stored. |
| **Sharing with time limits** | Share all reports or chosen ones for up to 90 days. Stopping is immediate. |
| **Visitor log** | Every time someone opens a record, it is logged in a chained record that exposes any later edit. The patient can read it in plain words. |
| **Simple question answering** | Patients can ask, for example, "What was my last HbA1c?" Answers come from their own checked numbers, with a link to the source. It refuses questions about diagnosis or medicine doses. It uses fixed rules, not AI. |
| **Blockchain notary** | Sealing a report records its fingerprint on a blockchain. Anyone can later check that the report matches the sealed copy. Only the fingerprint goes on-chain, never the medical data. Currently runs on a practice chain, not a public network. |
| **One-command demo** | Starts everything needed for a live demonstration. |

**Foundation for the trend features:** the server already has a check that says whether a change between two results is bigger than normal day-to-day variation. No screen shows it yet, and the reference ranges still need checking against a published source.

---

## 5. Features we plan to add

Each feature is grouped by priority. The items marked **Owner decision** need a choice before work starts (see Section 7).

### 5.1 Trend detection and dashboard (ML)

**What:** The app reads each patient's numbers over time, learns what normal change looks like, and picks out meaningful patterns. For example, a haemoglobin value that has been slowly rising across two years. It draws these as charts and gathers them into a statistics dashboard for the whole record.

**How the patient sees it:** A plain-language note such as "Your haemoglobin has risen steadily over the last two years. Please mention this to your doctor." Every note links to the reports behind it.

**Important limits:**
- The app describes a pattern. It does not say what the pattern means for health.
- Patients see trends and notes. They do not get predictions of future illness.
- Every pattern is a *signal with evidence*, never a verdict.
- **Owner decision:** Our project rules say we must not build patient-facing risk predictions. A "rising value" note is a trend note, not a prediction, but the wording must be cleared by a clinician before any patient sees it. Until then, these notes go to doctors only.

### 5.2 Statistics dashboard

A page for each patient, and a summary for doctors, showing:
- every test over time,
- how many reports and tests are on record,
- which values were flagged by the lab,
- which values changed beyond normal variation.

It is designed to be read at a glance, with one main action per screen.

### 5.3 AI reading of prescriptions, lab reports and handwritten notes (OCR)

**What:** Reads photos, scans and handwritten doctor notes, not just typed PDFs, and turns them into structured data the app can check.

**Safety rules:**
- Every value the reader extracts is shown back to the patient or doctor for confirmation before it is saved.
- Anything unclear is flagged, not guessed.
- Handwritten content is treated as low-confidence until a person confirms it.

This is the largest technical step, and it is planned to come after the simpler reader is proven.

### 5.4 Secure sign-in and doctor roles (JWT and RBAC)

- **Secure sign-in tokens (JWT):** a standard, time-limited login pass, so a session can be ended and access expires automatically.
- **Role-based access (RBAC):** each user has a role (patient, family member, doctor, clinic administrator, MediChain admin), and each role sees only what it needs.
- **Doctors** sign up with their real government medical registration number. The app checks the number, and in future it will link directly to the national medical council's register.

### 5.5 Encrypted decentralised storage (IPFS)

**What:** Store the encrypted report bundles on a decentralised file network (IPFS), instead of a single company server.

**Why:** No single server holds everything, and a copy of the data can survive if one provider fails.

**How it stays private:** Data is encrypted before it leaves the phone or computer. The network only ever stores scrambled bytes. Only the patient, and people the patient authorises, hold the keys.

**Note on the wording:** This is storage, not blockchain. Cryptography keeps the data private, and the blockchain notary continues to prove integrity separately. The earlier idea of "ARPANET IBFS" appears to mean IPFS (InterPlanetary File System); ARPANET was an early research network and is not a storage system. We have assumed IPFS. **[VERIFY with team]**

### 5.6 Blockchain identity and gas optimisation

**What was asked:** Keep each patient's identity safe on-chain, with no transaction cost, so the system is cheap to run.

**What is possible:** Blockchain writes always cost something, but the cost can be kept very low. The practical method is to batch many records into one transaction, and to store only a scrambled identifier on-chain, never a name or identity. Reads from the chain should happen on our side, not on every page load.

**Owner decision:** Our project rules say no identities go on-chain. A scrambled identifier is a *commitment*, not an identity, and that fits the rules, but this needs review before it is built. The phrase "not a transaction" should be read as "no per-patient fee", which is achieved through batching.

### 5.7 Blockchain notary (kept as it is)

The existing notary continues as it is: fingerprints of sealed reports are recorded on a blockchain, with batching added later so many reports share one transaction. Move from the practice chain to a public test network, then to a live network, once the partner lab and hosting are in place.

### 5.8 Mobile app

- The current website becomes a native mobile app (Android and iOS) in a later phase.
- The mobile app is the main product for patients. The website stays for doctors and clinics.
- Large text, high-contrast mode and simple one-thumb navigation are required for the target audience.

### 5.9 Multilingual support

- Start with **English and Hindi**.
- Add the most-used regional languages in later phases, based on where clinics are.
- Language covers the screens, the trend notes and the assistant's answers. Medical terms keep a plain-language explanation.
- Numbers and units are checked for each language and region.

### 5.10 Business model: institutions pay

| Customer | What they pay for | Notes |
|:---|:---|:---|
| **Hospitals and clinic chains** | A licence for their patients to use the mobile app and their doctors to use the doctor view. | Main revenue. Price per clinic or per active patient, to be decided. |
| **Labs** | A licence to issue signed reports (once lab signatures are built). | Adds trust for patients and doctors. |
| **Employers and insurers** | Access for their members or staff, for preventive check-ups. | Later phase, subject to privacy review. |
| **Patients** | Free to use for the basic features. | Free tier keeps the audience growing. **[VERIFY]** |

**Price points, revenue figures and market size are not included here.** They must come from real conversations with clinics and labs, not guesses. [VERIFY]

### 5.11 Doctor verification

- Doctors enter their government medical registration number at sign-up.
- Until an automatic register check exists, an admin reviews each new doctor.
- The plan is to link to the national medical council register when the product goes live.

---

## 6. Principles that do not change

These apply to every feature above, and are already part of the project's rules.

1. **Patient data stays protected.** Every read of a record is checked against an access policy and logged.
2. **No real patient data until the product is safe to use.** Demos use made-up patients.
3. **No diagnosis, no medicine doses, no drug-interaction advice, and no predictions of future illness.** These are ruled out for good.
4. **Numbers come from plain code, not from AI.** AI may explain a number, but it may not invent one.
5. **Every AI answer cites its source,** and anything doubtful is hidden rather than shown.
6. **A person confirms anything doubtful** before it is saved to a record.
7. **Clinician-only features stay clinician-only** until a clinician has signed off that they are safe for patients.

---

## 7. Decisions needed from the owners

| # | Question | Our suggested default |
|:---|:---|:---|
| 1 | Can patients see trend notes, or only doctors? | Doctors only, until clinical sign-off. |
| 2 | Is "ARPANET IBFS" meant to be IPFS? | Assume IPFS. |
| 3 | Can a scrambled patient identifier go on-chain? | Yes, as a commitment, with batching, after review. |
| 4 | Sign-in by phone code, email, or both? | Phone code, with email as backup. |
| 5 | How is a doctor's registration checked? | An admin reviews each one for now. |
| 6 | Who pays first: hospitals, labs, or insurers? | Hospitals and clinic chains. |
| 7 | Is there a partner lab? | Not yet. Use a clearly labelled demo lab. |
| 8 | Which language comes after Hindi? | Decide with the first partner clinic's patients. |

---

## 8. Phases

| Phase | Goal | Includes |
|:---|:---|:---|
| **Now (demo)** | Prove the idea works on one computer. | Current features in Section 4. |
| **Phase 1: Real users** | Real patients and doctors can sign in safely. | Secure sign-in and roles (5.4), doctor checks, sharing by code, hosting in India. |
| **Phase 2: Insight** | The app explains trends. | Trend detection and dashboard (5.1, 5.2), checked against clinician sign-off. |
| **Phase 3: Reach** | Easier to use, in more languages. | Mobile app (5.8), Hindi and regional languages (5.9), reading photos and scans (5.3). |
| **Phase 4: Scale** | Institutions pay and the system runs cheaply. | Institution licences (5.10), encrypted decentralised storage (5.5), batched blockchain notary (5.6, 5.7), lab signatures. |

---

## 9. Risks

| Risk | Why it matters | What we do |
|:---|:---|:---|
| **No proof of demand** | No patient, doctor or lab interviews have happened yet. This is the largest risk. | Interview patients, doctors and at least one lab before building Phase 2. |
| **Wrong trend wording** | A misread trend could frighten or reassure a patient wrongly. | Clinician sign-off; doctors-only first. |
| **OCR errors** | A misread number could lead to a wrong decision. | Human confirmation of every extracted value. |
| **Privacy law** | Medical data in India is regulated (DPDP Act). | Privacy review before any real patient data. |
| **Reference ranges** | Normal ranges for trends are placeholders today. | Check against a published source (EFLM). |
| **Blockchain cost** | Per-record fees could make the product expensive. | Batching; reads from our own database. |

---

## 10. Words used in this document

| Word | Meaning |
|:---|:---|
| **Blockchain** | A shared record kept by many computers. Entries can be added but not changed. |
| **Fingerprint (hash)** | A short code made from a file. Change one character and the code changes completely. |
| **Encryption** | Scrambling data so only a key-holder can read it. |
| **IPFS** | A network where files are stored across many computers, found by their fingerprint. |
| **JWT** | A time-limited digital login pass. |
| **RBAC** | Role-based access: each role sees only what it needs. |
| **OCR** | Software that reads text from photos and scans. |
| **ML (machine learning)** | Software that learns patterns from many examples. |
| **HbA1c** | A blood test showing average blood sugar over about three months. |
| **Haemoglobin** | The protein in red blood cells that carries oxygen. A common blood test. |
| **Synthetic data** | Made-up patients and results. |
