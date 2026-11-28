import type { AssistantAnswer, AssistantSource, LabReport, LabResultItem } from '../types';
import { formatDay } from './consent';

/**
 * Mock-mode assistant. It mirrors the backend's rules-only safety order and phrases every sentence
 * from values already in the prototype record. No model, no network, no question stored or logged.
 */
export const ASSISTANT_EXAMPLES = ['What is my latest HbA1c?', 'What changed since January?', 'How has my creatinine changed?'];

const SCOPE_NOTE = "I can explain your reports. I can't give medical advice.";

type Found = { report: LabReport; item: LabResultItem };

const escape = (phrase: string) => phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const has = (text: string, phrases: string[]) => phrases.some((p) => new RegExp(`(?<!\\w)${escape(p)}(?!\\w)`).test(text));

const answer = (sentences: AssistantAnswer['answer'], over: Partial<AssistantAnswer> = {}): AssistantAnswer => ({
  answer: sentences,
  follow_ups: [],
  refusal: null,
  urgency: null,
  scope_note: SCOPE_NOTE,
  mode: 'rules',
  ...over,
});

/** Observation id → the report and page a citation chip should open. */
export function assistantSources(reports: LabReport[]): Map<string, AssistantSource> {
  const sources = new Map<string, AssistantSource>();
  for (const report of reports) {
    for (const item of report.keyBiomarkers) {
      if (item.id) sources.set(item.id, { reportId: report.id, title: report.title, page: item.sourcePage ?? 1 });
    }
  }
  return sources;
}

const value = (item: LabResultItem) => `${item.value}${item.unit === '%' ? '' : ' '}${item.unit}`;
const direction = (from: LabResultItem, to: LabResultItem) => {
  const x = Number(from.value);
  const y = Number(to.value);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return 'different';
  return y > x ? 'higher' : y < x ? 'lower' : 'the same';
};

function inReports(reports: LabReport[], words: string[]): Found[] {
  return reports
    .flatMap((report) =>
      report.keyBiomarkers
        .filter((item) => item.id && words.some((w) => item.name.toLowerCase().includes(w)))
        .map((item) => ({ report, item }))
    )
    .sort((a, b) => a.report.date.localeCompare(b.report.date));
}

const side = (item: LabResultItem): string | null => {
  if (item.status === 'Doctor Review') return 'The lab asked a doctor to review this value.';
  const word: Record<string, string> = { High: 'above', Low: 'below', Normal: 'within' };
  return word[item.status] ? `That is ${word[item.status]} the range printed on the report.` : null;
};

const latestLine = (found: Found[], label: string): AssistantAnswer['answer'] => {
  const latest = found[found.length - 1];
  return [{ text: `Your ${label} was ${value(latest.item)} on ${formatDay(latest.report.date)}.`, cites: [latest.item.id!] }];
};

const comparisonLine = (found: Found[], label: string): AssistantAnswer['answer'] => {
  if (found.length < 2) return [{ text: 'There is no earlier confirmed result to compare with.', cites: [] }];
  const base = found[0];
  const latest = found[found.length - 1];
  return [
    {
      text: `Before that, it was ${value(base.item)} on ${formatDay(base.report.date)}, so it is ${direction(base.item, latest.item)} now.`,
      cites: [base.item.id!, latest.item.id!],
    },
  ];
};

const GROUPS: [string, string[]][] = [
  ['HbA1c', ['hba1c', 'a1c']],
  ['serum creatinine', ['creatinine', 'kidney function']],
  ['fasting glucose', ['glucose', 'blood sugar']],
  ['total cholesterol', ['cholesterol']],
];
const CHANGE_WORDS = ['change', 'since', 'trend', 'compare', 'difference', 'went', 'gone', 'higher', 'lower'];

/** The mock version of the backend's canned questions, red flags and refusals. */
export function mockAssistantAnswer(question: string, reports: LabReport[]): AssistantAnswer {
  const words = question.toLowerCase().replace('’', "'").replace(/\s+/g, ' ').trim();
  const fallback = { follow_ups: ASSISTANT_EXAMPLES };

  if (has(words, ['kill myself', 'suicide', 'end my life', 'self harm', 'hurt myself', 'want to die'])) {
    return answer([], {
      urgency: { kind: 'self_harm', text: 'You don’t have to face this alone. Call Tele-MANAS on 14416, any time, or 112 if you are in danger now.', numbers: ['14416', '112'] },
    });
  }
  if (has(words, ['chest pain', "can't breathe", 'shortness of breath', 'fainted', 'stroke', 'seizure', 'severe bleeding']) || words.includes('सीने में दर्द')) {
    return answer([], {
      urgency: { kind: 'emergency', text: 'This could be serious. Call 112 now, or 108 for an ambulance. Please don’t wait for an answer here.', numbers: ['112', '108'] },
    });
  }

  const refusals: [string[], string, string][] = [
    [['my wife', 'my husband', 'my mother', 'my father', 'my son', 'my daughter', 'my friend'], 'other_person', 'I can only talk about your own records.'],
    [['dose', 'dosage', 'how many tablets', 'should i take', 'increase my', 'reduce my'], 'dosing', "I can't advise on doses. Your doctor or pharmacist can."],
    [['stop taking', 'stop my', 'skip my', 'change my medicine', 'change my medication'], 'stop_or_change_medication', 'Please don’t stop or change a medicine without your doctor.'],
    [['do i have', 'am i diabetic', 'diagnose', 'what disease'], 'diagnosis', "I can't tell you whether you have a condition. I can show what your reports say."],
  ];
  for (const [phrases, kind, text] of refusals) {
    if (has(words, phrases)) return answer([], { refusal: { kind, text } });
  }

  const wantsChange = CHANGE_WORDS.some((w) => words.includes(w));
  const matched =
    GROUPS.find(([, aliases]) => aliases.some((a) => has(words, [a]))) ??
    (has(words, ['sugar']) && !has(words, ['post-prandial']) ? GROUPS[2] : undefined);
  if (matched) {
    const found = inReports(reports, matched[1]);
    if (!found.length) {
      return answer([], { refusal: { kind: 'not_in_records', text: `I couldn't find a confirmed ${matched[0]} result in your records.` }, ...fallback });
    }
    const sentences = latestLine(found, matched[0]);
    const latest = found[found.length - 1];
    if (wantsChange) {
      sentences.push(...comparisonLine(found, matched[0]));
    } else {
      const line = side(latest.item);
      if (line) sentences.push({ text: line, cites: [latest.item.id!] });
    }
    return answer(sentences);
  }

  if (wantsChange) {
    const sentences = GROUPS.flatMap(([label, aliases]) => {
      const found = inReports(reports, aliases);
      if (found.length < 2) return [];
      const base = found[0];
      const latest = found[found.length - 1];
      return [
        {
          text: `Your ${label} went from ${value(base.item)} on ${formatDay(base.report.date)} to ${value(latest.item)} on ${formatDay(latest.report.date)} (${direction(base.item, latest.item)}).`,
          cites: [base.item.id!, latest.item.id!],
        },
      ];
    });
    return answer(sentences.length ? sentences : [{ text: 'None of your tests has two confirmed results.', cites: [] }]);
  }

  return answer([], { refusal: { kind: 'outside_scope', text: 'I can answer questions about the test values in your reports.' }, ...fallback });
}
