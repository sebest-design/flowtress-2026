import { expect, test } from 'vitest';
import { getLatestCheckpoint } from './restorer';

test('should find the latest checkpoint path for a project', async () => {
  const mockRegistry = {
    "flowtress-tech-stack": {
      "last_checkpoint_path": "projects/flowtress-tech-stack/latest.md"
    }
  };
  const path = await getLatestCheckpoint("flowtress-tech-stack", mockRegistry);
  expect(path).toBe("projects/flowtress-tech-stack/latest.md");
});

test('should throw error if project not in registry', async () => {
  const mockRegistry = {};
  await expect(getLatestCheckpoint("unknown-project", mockRegistry as any))
    .rejects.toThrow('Project "unknown-project" not found in registry.');
});
