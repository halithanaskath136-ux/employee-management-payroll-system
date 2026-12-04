import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

const api = axios.create({ baseURL: API_URL });

// Attach the login token to every request.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Token ${token}`;
  return config;
});

// If the server says our token is no longer valid, go back to the login page.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || "";
    if (error.response?.status === 401 && !url.includes("/auth/login")) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (!window.location.pathname.startsWith("/login")) window.location.assign("/login");
    }
    return Promise.reject(error);
  }
);

/** Turn a Django REST Framework error into { message, fields } for the UI. */
export function parseError(error) {
  if (!error.response) {
    return { message: "Cannot reach the server. Check that the backend is running.", fields: {} };
  }
  const data = error.response.data;
  if (!data || typeof data !== "object") {
    return { message: `Request failed (${error.response.status}).`, fields: {} };
  }
  const fields = {};
  let message = typeof data.detail === "string" ? data.detail : "";
  for (const [key, value] of Object.entries(data)) {
    if (key === "detail") continue;
    fields[key] = Array.isArray(value) ? value.join(" ") : typeof value === "object" ? JSON.stringify(value) : String(value);
  }
  if (fields.non_field_errors) {
    message = fields.non_field_errors;
    delete fields.non_field_errors;
  }
  if (!message && Object.keys(fields).length) message = "Please fix the highlighted fields.";
  return { message: message || "Something went wrong.", fields };
}

/** Download a file (such as a payslip PDF) with the auth header attached. */
export async function downloadFile(url, filename) {
  const response = await api.get(url, { responseType: "blob" });
  const href = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(href);
}

export default api;
