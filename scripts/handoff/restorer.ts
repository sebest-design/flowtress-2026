import { execSync } from 'node:child_process';

/**
 * Registry object structure for project metadata.
 */
export interface ProjectRegistry {
  [projectName: string]: {
    last_checkpoint_path: string;
    [key: string]: any;
  };
}

/**
 * Safely retrieve the latest checkpoint path for a project from the registry.
 * @throws Error if project is not found in the registry.
 */
export async function getLatestCheckpoint(
  projectName: string,
  registry: ProjectRegistry
): Promise<string> {
  const project = registry[projectName];
  if (!project) {
    throw new Error(`Project "${projectName}" not found in registry.`);
  }
  return project.last_checkpoint_path;
}

/**
 * Pulls the latest changes from the handoff repository.
 */
export function pullHandoffRepo(handoffRepoPath: string): void {
  try {
    execSync(`git -C "${handoffRepoPath}" pull`, { stdio: 'inherit' });
  } catch (error) {
    throw new Error(`Failed to pull handoff repo at "${handoffRepoPath}": ${error instanceof Error ? error.message : String(error)}`);
  }
}
