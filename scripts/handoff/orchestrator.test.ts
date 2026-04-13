import { expect, test } from 'vitest';
import { runHandoffFlow } from './orchestrator';

test('should terminate with error if slop exists', async () => {
  const mockWorkspace = ['.env'];
  const result = await runHandoffFlow(mockWorkspace);
  expect(result.success).toBe(false);
  expect(result.reason).toBe('SLOP_DETECTED');
  expect(result.message).toContain('Handoff BLOCKED');
});

test('should pass if no slop exists', async () => {
  const mockWorkspace = ['src/index.ts', 'README.md'];
  const result = await runHandoffFlow(mockWorkspace);
  expect(result.success).toBe(true);
  expect(result.message).toContain('Handoff verified');
});
