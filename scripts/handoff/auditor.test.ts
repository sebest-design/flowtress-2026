import { expect, test } from 'vitest';
import { scanForSlop } from './auditor';

test('should detect untracked .env files as slop', async () => {
  const files = ['.env', 'src/main.ts', 'temp.log'];
  const slop = await scanForSlop(files);
  expect(slop).toContain('.env');
  expect(slop).toContain('temp.log');
  expect(slop).not.toContain('src/main.ts');
});
