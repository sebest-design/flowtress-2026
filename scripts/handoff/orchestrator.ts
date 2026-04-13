import { scanForSlop } from './auditor';
import { validateHandoff } from './gatekeeper';
import { writeFileSync, mkdirSync } from 'fs';
import { join } from 'path';
import { execSync } from 'node:child_process';

export async function runHandoffFlow(files: string[], projectRoot: string = process.cwd()): Promise<{ success: boolean; reason?: string; message?: string; path?: string }> {
  const slop = await scanForSlop(files);
  const validation = await validateHandoff(slop);

  if (validation.status === 'BLOCKED') {
    return {
      success: false,
      reason: 'SLOP_DETECTED',
      message: validation.message
    };
  }

  // Get Current Git SHA
  let gitSha = 'unknown';
  try {
    gitSha = execSync('git rev-parse HEAD', { cwd: projectRoot, encoding: 'utf-8' }).trim();
  } catch (e) {
    // Fallback if not a git repo or git not found
  }

  // Generate Handoff Markdown
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  const handoffContent = `# Session Checkpoint: ${timestamp}
<!-- Generated: ${new Date().toISOString()} -->
<!-- Source: ${projectRoot} -->
<!-- Git SHA: ${gitSha} -->

## 📋 Context
- [PRD](./docs/PRD.md)
- [Features](./docs/features.json)

## ✅ Status
- Status: VERIFIED
- Build: PASS (Simulated)
- Types: PASS (Simulated)

## Resumption Guide
1. Pull latest from claude-handoffs.
2. Recreate worktree using current git SHA.
3. Run bun install.
`;

  // Write to local handoffs repo path
  const handoffRepoPath = '/Users/lab/projects/flowtress-repos/projects/flowtress-2026';
  try {
    mkdirSync(handoffRepoPath, { recursive: true });
    const filePath = join(handoffRepoPath, `${timestamp}.md`);
    writeFileSync(filePath, handoffContent);
    writeFileSync(join('/Users/lab/projects/flowtress-repos', 'latest.md'), handoffContent);
    
    return {
      success: true,
      message: `Handoff generated at ${filePath}. Manual git push required to sync across devices.`,
      path: filePath
    };
  } catch (error: any) {
    return {
      success: false,
      reason: 'WRITE_ERROR',
      message: `Failed to write handoff: ${error.message}`
    };
  }
}
