const urlForm = document.getElementById("urlForm");
const urlInput = document.getElementById("urlInput");
const pasteBtn = document.getElementById("pasteBtn");
const statusBox = document.getElementById("statusBox");
const previewCard = document.getElementById("previewCard");
const thumbImg = document.getElementById("thumbImg");
const platformBadge = document.getElementById("platformBadge");
const videoTitle = document.getElementById("videoTitle");
const videoSub = document.getElementById("videoSub");
const autoDownloadToggle = document.getElementById("autoDownloadToggle");
const setupBtn = document.getElementById("setupBtn");
const closeSetupBtn = document.getElementById("closeSetupBtn");
const setupModal = document.getElementById("setupModal");
const iosEndpoint = document.getElementById("iosEndpoint");
const bookmarkletLink = document.getElementById("bookmarkletLink");
const installPwaBtn = document.getElementById("installPwaBtn");

let activeUrl = "";
let deferredPrompt = null;

// Persist auto-download preference
autoDownloadToggle.checked = localStorage.getItem("sharedl_auto") !== "false";
autoDownloadToggle.addEventListener("change", () => {
  localStorage.setItem("sharedl_auto", String(autoDownloadToggle.checked));
});

// Register Service Worker for Android Web Share Target
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  deferredPrompt = event;
  installPwaBtn.classList.remove("hidden");
});

installPwaBtn.addEventListener("click", async () => {
  if (!deferredPrompt) return;
  deferredPrompt.prompt();
  await deferredPrompt.userChoice;
  deferredPrompt = null;
  installPwaBtn.classList.add("hidden");
});

// Setup instructions dynamic URLs
const origin = window.location.origin;
iosEndpoint.textContent = `${origin}/api/download?url=<Shortcut Input>&preset=best`;
bookmarkletLink.href = `javascript:(function(){window.open('${origin}/?url='+encodeURIComponent(location.href),'_blank');})();`;

setupBtn.addEventListener("click", () => setupModal.classList.toggle("hidden"));
closeSetupBtn.addEventListener("click", () => setupModal.classList.add("hidden"));

function setStatus(message, type = "info") {
  statusBox.textContent = message;
  statusBox.className = `status ${type}`;
}

function clearStatus() {
  statusBox.className = "status hidden";
}

function extractFirstUrl(text) {
  if (!text) return "";
  const match = text.match(/https?:\/\/[^\s<>"')]+/i);
  return match ? match[0].replace(/[.,!?;:]+$/, "") : "";
}

function formatDuration(seconds) {
  if (!seconds && seconds !== 0) return "";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function triggerDownload(url, preset = "best") {
  setStatus(`Menyiapkan download (${preset})... Tunggu sebentar ya.`, "info");
  const dlUrl = `/api/download?url=${encodeURIComponent(url)}&preset=${encodeURIComponent(preset)}`;
  const a = document.createElement("a");
  a.href = dlUrl;
  a.download = "";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

async function fetchVideoInfo(rawInput, autoDownload = false) {
  const cleanUrl = extractFirstUrl(rawInput);
  if (!cleanUrl) {
    setStatus("Link video tidak ditemukan di teks yang dibagikan.", "error");
    return;
  }

  activeUrl = cleanUrl;
  urlInput.value = cleanUrl;
  previewCard.classList.add("hidden");
  setStatus("Mengambil info video...", "info");

  try {
    const res = await fetch("/api/info", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: cleanUrl }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || "Gagal memproses URL.");
    }

    thumbImg.src = data.thumbnail || "/static/icon.svg";
    platformBadge.textContent = data.platform || "Video";
    videoTitle.textContent = data.title || "Untitled";
    const dur = formatDuration(data.duration);
    videoSub.textContent = [data.uploader, dur].filter(Boolean).join(" • ");
    previewCard.classList.remove("hidden");
    clearStatus();

    if (autoDownload) {
      triggerDownload(cleanUrl, "best");
    }
  } catch (err) {
    setStatus(err.message || "Terjadi kesalahan.", "error");
  }
}

urlForm.addEventListener("submit", (e) => {
  e.preventDefault();
  fetchVideoInfo(urlInput.value, false);
});

pasteBtn.addEventListener("click", async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (text) {
      urlInput.value = text;
      fetchVideoInfo(text, false);
    }
  } catch {
    setStatus("Izin clipboard ditolak. Tempel manual di kolom input.", "error");
  }
});

document.querySelectorAll(".btn-preset").forEach((btn) => {
  btn.addEventListener("click", () => {
    if (!activeUrl) return;
    triggerDownload(activeUrl, btn.dataset.preset);
  });
});

// Handle incoming Web Share Target params (?url=... or ?text=...)
const params = new URLSearchParams(window.location.search);
const sharedInput = params.get("url") || params.get("text") || params.get("title");
if (sharedInput) {
  const shouldAuto = autoDownloadToggle.checked || params.get("auto") === "1";
  fetchVideoInfo(sharedInput, shouldAuto);
}
