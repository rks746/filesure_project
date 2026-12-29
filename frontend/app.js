const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000";

const INDIAN_STATES_AND_UTS = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
  "Andaman and Nicobar Islands",
  "Chandigarh",
  "Dadra and Nagar Haveli and Daman and Diu",
  "Delhi",
  "Jammu and Kashmir",
  "Ladakh",
  "Lakshadweep",
  "Puducherry",
];

const COMPANY_STATUSES = [
  "Active",
  "Strike Off",
  "Amalgamated",
  "Under Liquidation",
];

const form = document.getElementById("search-form");
const queryInput = document.getElementById("query");
const stateSelect = document.getElementById("state");
const statusSelect = document.getElementById("status");
const submitBtn = document.getElementById("submit-btn");
const clearBtn = document.getElementById("clear-btn");
const statusBar = document.getElementById("status-bar");
const resultsEl = document.getElementById("results");

function populateSelect(select, values) {
  for (const value of values) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = value;
    select.appendChild(option);
  }
}

function setStatus(message, isError = false) {
  statusBar.textContent = message;
  statusBar.classList.toggle("error", isError);
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&")
    .replaceAll("<", "<")
    .replaceAll(">", ">")
    .replaceAll("'", "'")
}

function renderResults(items) {
  resultsEl.innerHTML = "";

  if (!Array.isArray(items) || items.length === 0) {
    setStatus("No matching companies found.");
    return;
  }

  const topItems = items.slice(0, 3);
  setStatus(`Showing top ${topItems.length} match${topItems.length === 1 ? "" : "es"}.`);

  for (const item of topItems) {
    const card = document.createElement("article");
    card.className = "result-card";

    const name = item["Name"] ?? "—";
    const number = item["Number"] ?? "—";
    const oldName = item["Old name"] || "Not available";
    const state = item["State"] ?? "—";
    const incorporated = item["Incorporated"] ?? "—";
    const status = item["Status"] ?? "—";
    const paidUpCapital = item["Paid-up capital (INR)"] ?? "—";

    card.innerHTML = `
      <div class="result-top">
        <span class="result-name">${escapeHtml(name)}</span>
        <span class="badge">${escapeHtml(status)}</span>
      </div>
      <div class="result-number">Number: ${escapeHtml(number)}</div>
      <div class="meta-grid">
        <div>
          <span class="meta-label">Old name</span>
          <span>${escapeHtml(oldName)}</span>
        </div>
        <div>
          <span class="meta-label">State</span>
          <span>${escapeHtml(state)}</span>
        </div>
        <div>
          <span class="meta-label">Incorporated</span>
          <span>${escapeHtml(incorporated)}</span>
        </div>
        <div>
          <span class="meta-label">Paid-up capital (INR)</span>
          <span>${escapeHtml(paidUpCapital)}</span>
        </div>
      </div>
    `;
    resultsEl.appendChild(card);
  }
}

async function runSearch(event) {
  event.preventDefault();
  const q = queryInput.value.trim();
  if (!q) return;

  const params = new URLSearchParams({ q });
  if (stateSelect.value) params.set("state", stateSelect.value);
  if (statusSelect.value) params.set("status", statusSelect.value);

  submitBtn.disabled = true;
  setStatus("Searching...");
  resultsEl.innerHTML = "";

  try {
    const res = await fetch(`${API_BASE_URL}/search?${params.toString()}`);
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`HTTP ${res.status}: ${text || res.statusText}`);
    }
    const data = await res.json();
    renderResults(data);
  } catch (err) {
    setStatus(`Search failed: ${err.message}`, true);
  } finally {
    submitBtn.disabled = false;
  }
}

populateSelect(stateSelect, INDIAN_STATES_AND_UTS);
populateSelect(statusSelect, COMPANY_STATUSES);

form.addEventListener("submit", runSearch);
clearBtn.addEventListener("click", () => {
  form.reset();
  resultsEl.innerHTML = "";
  setStatus("Enter a query to search.");
  queryInput.focus();
});