import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { KairoChatWidget } from './KairoChatWidget';
import { axeViolations } from '../test/axe';

describe('KairoChatWidget', () => {
  it('opens KAIRO, shows topic firewall responses, and stays axe clean', async () => {
    const onAsk = vi
      .fn()
      .mockResolvedValueOnce({
        name: 'KAIRO',
        reply: 'HbA1c reflects your average blood glucose over roughly 2 to 3 months.',
        sources: ['HbA1c, 4 Sep 2026'],
        in_scope: true,
        follow_ups: [],
        refusal: null,
        urgency: null,
        scope_note: "I can explain your reports. I can't give medical advice.",
      })
      .mockResolvedValueOnce({
        name: 'KAIRO',
        reply: 'I am KAIRO and only answer MediChain and medical record questions.',
        in_scope: false,
        follow_ups: [],
        refusal: { kind: 'outside_scope', text: 'Off-topic' },
        urgency: null,
        scope_note: "I can explain your reports. I can't give medical advice.",
      });

    const { container } = render(<KairoChatWidget onAsk={onAsk} />);
    fireEvent.click(screen.getByRole('button', { name: 'Open KAIRO assistant' }));
    expect(screen.getByRole('dialog', { name: 'KAIRO assistant' })).toBeTruthy();
    expect(await axeViolations(container)).toEqual([]);

    const input = screen.getByLabelText('Ask KAIRO');
    fireEvent.change(input, { target: { value: 'What does HbA1c measure?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send message to KAIRO' }));
    await waitFor(() => expect(screen.getByText(/average blood glucose/i)).toBeTruthy());
    expect(screen.getByText('Sources: HbA1c, 4 Sep 2026')).toBeTruthy();

    fireEvent.change(input, { target: { value: 'What is the capital of France?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send message to KAIRO' }));
    await waitFor(() => expect(screen.getByText('Topic firewall')).toBeTruthy());
  });
});
