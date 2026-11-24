# MediChain, explained in plain English

As of 24 Nov 2026 · Exported from the team's shared doc

## What MediChain is

MediChain is a secure online folder for your medical test reports that also reads them, tracks your results over time, and lets you share them with a doctor on your terms.

Think of it as three things in one:

- **A safe** for your lab reports (blood tests, HbA1c, cholesterol and so on). Each file is locked with its own key before it is stored.
- **A notebook** that pulls the numbers out of each report, so you can see how a value like blood sugar has moved across months or years.
- **A visitor log** that records every time anyone opens your records, and that can't be quietly edited afterwards.

A small piece of blockchain acts as a public notary. It proves a report hasn't been changed since you sealed it, without putting any of your medical information online.

## The problem it solves

Most people keep lab reports as loose papers, photos on a phone, or emails from different labs. That causes three problems.

- **Patients can't see the trend.** One report says your HbA1c is 6.8. Is that better or worse than last spring? You would have to dig out the old report and compare by hand.
- **Doctors get a pile, not a picture.** In a 10-minute appointment, a doctor flicks through printouts and may miss a slow change across years.
- **Sharing is all or nothing.** Once you hand over a folder or forward an email, you can't take it back, limit it to a few reports, or see who looked.

MediChain fixes each one. It draws your values as a timeline, gives the doctor a one-page summary with every number linked to its source page, and lets you share chosen reports for a set number of days and stop sharing at any time.

## How it works today

Today a patient can upload a report, check the numbers, seal it and share it, and a doctor can read a one-page summary of what was shared.

**As a patient**

1. **Upload a report.** You drop in the PDF from your lab. MediChain checks it really is a PDF, locks it with its own key, and stores it.
2. **Check the numbers.** MediChain reads the values off the page (for example "HbA1c 6.8 %"). Anything odd, such as an unexpected unit or an impossible value, is marked for you to look at. You can correct any value, and the old value is kept on record.
3. **Confirm and seal.** Once nothing is marked, you press "Confirm and seal". The report's fingerprint is recorded on the blockchain, so anyone can later check it hasn't been altered.
4. **Watch your trend.** Your dashboard shows a timeline of each test, and whether a change is bigger than normal day-to-day variation.
5. **Share with a doctor.** You choose the doctor, which reports (or all), and for how many days (up to 90). You can press "Stop sharing" at any time.
6. **See who looked.** An access log lists every view, in plain words: who, what and when.

**As a doctor**

1. You see only the patients who have shared with you, and only what they shared.
2. A one-page summary lists each test: the latest value, the one before, the change, and whether the lab flagged it.
3. Every number opens the original report at the exact page it came from, so you never have to trust a number you can't see.

**The assistant.** Patients can ask simple questions like "What was my last HbA1c?" or "What changed since March?". Answers come from your confirmed values, with a link to the source. It refuses questions about diagnosis or medicine doses, and points to urgent care when a question sounds like an emergency.

## What is built and what is not

The core works end to end as a local demo with made-up ("synthetic") patients; it is not yet ready for real patients or a public launch.

| Part | Status | In plain words |
| --- | --- | --- |
| Website front page | Built | Explains the product to visitors |
| Patient dashboard | Built | Upload, check, seal, trends, sharing, access log |
| Doctor view | Built | Patient list, one-page summary, source pages |
| Locked file storage | Built | Each report locked with its own key |
| Sharing and stop-sharing | Built | Per report or all, up to 90 days |
| Tamper-proof visitor log | Built | Every view recorded and chained together |
| Blockchain notary | Built (test network) | Proves a report hasn't changed |
| Reading numbers from PDFs | Built, simple | Works on typed PDFs, not scans or photos |
| Rules-based assistant | Built | Fixed answers from your own numbers |
| Real sign-in | Not yet | The demo uses two fixed test accounts |
| Reading scans and photos | Not yet | Needs text recognition (OCR) |
| AI-written summaries and chat | Not yet | Planned with strict safety rules |
| Automatic testing on every change | Not yet | Tests exist but are run by hand |
| Live deployment | Not yet | Runs only on a developer's computer |

The project has about 160 automatic checks ("tests"), and all pass apart from one that needs an internet download.

## How the blockchain is used today

MediChain uses the blockchain like a notary's stamp: it records proof that a report existed and hasn't changed, and nothing about the patient.

**The everyday version.** Imagine photocopying a document, running it through a shredder that always makes the exact same confetti pattern for the same page, and pinning a photo of that pattern on a public noticeboard nobody can take things off. Later, anyone can shred the document again and compare. Same pattern: unchanged. Different pattern: someone edited it. The noticeboard never saw the document itself.

**What actually happens.**

1. When you seal a report, MediChain computes its **fingerprint**: a short code that changes completely if even one character of the file changes.
2. It mixes in a secret random value, so nobody can guess which report a fingerprint belongs to.
3. It writes that scrambled fingerprint to a small program on the blockchain (a "smart contract" called DocumentRegistry), along with the time.
4. Anyone with the report and its secret value can check the record later. The receipt drawer in the app shows this proof.

**What is deliberately kept off the blockchain:** names, test results, the reports themselves, and who you shared with. A blockchain can't be edited or deleted, so putting medical details on it would be permanent and public.

**Where it runs today.** On Polygon Amoy, a free practice network, and on a pretend in-computer chain for the demo. MediChain pays the small transaction fee itself, so patients never need a crypto wallet or coins.

## More ways to use web3 and blockchain

The best next uses prove *who* issued a report and *that the visitor log is honest*; the riskiest ones put health data or money on the chain.

The golden rule for every idea below: the blockchain stores proofs, never medical information.

**Recommended**

| Idea | What it means in plain words | Why it helps | Effort |
| --- | --- | --- | --- |
| Lab-signed reports | Each lab gets a digital signature, like a wax seal, registered on the chain. Reports arrive already sealed by the lab. | Proves a report really came from that lab, not just that it wasn't changed after upload. Stops forged reports. | Medium: needs labs to take part |
| Daily stamp of the visitor log | Once a day, one fingerprint of the whole access log goes on the chain. The contract already supports this. | Even MediChain itself couldn't secretly delete a record of who viewed your files. | Small |
| Batch sealing | Seal hundreds of reports in one transaction, using a "family tree" of fingerprints (a Merkle tree). | Cuts fees by roughly the batch size, which matters at scale. | Small to medium |
| Public check page with a QR code | A printed summary carries a QR code. Anyone scans it to confirm the report is genuine. | Useful for insurers, employers or a second doctor, with no account needed. | Small |
| Doctor credentials | A medical council or hospital issues each doctor a digital certificate (a "verifiable credential"). | Patients know a "doctor" asking for access is really licensed. | Medium |
| Move to a live network | Go from the practice network to a real one (for example Polygon's main network). | Proofs become permanent and publicly checkable. | Small, plus a running fee |

**Worth exploring later**

| Idea | What it means in plain words | Catch |
| --- | --- | --- |
| Prove without revealing (zero-knowledge proofs) | Show "my HbA1c is under 7" or "I'm vaccinated" without showing the number or report. | Still complex, slow to build and hard to explain to users. |
| Patient-held digital ID | The patient carries their identity in a phone wallet instead of a MediChain account. | Lost phone means lost access unless recovery is designed carefully. |

**Avoid**

- **Storing reports on the blockchain or on permanent shared storage (such as IPFS).** It can never be deleted, which breaks privacy laws that give people the right to erase their data.
- **Turning records into NFTs or tokens, or paying patients in crypto for their data.** It adds legal and financial risk, and invites people to sell sensitive data.
- **Putting sharing permissions on the chain.** It would publicly reveal which doctor a patient sees.

## Other vital technical features to add

Before real patients can use MediChain, it needs real sign-in, a safe place to run, automatic checks, and backups; the AI and India-health-network features come after.

**Must have before real patients**

| Feature | In plain words | Why it matters |
| --- | --- | --- |
| Real sign-in | Accounts with email or phone login and a second check (a one-time code). | The demo has two fixed test accounts; anyone could pretend to be them. |
| Hosting | Run MediChain on secure servers in India instead of a developer's laptop. | Patients need it online, all day, with their data kept in the country. |
| Key vault | Keep the master lock key in a dedicated, guarded service (a "KMS"), not a settings file. | If that key leaks, every stored report could be unlocked. |
| Automatic checks on every change | The ~160 tests run by themselves whenever code changes ("CI"). | Stops a mistake reaching patients unnoticed. |
| Backups and recovery | Regular encrypted copies, and a practised plan to restore them. | A crashed server must not mean lost medical history. |
| Limits on misuse | Cap how often one account can try logins or uploads ("rate limiting"). | Blocks password guessing and overload attacks. |
| Monitoring and alerts | Watch for errors and unusual access, and alert the team. | Problems are found in minutes, not when a patient complains. |
| Privacy law readiness | Follow India's data protection law (DPDP Act 2023): consent, a way to delete your data, breach reporting. | Legal requirement, and the basis of patient trust. |

**Next, to make it truly useful**

| Feature | In plain words | Why it matters |
| --- | --- | --- |
| Reading scans and phone photos | Text recognition ("OCR") so a photographed paper report works too. | Many reports in India are printed paper, not typed PDFs. |
| Connect to India's health network | Link to ABDM, the national digital health system, using the patient's ABHA health ID. | Reports could arrive straight from labs and hospitals, with no uploading. |
| Standard medical format | Store results in FHIR, the worldwide format for health data. | Other hospitals' and labs' systems can read MediChain's data. |
| AI summaries, under strict rules | An AI writes the doctor's short brief and answers patient questions in plain words. | Saves doctors time and helps patients understand, but only from checked numbers, with a source for every claim, and never diagnosis or medicine advice. |
| Many languages and voice | Answers in Hindi, Bengali and other languages, spoken aloud if wanted. | Reaches patients who don't read English. |
| Alerts when someone views your records | A phone or email notice each time a doctor opens a report. | Patients see the visitor log without opening the app. |
| Family and carer access | Let a parent or carer manage someone else's records with permission. | Children and elderly patients often need help. |
| Emergency access | A "break glass" option for emergency staff, always logged and reported to the patient. | Saves lives when the patient can't give consent. |
| Doctor summary as a PDF | Download or print the one-page summary. | Fits clinics that still work on paper. |

## Suggested order of work

Make MediChain safe for real patients first; the blockchain upgrades are small and can follow straight after, and AI comes last because it needs the most safety testing.

```mermaid
flowchart TB
    P1["<b>1. Safe to go live</b><br/>Real sign-in, one-time codes<br/>Hosting on servers in India<br/>Master key in a key vault<br/>Automatic checks (CI)<br/>Backups and recovery drills<br/>Rate limits and monitoring"]
    G1{{"Gate: security review and privacy-law (DPDP) check passed"}}
    P2["<b>2. Stronger proofs</b><br/>Move to a live network<br/>Daily stamp of visitor log<br/>Batch sealing (Merkle tree)<br/>QR code check page"]
    G2{{"Gate: one pilot clinic and its patients using it"}}
    P3["<b>3. Useful every day</b><br/>Read scans and photos (OCR)<br/>Link to ABDM and ABHA IDs<br/>Store results as FHIR<br/>Alerts when records are viewed<br/>Doctor summary as PDF<br/>Family and carer access<br/>Emergency access, always logged"]
    G3{{"Gate: AI scored against a checked answer set, with a pass mark"}}
    P4["<b>4. AI and partners</b><br/>AI summaries, strict rules<br/>Many languages and voice<br/>Prove without revealing (ZK)<br/>Lab-signed reports<br/>Doctor credentials"]
    P1 --> G1 --> P2 --> G2 --> P3 --> G3 --> P4
```

Each gate is a check that must pass before the next phase starts. No phase has a date yet: timing depends on team size and on how quickly labs and clinics sign up.

## For teammates building with AI

You can help without writing code by hand: run the demo, give an AI coding tool one small, clear task at a time, and check that the tests still pass.

**Run the demo on your computer**

1. Install two free tools: **uv** (runs the Python backend) and **Node.js** (runs the website).
2. Open a terminal in the project folder and type `med` on Windows, or `python med.cmd` on Mac or Linux.
3. Wait for it to finish, then open http://localhost:3000 in your browser. Press Ctrl+C in the terminal to stop.

**Where things live**

| Folder | What's inside |
| --- | --- |
| `frontend/` | The website: landing page, patient dashboard, doctor view |
| `backend/` | The server: storage, sharing, visitor log, reading PDFs |
| `contracts/` | The small blockchain program (DocumentRegistry) |
| `docs/` | Plans and design notes |
| `AGENTS.md` | The rules every AI tool must follow in this project |

**Rules to give the AI every time**

- Start every task with: "Read AGENTS.md first and follow it."
- Use made-up patient data only, never a real person's reports.
- Never put medical details, names or sharing permissions on the blockchain.
- Anything that shows a patient's records must go through the permission check and be written to the visitor log.
- One small change at a time, with tests. Ask the AI to run the tests and show you the result before you save (commit) anything.

**Good first tasks, with prompts to paste**

| Task | Prompt to paste into your AI tool |
| --- | --- |
| Run the tests automatically | "Read AGENTS.md. Add a GitHub Actions workflow that runs the backend tests (uv run pytest) and the frontend tests and build on every pull request." |
| Daily stamp of the visitor log | "Read AGENTS.md. Once a day, put one fingerprint of the access log on the DocumentRegistry contract using its existing audit-root function. Add tests." |
| QR code check page | "Read AGENTS.md. Add a public page where someone enters or scans a report's proof and sees whether it matches the blockchain record. Show no patient details. Add tests." |
| Doctor summary as PDF | "Read AGENTS.md. Add a 'Download PDF' button to the doctor's one-page summary. Use the same confirmed values and sources. Add tests." |

**How to check the work:** in the terminal, `cd backend` then `uv run pytest`, and `cd frontend` then `npm test`. Every test should pass. If one fails, paste the error back to the AI and ask it to fix the cause, not to delete the test.

## Glossary

| Word | Meaning |
| --- | --- |
| ABDM / ABHA | India's national digital health system, and the personal health ID number it gives each person. |
| AI model | Software trained on large amounts of text that can write or answer questions. |
| Blockchain | A shared public record that many computers keep copies of. Entries can be added but never changed or removed. |
| CI (continuous integration) | A robot that runs all the automatic checks every time the code changes. |
| Encryption | Scrambling a file so only someone with the right key can read it. |
| FHIR | The standard format hospitals and labs worldwide use to exchange health data. |
| Fingerprint (hash) | A short code worked out from a file. Change one character of the file and the code changes completely. |
| HbA1c | A blood test showing your average blood sugar over about three months. |
| KMS (key vault) | A guarded service that stores and uses secret keys so they never sit in ordinary files. |
| Merkle tree | A way to combine many fingerprints into one, so one record on the blockchain can vouch for thousands of files. |
| OCR | Software that reads the words in a photo or scan. |
| Polygon / Amoy | A blockchain network with low fees; Amoy is its free practice version. |
| Rate limiting | A cap on how many requests one account can make in a given time. |
| Smart contract | A small program that lives on a blockchain and follows fixed rules. |
| Synthetic data | Made-up patients and results used for building and testing, so no real person's data is at risk. |
| Transaction fee (gas) | The small charge paid to the blockchain network for adding a record. |
| Verifiable credential | A digital certificate (like a licence) that anyone can check came from the right issuer. |
| Zero-knowledge proof | Maths that proves a statement is true ("I'm over 18") without showing the details behind it. |
