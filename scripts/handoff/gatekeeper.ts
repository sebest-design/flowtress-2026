export async function validateHandoff(slop: string[]) {
  if (slop.length > 0) {
    return {
      status: 'BLOCKED',
      message: `Handoff BLOCKED. Slop detected: ${slop.join(', ')}. Please clean or ignore before proceeding.`,
      slop
    };
  }
  return { status: 'READY', message: 'Handoff verified and ready.' };
}
