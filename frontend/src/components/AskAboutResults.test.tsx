import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { AskAboutResults } from './AskAboutResults';
import { MOCK_REPORTS } from '../data/mockData';
import type { AssistantAnswer } from '../types';
import { axeViolations } from '../test/axe';

const answer = (over: Partial<AssistantAnswer> = {}): AssistantAnswer => ({
  answer: [{ text: 'Your HbA1c was 7.4% on 4 Sep 2026.', cites: ['rep-001-hba1c'] }],
  follow_ups: [],
  refusal: null,
  urgency: null,
  scope_note: "I can explain your reports. I can't give medical advice.",
  mode: 'rules',
  ...over,
});

describe('AskAboutResults', () => {
  it('asks a question and opens the cited source', async () => {
    const ask = vi.fn().mockResolvedValue(answer());
    const onOpenSource = vi.fn();
    render(<AskAboutResults reports={MOCK_REPORTS} ask={ask} onOpenSource={onOpenSource} />);

    fireEvent.change(screen.getByRole('textbox', { name: 'Ask about your results' }), { target: { value: 'What is my latest A1c?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }));

    expect(await screen.findByText('Your HbA1c was 7.4% on 4 Sep 2026.')).toBeTruthy();
    expect(ask).toHaveBeenCalledWith('What is my latest A1c?');
    const source = screen.getByRole('button', { name: 'Source: Comprehensive Glycemic & Renal Panel, page 1' });
    fireEvent.click(source);
    expect(onOpenSource).toHaveBeenCalledWith('rep-001');
  });

  it('submits a suggested question', async () => {
    const ask = vi.fn().mockResolvedValue(answer());
    render(<AskAboutResults reports={MOCK_REPORTS} ask={ask} onOpenSource={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'What changed since January?' }));
    expect(ask).toHaveBeenCalledWith('What changed since January?');
    expect(await screen.findByText('Your HbA1c was 7.4% on 4 Sep 2026.')).toBeTruthy();
  });

  it('shows a refusal with its scope note and no answer', async () => {
    const ask = vi.fn().mockResolvedValue(
      answer({
        answer: [],
        refusal: { kind: 'dosing', text: "I can't advise on doses. Your doctor or pharmacist can." },
        follow_ups: ['What is my latest HbA1c?'],
      })
    );
    render(<AskAboutResults reports={MOCK_REPORTS} ask={ask} onOpenSource={() => {}} />);
    fireEvent.change(screen.getByRole('textbox', { name: 'Ask about your results' }), { target: { value: 'How much metformin should I take?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }));

    expect(await screen.findByText("I can't advise on doses. Your doctor or pharmacist can.")).toBeTruthy();
    expect(screen.queryByText('Your HbA1c was 7.4% on 4 Sep 2026.')).toBeNull();
    expect(screen.getByText('No answer was built from your reports.')).toBeTruthy();
  });

  it('moves focus to an emergency card with a real phone link', async () => {
    const ask = vi.fn().mockResolvedValue(
      answer({
        answer: [],
        urgency: { kind: 'emergency', text: 'This could be serious. Call 112 now, or 108 for an ambulance.', numbers: ['112', '108'] },
      })
    );
    render(<AskAboutResults reports={MOCK_REPORTS} ask={ask} onOpenSource={() => {}} />);
    fireEvent.change(screen.getByRole('textbox', { name: 'Ask about your results' }), { target: { value: 'I have chest pain' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }));

    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Immediate action required');
    expect(document.activeElement).toBe(alert);
    expect(screen.getByRole('link', { name: 'Call 112' }).getAttribute('href')).toBe('tel:112');
  });

  it('shows a failed question as a notice, not a blank answer', async () => {
    const ask = vi.fn().mockRejectedValue(new Error('The MediChain API is offline'));
    render(<AskAboutResults reports={MOCK_REPORTS} ask={ask} onOpenSource={() => {}} />);
    fireEvent.change(screen.getByRole('textbox', { name: 'Ask about your results' }), { target: { value: 'What is my latest HbA1c?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Ask' }));
    expect((await screen.findByRole('alert')).textContent).toContain('The MediChain API is offline');
  });

  it('has no axe violations', async () => {
    const { container } = render(<AskAboutResults reports={MOCK_REPORTS} ask={() => Promise.resolve(answer())} onOpenSource={() => {}} />);
    expect(await axeViolations(container)).toEqual([]);
  });
});
