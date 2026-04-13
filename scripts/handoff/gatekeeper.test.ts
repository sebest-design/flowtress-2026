import { expect, test } from 'vitest';
import { validateHandoff } from './gatekeeper';

test('should return BLOCKED status if slop is found', async () => {
  const slop = ['.env.local'];
  const result = await validateHandoff(slop);
  expect(result.status).toBe('BLOCKED');
  expect(result.message).toContain('Slop detected');
});
