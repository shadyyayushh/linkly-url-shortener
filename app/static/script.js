
const API_BASE = "";

let currentSkip = 0;
const pageLimit = 10;
let currentSearch = "";

const shortenForm = document.getElementById("shortenForm");
const originalUrlInput = document.getElementById("originalUrl");
const customCodeInput = document.getElementById("customCode");
const shortenBtn = document.getElementById("shortenBtn");
const shortenResult = document.getElementById("shortenResult");
const shortUrlElement = document.getElementById("shortUrl");
const messageElement = document.getElementById("message");
const copyBtn = document.getElementById("copyBtn");

const urlTableBody = document.getElementById("urlTableBody");
const searchInput = document.getElementById("searchInput");

// Display messages
function showMessage(message, isError = true) {
    messageElement.textContent = message;
    messageElement.style.color = isError ? "#f87171" : "#4ade80";
}

// Shorten URL
shortenForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const url = originalUrlInput.value.trim();
    const customCode = customCodeInput.value.trim();

    shortenBtn.disabled = true;
    shortenBtn.textContent = "Generating...";
    showMessage("");
    shortenResult.classList.add("hidden");

    try {
        const response = await fetch(`${API_BASE}/shorten`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                url: url,
                custom_code: customCode || null
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || data.error || "Unable to shorten URL");
        }

        shortUrlElement.textContent = data.short_url;
        shortUrlElement.href = data.short_url;

        shortenResult.classList.remove("hidden");
        showMessage("URL shortened successfully!", false);

        shortenForm.reset();

        currentSkip = 0;
        currentSearch = "";
        searchInput.value = "";

        await loadUrls();
        await loadStats();

    } catch (error) {
        showMessage(error.message);
    } finally {
        shortenBtn.disabled = false;
        shortenBtn.textContent = "Generate Short URL ↗";
    }
});

// Copy short URL
copyBtn.addEventListener("click", async () => {
    try {
        await navigator.clipboard.writeText(shortUrlElement.textContent);
        copyBtn.textContent = "Copied!";
        setTimeout(() => {
            copyBtn.textContent = "Copy";
        }, 1500);
    } catch (error) {
        showMessage("Unable to copy URL. Please copy it manually.");
    }
});

// Load URL statistics
async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/stats`);

        if (!response.ok) {
            throw new Error("Unable to load statistics");
        }

        const data = await response.json();

        document.getElementById("totalUrls").textContent = data.total_urls;
        document.getElementById("totalClicks").textContent = data.total_clicks;
        document.getElementById("averageClicks").textContent =
            data.average_clicks_per_url;

        document.getElementById("popularUrl").textContent =
            data.most_clicked_url
                ? data.most_clicked_url.short_code
                : "--";

    } catch (error) {
        console.error("Statistics error:", error);
    }
}

// Load URL history
async function loadUrls() {
    urlTableBody.innerHTML = `
        <tr><td colspan="5">Loading URLs...</td></tr>
    `;

    try {
        let endpoint;

        if (currentSearch) {
            endpoint = `${API_BASE}/search?query=${encodeURIComponent(currentSearch)}`;
        } else {
            endpoint = `${API_BASE}/urls?skip=${currentSkip}&limit=${pageLimit}`;
        }

        const response = await fetch(endpoint);

        if (!response.ok) {
            throw new Error("Unable to load URLs");
        }

        const data = await response.json();

        const urls = currentSearch ? data.results : data.urls;

        if (urls.length === 0) {
            urlTableBody.innerHTML = `
                <tr><td colspan="5">No URLs found.</td></tr>
            `;
            updatePagination(data.total_results || 0);
            return;
        }

        urlTableBody.innerHTML = urls.map((item) => `
            <tr>
                <td><strong>${escapeHTML(item.short_code)}</strong></td>
                <td>
                    <a href="${escapeHTML(item.original_url)}"
                       target="_blank"
                       rel="noopener noreferrer">
                       ${escapeHTML(item.original_url)}
                    </a>
                </td>
                <td>${item.total_clicks}</td>
                <td>${new Date(item.created_at).toLocaleDateString()}</td>
                <td>
                    <button class="delete-btn"
                        data-code="${escapeHTML(item.short_code)}">
                        Delete
                    </button>
                </td>
            </tr>
        `).join("");

        updatePagination(currentSearch ? data.total_results : data.total_urls);

    } catch (error) {
        urlTableBody.innerHTML = `
            <tr><td colspan="5">Unable to connect to the backend.</td></tr>
        `;
        console.error("URL loading error:", error);
    }
}

// Escape HTML before displaying API data
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

// Delete URL
urlTableBody.addEventListener("click", async (event) => {
    const button = event.target.closest(".delete-btn");

    if (!button) return;

    const shortCode = button.dataset.code;

    if (!confirm(`Are you sure you want to delete ${shortCode}?`)) {
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE}/urls/${encodeURIComponent(shortCode)}`,
            { method: "DELETE" }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Unable to delete URL");
        }

        await loadUrls();
        await loadStats();

    } catch (error) {
        alert(error.message);
    }
});

// Search URLs
document.getElementById("searchBtn").addEventListener("click", () => {
    currentSearch = searchInput.value.trim();
    currentSkip = 0;
    loadUrls();
});

searchInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        currentSearch = searchInput.value.trim();
        currentSkip = 0;
        loadUrls();
    }
});

// Pagination
function updatePagination(total) {
    const pageInfo = document.getElementById("pageInfo");

    if (currentSearch) {
        pageInfo.textContent = `${total} search results`;
        document.getElementById("previousBtn").disabled = true;
        document.getElementById("nextBtn").disabled = true;
        return;
    }

    const currentPage = Math.floor(currentSkip / pageLimit) + 1;
    const totalPages = Math.max(1, Math.ceil(total / pageLimit));

    pageInfo.textContent = `Page ${currentPage} of ${totalPages}`;

    document.getElementById("previousBtn").disabled = currentSkip === 0;
    document.getElementById("nextBtn").disabled =
        currentSkip + pageLimit >= total;
}

document.getElementById("previousBtn").addEventListener("click", () => {
    if (currentSkip >= pageLimit) {
        currentSkip -= pageLimit;
        loadUrls();
    }
});

document.getElementById("nextBtn").addEventListener("click", () => {
    if (!currentSearch) {
        currentSkip += pageLimit;
        loadUrls();
    }
});

// Refresh dashboard
document.getElementById("refreshBtn").addEventListener("click", async () => {
    currentSkip = 0;
    currentSearch = "";
    searchInput.value = "";

    await loadUrls();
    await loadStats();
});

// Initial dashboard loading
async function initializeDashboard() {
    await loadStats();
    await loadUrls();
}

initializeDashboard();