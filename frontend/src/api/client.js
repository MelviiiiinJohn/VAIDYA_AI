import axios from 'axios';

// API is served by FastAPI on port 8002.
// In dev, Vite proxies /api/* to http://127.0.0.1:8002.
const client = axios.create({
  baseURL: 'http://127.0.0.1:8080',
  timeout: 20000
});

export default client;

