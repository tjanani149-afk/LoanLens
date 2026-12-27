// One place for all server communication.
let csrfToken = null;

export async function api(path, { method = "GET", body } = {}) {
  if (method !== "GET" && !csrfToken) {
    csrfToken = (await api("/api/auth/csrf")).csrf_token;
  }
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken;

  const response = await fetch(path, { method, headers, body: body && JSON.stringify(body) });
  const data = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (data.csrf_token) csrfToken = data.csrf_token;

  if (!response.ok) {
    if (response.status === 401 && !location.pathname.startsWith("/login")) location.href = "/login";
    if (response.status === 403) csrfToken = null;
    const error = new Error(data.error?.message || "Request failed.");
    error.fields = data.error?.fields;
    throw error;
  }
  return data;
}
