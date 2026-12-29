---
title: ShareDL
emoji: ⬇️
colorFrom: indigo
colorTo: pink
sdk: docker
app_port: 8000
---

# ShareDL

Download video **YouTube, TikTok, Instagram, X/Twitter, Facebook** dan 1000+ situs lainnya secara instan lewat tombol **Share** di perangkat apapun.

## Cara Menjalankan (Lokal Windows)
Klik dua kali `run.bat` atau jalankan di PowerShell:
```powershell
.\run.ps1
```
Buka `http://localhost:8000`.

## Cara Pakai di Setiap Perangkat

### 1. Android (Tombol Share Native via PWA)
> **Catatan:** Android Chrome mewajibkan **HTTPS** (selain `localhost`) agar aplikasi bisa di-install sebagai PWA dan muncul di menu Share. Untuk akses dari HP, jalankan di VPS (HTTPS) atau expose port `8000` dengan **Cloudflare Tunnel** (`cloudflared tunnel --url http://localhost:8000`) / **Tailscale Serve**.
1. Buka URL ShareDL di **Chrome Android**.
2. Tap menu **⋮ -> Install app / Add to Home screen**.
3. Buka YouTube/TikTok/Instagram -> tap **Share -> ShareDL** -> video otomatis terproses dan terunduh.

### 2. iPhone / iPad (Apple Shortcuts)
1. Buka aplikasi **Shortcuts** -> buat Shortcut baru -> aktifkan **Show in Share Sheet** (terima URLs & Text).
2. Tambahkan action **Get Contents of URL** ke:
   `https://<domain-kamu>/api/download?url=<Shortcut Input>&preset=best`
3. Tambahkan action **Save to Photo Album** (atau **Save File**).

### 3. PC / Laptop
- Buka web ShareDL dan paste link, atau drag tombol **Bookmarklet** dari menu **Setup Share** ke Bookmark Bar browser.
