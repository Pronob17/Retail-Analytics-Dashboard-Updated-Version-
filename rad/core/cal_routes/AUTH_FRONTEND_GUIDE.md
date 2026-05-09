# RAD – Retail Analytics Dashboard  
**Frontend Guide for React Developer**

**Backend Developer:** Pronob  
**Current Phase:** Boilerplate → MVP (Early 2027)

---

## 1. Project Overview

- **Backend Base URL (Development)**: `http://localhost:5000`
- **Authentication**: Secure HttpOnly cookies + JWT (Access + Refresh) + CSRF protection
- **Recommended Stack**: Vite + React 18 + TypeScript + Axios + TanStack Query + Tailwind CSS
- **Key Rule**: Never store tokens in `localStorage`. Everything works via cookies.

---

## 2. Axios Setup (Most Important)

Create file: **`src/lib/api.js`**

```js
import axios from 'axios';

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000',
  withCredentials: true,        // CRITICAL - Sends cookies
  timeout: 30000,
});

// Get CSRF Token from cookie
const getCsrfToken = () => {
  const name = 'csrf_access_token=';
  const decoded = decodeURIComponent(document.cookie);
  const ca = decoded.split('; ');
  for (let c of ca) {
    if (c.indexOf(name) === 0) return c.substring(name.length);
  }
  return null;
};

// Request Interceptor - Add CSRF Token
API.interceptors.request.use((config) => {
  const method = config.method?.toUpperCase();
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const token = getCsrfToken();
    if (token) {
      config.headers['X-CSRF-TOKEN'] = token;
    }
  }
  return config;
});

// Response Interceptor - Automatic Silent Refresh
API.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        await API.post('/auth/refresh');
        return API(originalRequest);
      } catch (refreshError) {
        console.error('Session expired. Logging out...');
        // window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default API;