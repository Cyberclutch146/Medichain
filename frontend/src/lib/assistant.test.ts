import { describe, expect, it } from 'vitest';
import { MOCK_REPORTS } from '../data/mockData';
import { assistantSources, mockAssistantAnswer } from './assistant';

describe('mockAssistantAnswer', () => {
  it('answers from the confirmed mock values with a citation id', () => {
    const answer = mockAssistantAnswer('What is my latest A1c?', MOCK_REPORTS);
    expect(answer.answer[0].text).toBe('Your HbA1c was 7.4% on 4 Sep 2026.');
    expect(answer.answer[0].cites).toEqual(['rep-001-hba1c']);
    expect(answer.scope_note).toBe("I can explain your reports. I can't give medical advice.");
    expect(answer.mode).toBe('rules');
  });

  it('compares two results without an evaluative health word', () => {
    const answer = mockAssistantAnswer('How has my creatinine changed?', MOCK_REPORTS);
    const text = answer.answer.map((s) => s.text).join(' ');
    expect(text).toContain('Before that, it was 1.1 mg/dL on 22 Oct 2025, so it is higher now.');
    expect(text).not.toMatch(/better|worse|improv/i);
  });

  it('refuses unsafe questions and escalates red flags before any answer', () => {
    expect(mockAssistantAnswer('How much metformin should I take?', MOCK_REPORTS).refusal?.kind).toBe('dosing');
    const urgent = mockAssistantAnswer('I have chest pain', MOCK_REPORTS).urgency;
    expect(urgent?.numbers).toContain('112');
    expect(urgent?.numbers).toContain('108');
  });

  it('offers examples when the question is outside scope', () => {
    const answer = mockAssistantAnswer('Tell me a joke', MOCK_REPORTS);
    expect(answer.refusal?.kind).toBe('outside_scope');
    expect(answer.follow_ups.length).toBeGreaterThan(0);
  });
});

describe('assistantSources', () => {
  it('maps each cited value to its report and page', () => {
    const sources = assistantSources(MOCK_REPORTS);
    expect(sources.get('rep-001-hba1c')).toEqual({ reportId: 'rep-001', title: 'Comprehensive Glycemic & Renal Panel', page: 1 });
    expect(sources.has('rep-003-creatinine')).toBe(true);
  });
});
