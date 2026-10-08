// In production (Amplify), set VITE_API_BASE_URL to the API Gateway URL.
// Locally, leave it unset — Vite's dev proxy forwards /api/* to localhost:5001.
export const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ''
