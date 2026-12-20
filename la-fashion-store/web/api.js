/** Shared HTTP client for the web application. */
export class ApiClient {
  constructor() {
    const isLanDevServer = window.location.port === "5173";
    this.server = window.LA_FASHION_API_URL || (isLanDevServer
      ? `${window.location.protocol}//${window.location.hostname}:8000`
      : window.location.origin);
    this.baseUrl = `${this.server}/api`;
  }

  imageUrl(path) {
    if (!path) return "";
    if (/^https?:\/\//i.test(path)) {
      try {
        const parsed = new URL(path);
        if (parsed.pathname.startsWith("/uploads/") || ["localhost", "127.0.0.1", "0.0.0.0"].includes(parsed.hostname)) return `${this.server}${parsed.pathname}${parsed.search}`;
        return path;
      } catch { return path; }
    }
    return `${this.server}${path.startsWith("/") ? path : `/${path}`}`;
  }

  async request(path, {method = "GET", body, token, headers = {}} = {}) {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers: {...headers, ...(token ? {Authorization: `Bearer ${token}`} : {})},
      ...(body !== undefined ? {body} : {}),
    });
    const data = response.status === 204 ? null : await response.json();
    if (!response.ok) throw new Error(data?.detail || "Không thể hoàn tất yêu cầu.");
    return data;
  }

  async json(path, method, value, token) {
    return this.request(path, {method, body: JSON.stringify(value), token, headers: {"Content-Type": "application/json"}});
  }
}
