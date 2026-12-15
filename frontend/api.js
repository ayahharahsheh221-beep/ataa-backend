const API_BASE = window.location.port === "5000" ? "" : "http://127.0.0.1:5000";

async function apiRequest(endpoint, options = {}) {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || data.message || `خطأ في الطلب (${res.status})`);
  }
  return data;
}

async function logout() {
  try {
    await apiRequest("/auth/logout", { method: "POST" });
  } finally {
    window.location.href = "index.html";
  }
}

function showAlert(elId, message, type = "error") {
  const el = document.getElementById(elId);
  if (!el) return;
  el.textContent = message;
  el.className = `alert ${type}`;
  el.style.display = "block";
}
