# AI Fitness Coach — Local Deployment

## Overview
React + Vite admin dashboard for managing AI prompts, coaching rules, users, knowledge base documents, and viewing audit logs. Connects to the admin-service API via the API gateway.

## Development Server
```bash
cd apps/ai-fitness-coach
npm install
npm run dev
# Opens at http://localhost:3001
```

The AI Fitness Coach app runs on your host machine (not Docker) for hot-reload during development.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| VITE_API_BASE_URL | http://localhost:8080 | API Gateway URL (nginx) |
| VITE_FIREBASE_API_KEY | demo-key | Firebase API key (emulator mode) |
| VITE_FIREBASE_AUTH_DOMAIN | demo-fitness-coach.firebaseapp.com | Firebase auth domain |
| VITE_FIREBASE_PROJECT_ID | demo-fitness-coach | Firebase project ID |

Edit `apps/ai-fitness-coach/.env.local` to change these values.

## Dependencies
- **Backend**: Docker platform must be running (provides API Gateway on port 8080)
- **Services used**: admin-service (8007) via API Gateway
- **Auth**: Firebase Auth Emulator (port 9099) — accessed through the Firebase SDK

## Authentication
In local development, the AI Fitness Coach authenticates via the Firebase Auth Emulator. Use the seed data admin user:
- Email: `admin@fitness.coach`
- The Firebase emulator auto-accepts any password for emulator accounts

## Key Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | / | Overview and stats |
| AI Prompts | /prompts | Manage AI prompt templates |
| Rules | /rules | Manage coaching rules |
| Users | /users | View and manage users |
| Knowledge Base | /knowledge | Upload and manage documents |
| Audit Logs | /audit-logs | View system audit trail |

## Troubleshooting
- **API connection errors**: Ensure Docker platform is running (`scripts/local-start.bat`)
- **Port 3001 in use**: The API Gateway also uses 3001 for admin routing. Run on a different port: `npm run dev -- --port 3003`
- **Auth errors**: Verify Firebase emulator is running: `docker logs firebase-emulator`
- **CORS issues**: The API Gateway (nginx) handles CORS. Ensure you're accessing via `http://localhost:3001`, not `127.0.0.1`
