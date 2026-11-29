# MediChain: where the project stands

> **As of 28 Nov 2026** (`master` at `a3a83e4`). Written in plain English for anyone, technical or not.
> The AI parts were rechecked against the code on 29 Nov 2026; other rows may lag behind it.
> The technical details are in [TECHNICAL.md](./TECHNICAL.md); the plans and the reasons behind them are in [ROADMAP.md](./ROADMAP.md).

---

## 1. In one paragraph

MediChain is a safe online folder for medical test reports. It reads the numbers out of each report, shows how they change over time, and lets a patient share chosen reports with a doctor for a set number of days, with a record of every time anyone looks. A small blockchain program acts as a public notary: it proves a report hasn't been changed since it was sealed, without putting any medical information online.

**Where it is today:** the whole journey works end to end **as a demo on one computer**, with made-up ("synthetic") patients. It is **not ready for real patients**: there is no real sign-in, nothing is hosted online, and the AI features that exist are switched off by default and not yet safety-tested.

---

## 2. What works today

| Part | Status | What it means in plain words |
|:---|:---|:---|
| **Website front page** | ✅ Built | Explains the product: the folder-to-record story, how sealing works, the doctor's one-page brief, and what the ledger can and cannot see. |
| **Patient dashboard** | ✅ Built | Upload a report, check the numbers, seal it, see the HbA1c (blood sugar) trend, share with a doctor, stop sharing, and read who looked. |
| **Checking the numbers** | ✅ Built | The app reads values from the report. Anything odd (a wrong unit, an impossible number) is marked for the patient to fix. Fixes keep the old value on record. A report can't be sealed until everything marked is checked. |
| **Doctor's view** | ✅ Built | A doctor sees only patients who shared with them, and only what was shared. A one-page summary shows each test's latest value, the one before, the change, and whether the lab flagged it. Every number opens the original report at the right page. |
| **Locked storage** | ✅ Built | Each report is locked with its own key before it is stored. |
| **Sharing** | ✅ Built | Share all reports or chosen ones, for up to 90 days. Stopping is immediate. |
| **Visitor log** | ✅ Built | Every look at a record is written to a log that is chained together, so a deleted or edited entry would be noticed. The patient sees it in plain words. |
| **"Ask about your results"** | ✅ Built (simple) | Patients can ask questions like "What was my last HbA1c?" or "What changed since March?". Answers come from their own checked numbers, with a link to the source. It refuses questions about diagnosis or medicine doses, and points to emergency care when a question sounds urgent. By default it uses fixed rules, **not AI**. An optional AI answer mode exists (see "AI features" below). |
| **"Is this change real?"** | ✅ Built in the server only | The server can say whether a change between two results is bigger than normal day-to-day variation. **No screen shows it yet**, and it uses sample numbers that still need checking. |
| **Blockchain notary** | ✅ Built on a practice chain | Sealing a report records its scrambled fingerprint on a local practice blockchain. The program on the blockchain (the "contract") was upgraded to version 2 on 28 Nov 2026, so it can later seal many reports in one go. **It isn't on a public network yet.** |
| **Saving on blockchain calls** | ✅ Built | Services that connect apps to a blockchain limit how many requests they accept. The server now counts its requests, stays under a limit and skips repeat lookups. |
| **One-command demo** | ✅ Built | Typing `med` starts everything: the practice blockchain, the server, sample data and the website. |
| **Automatic checks** | ✅ Partly | About 230 automatic tests exist: 18 for the blockchain program, 136 for the server and 76 for the website. On GitHub, the blockchain and server tests are set to run on every change, but that setup has never been seen running successfully. The website tests still run only by hand. |

**Reading reports has limits.** It works only on typed PDFs, not scans or phone photos, and only for 9 common tests: HbA1c, fasting and after-meal blood sugar, creatinine, eGFR, total, HDL and LDL cholesterol, and triglycerides.

---

## 3. What isn't built yet

### Before real patients can use it

| Missing | In plain words | Why it matters |
|:---|:---|:---|
| **Real sign-in** | Accounts with a phone or email login and a one-time code | Today there are two fixed test accounts; anyone could pretend to be them |
| **Patient and doctor profiles** | Date of birth, sex and language for patients; registration number and checks for doctors | Some test ranges depend on age and sex; patients need to know a "doctor" is real |
| **Finding your doctor** | Share by a doctor's code or QR, not by an internal ID | Today sharing needs an ID a patient could never know |
| **Hosting** | Run it on secure servers in India, not a laptop | Nobody else can use it yet |
| **Key vault** | Keep the master key in a guarded service | If that key leaked, every stored report could be unlocked |
| **Backups, limits and monitoring** | Regular copies, caps on misuse, alerts when things break | A crash must not lose medical history |
| **Privacy-law readiness** | Follow India's data law (DPDP): notices, export your data, delete your account, breach reporting | Legal requirement |
| **Security review** | An outside company tries to break in | Expected before real data |

### The features that make MediChain different

| Missing | In plain words |
|:---|:---|
| **Lab-signed reports** | Labs put a digital seal on reports, proving where a report came from, not just that it wasn't changed afterwards |
| **Honest seal labels** | Five clear states, from "Verified from City Diagnostics" to "Doesn't match the sealed copy", instead of a single "verified" badge that can over-claim |
| **"Is this change real?" on screen** | Show the server's existing check on the patient's chart and the doctor's summary, with checked figures |
| **Doctor's pre-visit page** | One page, "what's new since last visit", with every number linked to its source, printable as a PDF |
| **Alerts when someone looks** | A message each time a doctor opens a report, plus a daily stamp of the visitor log on the blockchain |
| **Share at the clinic desk** | The doctor shows a QR code; the patient scans it and picks reports and days |
| **Family and carers** | A parent or carer can manage someone else's records with permission |

### The rest of the blockchain plan

| Missing | In plain words |
|:---|:---|
| **Check it yourself** | A "Check this report" button that fingerprints the file and reads the blockchain **in your own browser**, so you don't have to trust our server |
| **No blockchain reads on page load** | Pages read our database instead, so a busy page can't use up the blockchain request allowance |
| **Batch sealing** | Seal many reports in one blockchain transaction using a "family tree" of fingerprints (a Merkle tree), done in the background so nobody waits |
| **Proof receipts** | Each report's receipt shows its place in the batch, checkable offline |
| **A public network** | Move from the practice chain to Polygon's free public test network (Amoy), then a real one |

### AI features

**Built but switched off by default:** reading scans through an outside service, an AI check that an upload is a medical document, and AI answers in "Ask about your results". By default none of them may receive patient files. Turning one on and approving its provider **sends patient files to that company**. None has the safety test set our rules require, so they are not ready for real patients.

**The plan,** where each needs safety tests first (some basic versions may already exist in code):

- reading scans and phone photos;
- more test types, with standard medical codes;
- an AI-written summary for the doctor, where every sentence names its source and wrong numbers are blocked;
- a smarter assistant;
- answers in Hindi;
- spotting reports that were edited before upload;
- flagging unusual access.

None of these may diagnose, suggest doses or predict illness. That is ruled out for good.

### Look and feel

The website already has one consistent look. Still to do:

- the animated "seal" moment when a report is checked;
- Hindi text and fonts;
- a rebuilt design system with shared components;
- showing the real dashboard on the front page.

### Not code at all, and the biggest gap

**Proof that someone needs this and will pay.** There have been no patient or doctor interviews, no partner lab or clinic, and no pricing yet. The project's own review says this is the largest risk, bigger than any technical one.

---

## 4. Suggested order of work

1. **Make it usable by real people:** run all tests automatically, then real sign-in, profiles, doctor checks, and sharing by code.
2. **Make the proof honest and cheap:** "check it yourself" in the browser, batch sealing, then the public test network.
3. **Build what makes it different:** significance on screen, the doctor's pre-visit page, alerts, honest seal labels, lab signatures (needs a partner lab).
4. **Get it online safely:** hosting in India, key vault, backups, privacy-law work, security review.
5. **Then AI,** one feature at a time, each with its own safety tests.

Alongside all of this: talk to patients, doctors and at least one lab.

---

## 5. Known problems and things to check

| Item | Detail |
|:---|:---|
| Sample figures | The "normal variation" figures for each test are placeholders. Check them against a published source (the EFLM database) before showing them to anyone. |
| Same lab or not | The app doesn't yet record which lab produced a result, so it can't say whether two results are fairly comparable. |
| Public network fees | The minimum fee for Polygon's test network (Amoy) isn't confirmed. The code assumes 30 gwei; check it before going live there. |
| Restarting the practice chain | If you restart it on its own, restart the server too. With more than about 40 sealed reports (an estimate), `med` may time out while re-sealing them. |
| CI never seen running | The GitHub checks are set up but no successful run has been confirmed. Check the **Actions** tab. |
| Next.js upgrade | Two small fixes are needed when moving to Next.js 16: image quality settings, and removing a temporary security pin for one package. |
| Photo credit | The photographer of the front-page photograph hasn't been confirmed. |
| Outdated rule | The main README says to keep the contract under 60 lines; version 2 is 79 lines, as the plan required. |

---

## 6. Decisions waiting on the owner

| Decision | Default if nobody decides |
|:---|:---|
| Sign-in by phone code, email, or both? | Phone code, with email as a fallback |
| Who checks that a doctor is real: a person, or an automatic registry lookup? | A person (an admin queue) |
| Is there a partner lab for signed reports? | A made-up "MediChain Demo Lab", clearly labelled |
| Family and carers before or after the doctor features? | After |
| Keep the made-up demo data once real sign-in exists? | Only on the front page |

---

## 7. How to try it

On Windows, from the project folder:

```powershell
.\med.cmd
```

On a Mac or Linux, run `python med.cmd` instead. You'll need `uv`, Node.js and npm; the local blockchain needs Node 22.13 or later, otherwise `med` uses a simpler built-in chain. When it's ready, open:

- `http://localhost:3000/dashboard`: the patient, Asha Sharma (made up)
- `http://localhost:3000/doctor`: her doctor, Dr. Meera Rao (made up)
- `http://localhost:3000/`: the front page

Press Ctrl+C to stop everything.

---

## 8. Words used above

| Word | Meaning |
|:---|:---|
| Blockchain | A shared public record that many computers keep copies of. Entries can be added but never changed. |
| Contract | A small program that lives on a blockchain and follows fixed rules. |
| Fingerprint (hash) | A short code worked out from a file. Change one character and the code changes completely. |
| Seal | Recording a report's scrambled fingerprint on the blockchain, so it can be checked later. |
| Synthetic data | Made-up patients and results, so no real person's data is at risk. |
| HbA1c | A blood test showing average blood sugar over about three months. |
| DPDP | India's Digital Personal Data Protection Act. |
| ABDM / ABHA | India's national digital health system, and the health ID it gives each person. |
| OCR | Software that reads the words in a photo or scan. |
| CI | Automatic checks that run every time the code changes. |
