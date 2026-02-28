import { initializeApp } from 'firebase/app';
import { getAuth, connectAuthEmulator } from 'firebase/auth';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || 'demo-key',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || 'demo-fitness-coach.firebaseapp.com',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || 'demo-fitness-coach',
};

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

// Connect to Firebase Auth Emulator in development
if (import.meta.env.DEV) {
  const emulatorHost = import.meta.env.VITE_FIREBASE_EMULATOR_HOST || 'http://127.0.0.1:9099';
  connectAuthEmulator(auth, emulatorHost, { disableWarnings: true });
}
