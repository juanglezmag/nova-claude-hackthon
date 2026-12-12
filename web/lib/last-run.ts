// The last run of each profile, remembered in this browser so that coming back to /run/{pid} shows that run's
// result instead of starting another one. Failing to read or write (private mode) just means a new run, as before.

const key = (pid: string) => `nova.lastRun.${pid}`;

export function lastRunId(pid: string): string | null {
  try {
    return localStorage.getItem(key(pid));
  } catch {
    return null;
  }
}

export function rememberRun(pid: string, runId: string): void {
  try {
    localStorage.setItem(key(pid), runId);
  } catch {}
}

export function forgetRun(pid: string): void {
  try {
    localStorage.removeItem(key(pid));
  } catch {}
}
