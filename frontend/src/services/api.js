export const API_BASE_URL = `${import.meta.env.VITE_API_BASE_URL || ""}/api/v1`;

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

  // options: { accessLevel: "company" | "department", departmentId }
  // Only sent when provided; the server enforces what each role may choose.
  upload: (file, accessScope = "department", departmentId = null) => {
    const formData = new FormData();

    formData.append("file", file);
    formData.append("access_scope", accessScope);

    if (departmentId !== null && departmentId !== "") {
      formData.append("department_id", String(departmentId));
    }

    return apiRequest("/documents/upload", {
      method: "POST",
      body: formData,
    });
  },

  delete: (documentId) =>
    apiRequest(`/documents/${encodeURIComponent(documentId)}`, {
      method: "DELETE",
    }),

  // Admin only
  changeAccess: (documentId, accessLevel, departmentId = null) =>
    apiRequest(`/documents/${encodeURIComponent(documentId)}/access`, {
      method: "PATCH",
      body: JSON.stringify({
        access_level: accessLevel,
        department_id: departmentId,
      }),
    }),
};

export const adminAPI = {
  overview: () => apiRequest("/admin/overview"),

  departments: () => apiRequest("/admin/departments"),
  createDepartment: (data) =>
    apiRequest("/admin/departments", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateDepartment: (id, data) =>
    apiRequest(`/admin/departments/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteDepartment: (id) =>
    apiRequest(`/admin/departments/${id}`, { method: "DELETE" }),

  roles: () => apiRequest("/admin/roles"),
  setRolePermissions: (roleId, permissionIds) =>
    apiRequest(`/admin/roles/${roleId}/permissions`, {
      method: "PUT",
      body: JSON.stringify({ permission_ids: permissionIds }),
    }),

  auditLogs: ({ limit = 25, offset = 0, action = "", search = "" } = {}) => {
    const params = new URLSearchParams({ limit, offset });
    if (action) params.set("action", action);
    if (search) params.set("search", search);
    return apiRequest(`/admin/audit-logs?${params.toString()}`);
  },
};

export const supportAPI = {
  contacts: () => apiRequest("/support/contacts"),
  report: (category, message) =>
    apiRequest("/support/report", {
      method: "POST",
      body: JSON.stringify({ category, message }),
    }),
};


export const usersAPI = {
  list: () => apiRequest("/users/"),

  options: () => apiRequest("/users/options"),

  update: (userId, userData) =>
    apiRequest(`/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(userData),
    }),

  resetPassword: (userId, newPassword) =>
    apiRequest(`/users/${userId}/reset-password`, {
      method: "POST",
      body: JSON.stringify({ new_password: newPassword }),
    }),
};

