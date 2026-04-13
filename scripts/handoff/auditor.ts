export async function scanForSlop(files: string[]): Promise<string[]> {
  const slopPatterns = ['.env', '.log', 'temp', '.tmp'];
  return files.filter(file => slopPatterns.some(pattern => file.includes(pattern)));
}
