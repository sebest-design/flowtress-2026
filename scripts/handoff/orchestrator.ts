import { scanForSlop } from './auditor';
import { validateHandoff } from './gatekeeper';

export async function runHandoffFlow(files: string[]): Promise<{ success: boolean; reason?: string; message?: string }> {
  const slop = await scanForSlop(files);
  const validation = await validateHandoff(slop);

  if (validation.status === 'BLOCKED') {
    return { success: false, reason: 'SLOP_DETECTED', message: validation.message };
  }

  return { success: true, message: validation.message };
}
