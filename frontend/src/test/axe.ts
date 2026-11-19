import axe from 'axe-core';

/** Rule ids of every axe violation in `node`. jsdom cannot compute colour, so contrast is skipped. */
export async function axeViolations(node: Element): Promise<string[]> {
  const result = await axe.run(node, { rules: { 'color-contrast': { enabled: false } } });
  return result.violations.map((v) => v.id);
}
