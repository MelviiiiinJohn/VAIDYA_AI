import axios from 'axios';

// Axios client for FastAPI backend
const client = axios.create({
  baseURL: 'http://localhost:8002', // backend URL
  timeout: 20000,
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