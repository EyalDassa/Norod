const BASE = "/api"

async function request(method, path, body) {
  const opts = {
    method,
    headers: { "Content-Type": "application/json" },
  }
  if (body !== undefined) opts.body = JSON.stringify(body)
  const res = await fetch(`${BASE}${path}`, opts)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  if (res.status === 204) return null
  return res.json()
}

// --- Preferences ---
export const api = {
  preferences: {
    list: () => request("GET", "/preferences"),
    get: (id) => request("GET", `/preferences/${id}`),
    create: (data) => request("POST", "/preferences", data),
    update: (id, data) => request("PUT", `/preferences/${id}`, data),
    delete: (id) => request("DELETE", `/preferences/${id}`),
  },
  search: {
    start: (preferenceId, { sendTelegram = false } = {}) =>
      request("POST", `/search/${preferenceId}`, { send_telegram: sendTelegram }),
    getRun: (runId) => request("GET", `/search/run/${runId}`),
    history: (limit = 50) => request("GET", `/search/history/all?limit=${limit}`),
  },
  settings: {
    get: () => request("GET", "/settings"),
    update: (data) => request("PUT", "/settings", data),
    testTelegram: (message) =>
      request("POST", "/settings/telegram/test", { message }),
    testBrightData: () =>
      request("POST", "/settings/brightdata/test"),
  },
  health: () => request("GET", "/health"),
}
