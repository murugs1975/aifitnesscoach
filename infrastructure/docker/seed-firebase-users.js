/**
 * Seeds the Firebase Auth Emulator with test users that have specific UIDs
 * matching the PostgreSQL seed data.
 * Runs inside the firebase-emulator container after startup.
 *
 * Usage: node /seed/seed-firebase-users.js
 */
const http = require('http');

const PROJECT_ID = 'demo-fitness-coach';
const API_KEY = 'demo-key';

// UIDs must match the IDs in seed-data.sql
const users = [
  { localId: '00000000-0000-0000-0000-000000000003', email: 'admin@fitness.coach', password: 'FitCoach!Dev2026', displayName: 'Admin User', role: 'super_admin' },
  { localId: '00000000-0000-0000-0000-000000000011', email: 'moderator@fitness.coach', password: 'FitCoach!Dev2026', displayName: 'Moderator', role: 'admin' },
  { localId: '00000000-0000-0000-0000-000000000001', email: 'john@example.com', password: 'FitCoach!Dev2026', displayName: 'John Doe', role: 'user' },
  { localId: '00000000-0000-0000-0000-000000000002', email: 'jane@example.com', password: 'FitCoach!Dev2026', displayName: 'Jane Smith', role: 'user' },
  { localId: '00000000-0000-0000-0000-000000000004', email: 'mike@example.com', password: 'FitCoach!Dev2026', displayName: 'Mike Chen', role: 'user' },
  { localId: '00000000-0000-0000-0000-000000000005', email: 'sarah@example.com', password: 'FitCoach!Dev2026', displayName: 'Sarah Williams', role: 'user' },
  { localId: '00000000-0000-0000-0000-000000000008', email: 'alex@example.com', password: 'FitCoach!Dev2026', displayName: 'Alex Turner', role: 'user' },
  { localId: '00000000-0000-0000-0000-000000000007', email: 'emma@example.com', password: 'FitCoach!Dev2026', displayName: 'Emma Davis', role: 'user' },
  { localId: 'RHJOMgj07dGJ2kbLSGgrD0p0uRIv', email: 'smurughanandam@gmail.com', password: 'FitCoach!Dev2026', displayName: 'Murughanandam Sivasubramanian', role: 'super_admin' },
  { localId: 'uW2XNbUMI8UVemT0PZQih0hU88Uc', email: 'smurughanandam1975@gmail.com', password: 'FitCoach!Dev2026', displayName: 'MS1975', role: 'user' },
];

/**
 * Create a user with a specific UID using the admin signUp endpoint.
 * The `Authorization: Bearer owner` header enables admin mode in the emulator,
 * which accepts the `localId` field to set a deterministic UID.
 */
function createUser(user) {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify({
      localId: user.localId,
      email: user.email,
      password: user.password,
      displayName: user.displayName,
      returnSecureToken: true,
    });

    const req = http.request({
      hostname: 'localhost',
      port: 9099,
      path: `/identitytoolkit.googleapis.com/v1/accounts:signUp?key=${API_KEY}`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(data),
        'Authorization': 'Bearer owner',
      },
    }, (res) => {
      let body = '';
      res.on('data', (c) => (body += c));
      res.on('end', () => {
        const result = JSON.parse(body);
        if (result.error) {
          if (result.error.message === 'EMAIL_EXISTS') {
            console.log(`  [skip] ${user.email} (already exists)`);
            resolve(null);
          } else {
            reject(new Error(`Failed to create ${user.email}: ${result.error.message}`));
          }
        } else {
          console.log(`  [created] ${user.email} (uid: ${result.localId})`);
          resolve(result.localId);
        }
      });
    });

    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

/**
 * Set custom claims (role) on a user account.
 */
function setCustomClaims(localId, role) {
  return new Promise((resolve, reject) => {
    const data = JSON.stringify({
      localId: localId,
      customAttributes: JSON.stringify({ role }),
    });

    const req = http.request({
      hostname: 'localhost',
      port: 9099,
      path: `/identitytoolkit.googleapis.com/v1/accounts:update?key=${API_KEY}`,
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(data),
        'Authorization': 'Bearer owner',
      },
    }, (res) => {
      let body = '';
      res.on('data', (c) => (body += c));
      res.on('end', () => {
        console.log(`  [claims] ${localId} → role=${role}`);
        resolve();
      });
    });

    req.on('error', reject);
    req.write(data);
    req.end();
  });
}

async function waitForEmulator(maxRetries = 30) {
  for (let i = 0; i < maxRetries; i++) {
    try {
      await new Promise((resolve, reject) => {
        http
          .get('http://localhost:9099/', (res) => {
            resolve(res.statusCode);
          })
          .on('error', reject);
      });
      return;
    } catch {
      await new Promise((r) => setTimeout(r, 1000));
    }
  }
  throw new Error('Firebase Auth Emulator not ready after 30s');
}

/**
 * Clears all existing auth emulator accounts, then re-creates them
 * so UIDs are deterministic on every fresh start.
 */
function clearEmulatorAccounts() {
  return new Promise((resolve, reject) => {
    const req = http.request({
      hostname: 'localhost',
      port: 9099,
      path: `/emulator/v1/projects/${PROJECT_ID}/accounts`,
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
    }, (res) => {
      let body = '';
      res.on('data', (c) => (body += c));
      res.on('end', () => {
        console.log('  [cleared] existing emulator accounts');
        resolve();
      });
    });

    req.on('error', reject);
    req.end();
  });
}

async function main() {
  console.log('Waiting for Firebase Auth Emulator...');
  await waitForEmulator();

  // Clear existing accounts for deterministic UIDs
  try {
    await clearEmulatorAccounts();
  } catch (e) {
    console.log('  [warn] Could not clear accounts:', e.message);
  }

  console.log('Seeding Firebase Auth Emulator users (with specific UIDs):');
  for (const user of users) {
    const uid = await createUser(user);
    // Set custom claims (uid may be null if user already existed)
    const targetUid = uid || user.localId;
    await setCustomClaims(targetUid, user.role);
  }
  console.log('Done.');
  console.log('');
  console.log('Demo credentials:');
  for (const user of users) {
    console.log(`  ${user.email} / ${user.password} (uid: ${user.localId}, role: ${user.role})`);
  }
}

main().catch((err) => {
  console.error('Seed error:', err.message);
  process.exit(1);
});
