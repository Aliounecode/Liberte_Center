import { environment } from '../../../environments/environment';

// URL de base de l'API backend FastAPI, selon l'environnement
// (src/environments/environment.ts en production, environment.development.ts en développement)
export const API_URL = environment.apiUrl;
