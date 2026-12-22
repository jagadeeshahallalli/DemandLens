const API = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8002"
).replace(/\/+$/, "");

let token = "";

export function setSessionToken(value) {
  token = value || "";
}

async function request(path, options = {}) {

  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      ...(options.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    }
  });

  if (response.status === 401) {
    window.dispatchEvent(new Event("demandlens:unauthorized"));
  }

  if (!response.ok) {

    const error = await response.json().catch(() => ({}));

    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : `Request failed: ${response.status}`
    );
  }

  return response;
}

export async function api(path, signal) {

  const response = await request(path, { signal });

  return response.json();
}

export async function authenticate(mode, data) {

  const response = await fetch(`${API}/api/auth/${mode}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(data)
  });

  const result = await response.json();

  if (!response.ok) {

    throw new Error(
      typeof result.detail === "string"
        ? result.detail
        : "Please check your account details"
    );
  }

  return result;
}

export async function uploadDataset(file) {

  const form = new FormData();
  form.append("file", file);

  const response = await request("/api/dataset", {
    method: "POST",
    body: form
  });

  return response.json();
}

export async function resetDataset() {

  const response = await request("/api/dataset", {
    method: "DELETE"
  });

  return response.json();
}

export async function downloadSample() {

  const response = await request("/api/dataset/sample");
  const blob = await response.blob();

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = "retail_sales_sample.csv";

  document.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
