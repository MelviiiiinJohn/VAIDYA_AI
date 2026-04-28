import axios from 'axios';

// Axios client for FastAPI backend
const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8001',
  timeout: 120000, // 2 min — first call loads the embedding model
});

// Optional: response interceptor (helps debugging)
client.interceptors.response.use(
  response => response,
  error => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

export default client;
