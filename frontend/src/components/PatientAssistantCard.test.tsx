import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { PatientAssistantCard } from './PatientAssistantCard';
import { axeViolations } from '../test/axe';

describe('PatientAssistantCard', () => {
  it('renders deterministic cited answers, urgency helplines, and stays axe clean without exposing raw UUIDs', async () => {
    const user = userEvent.setup();
    const onAsk = vi
      .fn()
      .mockResolvedValueOnce({
        answer: [{ text: 'Your HbA1c was 7.0% on 4 Sep 2026.', cites: ['obs-uuid-hidden'] }],
        follow_ups: [],
        refusal: null,
        urgency: null,
        scope_note: "I can explain your reports. I can't give medical advice.",
        mode: 'rules',
      })
      .mockResolvedValueOnce({
        answer: [],
        follow_ups: [],
        refusal: null,
        urgency: { kind: 'emergency', text: 'This could be serious. Call 112 now, or 108 for an ambulance.', numbers: ['112', '108'] },
        scope_note: "I can explain your reports. I can't give medical advice.",
        mode: 'rules',
      });

    const { container } = render(<PatientAssistantCard onAsk={onAsk} />);
    expect(await axeViolations(container)).toEqual([]);

    await user.click(screen.getByRole('button', { name: 'What is my latest HbA1c?' }));
    await waitFor(() => expect(screen.getByText(/Your HbA1c was 7.0%/i)).toBeTruthy());
    expect(screen.queryByText('obs-uuid-hidden')).toBeNull();
    expect(screen.getByText(/Based on 1 confirmed result/i)).toBeTruthy();

    const input = screen.getByLabelText(/ask a question/i);
    await user.clear(input);
    await user.type(input, 'chest pain');
    await user.click(screen.getByRole('button', { name: /^ask$/i }));
    await waitFor(() => expect(screen.getByText(/Call 112 now/i)).toBeTruthy());
  });
});
