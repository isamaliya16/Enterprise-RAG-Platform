const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

export async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem("access_token");
  const isFormData = options.body instanceof FormData;

  const headers = {
    ...(!isFormData ? { "Content-Type": "application/json" } : {}),
    ...options.headers,
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : "Something went wrong. Please try again.";

    throw new Error(message);
  }

  return data;
}

export const authAPI = {
  register: (userData) =>
    apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify(userData),
    }),

  login: (credentials) =>
    apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify(credentials),
    }),

  getProfile: () => apiRequest("/auth/me"),

  logout: () => {
    localStorage.removeItem("access_token");
  },
};

export const chatAPI = {
  ask: ({ question, thread_id, limit = 5 }) =>
    apiRequest("/chat/ask", {
      method: "POST",
      body: JSON.stringify({
        question,
        thread_id,
        limit,
      }),
    }),
};

export const documentAPI = {
  list: () => apiRequest("/documents/"),

  upload: (file) => {
    const formData = new FormData();
    formData.append("file", file);

    return apiRequest("/documents/upload", {
      method: "POST",
      body: formData,
    });
  },

  delete: (documentId) =>
    apiRequest(`/documents/${encodeURIComponent(documentId)}`, {
      method: "DELETE",
    }),
};
