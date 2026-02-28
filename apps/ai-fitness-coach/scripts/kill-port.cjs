/**
 * Kills any process listening on the specified port.
 * Works on Windows (netstat + taskkill) and Unix (lsof + kill).
 * Silently succeeds if the port is already free.
 *
 * Usage: node scripts/kill-port.js 3001
 */
const { execSync } = require('child_process');
const port = process.argv[2];

if (!port) {
  console.error('Usage: node kill-port.js <port>');
  process.exit(1);
}

try {
  if (process.platform === 'win32') {
    const output = execSync('netstat -ano', { encoding: 'utf8' });
    const lines = output.split('\n').filter(
      (line) => line.includes(`:${port}`) && line.includes('LISTENING')
    );
    const pids = [...new Set(lines.map((l) => l.trim().split(/\s+/).pop()))];
    for (const pid of pids) {
      if (pid && pid !== '0') {
        execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore' });
        console.log(`Killed stale process on port ${port} (PID ${pid})`);
      }
    }
  } else {
    const output = execSync(`lsof -ti:${port}`, { encoding: 'utf8' }).trim();
    if (output) {
      execSync(`kill -9 ${output}`, { stdio: 'ignore' });
      console.log(`Killed stale process on port ${port} (PID ${output})`);
    }
  }
} catch {
  // Port is free — nothing to kill
}
