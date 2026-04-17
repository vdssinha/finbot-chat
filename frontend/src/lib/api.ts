const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function token() {
  return typeof window !== "undefined" ? localStorage.getItem("finbot_token") : null;
}

function headers(extra: Record<string, string> = {}) {
  const t = token();
  return {
    "Content-Type": "application/json",
    ...(t ? { Authorization: `Bearer ${t}` } : {}),
    ...extra,
  };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (res.status === 204) return undefined as T;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail ?? `Request failed: ${res.status}`);
  return body as T;
}

export const api = {
  login: (username: string, password: string) =>
    request<{ token: string; user: import("@/types").User }>("/auth/login", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ username, password }),
    }),

  me: () =>
    request<import("@/types").User>("/auth/me", { headers: headers() }),

  query: (query: string) =>
    request<import("@/types").QueryResponse>("/query", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ query }),
    }),

  admin: {
    listUsers: () =>
      request<import("@/types").AdminUser[]>("/admin/users", { headers: headers() }),

    createUser: (username: string, password: string, role: string) =>
      request<import("@/types").AdminUser>("/admin/users", {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ username, password, role }),
      }),

    updateUser: (oldUsername: string, newUsername: string, role: string) =>
      request<import("@/types").AdminUser>(`/admin/users/${oldUsername}`, {
        method: "PATCH",
        headers: headers(),
        body: JSON.stringify({ username: newUsername, role }),
      }),

    deleteUser: (username: string) =>
      request<void>(`/admin/users/${username}`, { method: "DELETE", headers: headers() }),

    listRoles: () =>
      request<import("@/types").AdminRole[]>("/admin/roles", { headers: headers() }),

    createRole: (name: string, accessible_collections: string[]) =>
      request<import("@/types").AdminRole>("/admin/roles", {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ name, accessible_collections }),
      }),

    updateRole: (name: string, accessible_collections: string[]) =>
      request<import("@/types").AdminRole>(`/admin/roles/${name}`, {
        method: "PATCH",
        headers: headers(),
        body: JSON.stringify({ accessible_collections }),
      }),

    deleteRole: (name: string) =>
      request<void>(`/admin/roles/${name}`, { method: "DELETE", headers: headers() }),

    listCollections: () =>
      request<import("@/types").AdminCollection[]>("/admin/collections", { headers: headers() }),

    createCollection: (name: string, accessible_by_roles: string[]) =>
      request<import("@/types").AdminCollection>("/admin/collections", {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ name, accessible_by_roles }),
      }),

    updateCollection: (name: string, accessible_by_roles: string[]) =>
      request<import("@/types").AdminCollection>(`/admin/collections/${name}`, {
        method: "PATCH",
        headers: headers(),
        body: JSON.stringify({ accessible_by_roles }),
      }),

    deleteCollection: (name: string) =>
      request<void>(`/admin/collections/${name}`, { method: "DELETE", headers: headers() }),

    listDocuments: () =>
      request<import("@/types").AdminDocument[]>("/admin/documents", { headers: headers() }),

    deleteDocument: (directory: string, filename: string) =>
      request<void>(`/admin/documents/${directory}/${filename}`, { method: "DELETE", headers: headers() }),

    uploadDocument: (directory: string, file: File) => {
      const t = token();
      const formData = new FormData();
      formData.append("file", file);
      // Do NOT set Content-Type — browser sets multipart/form-data with boundary automatically
      return request<import("@/types").AdminDocument>(`/admin/documents/${directory}`, {
        method: "POST",
        headers: t ? { Authorization: `Bearer ${t}` } : {},
        body: formData,
      });
    },

    triggerIngest: () =>
      request<{ message: string }>("/admin/ingest", { method: "POST", headers: headers() }),
  },
};
