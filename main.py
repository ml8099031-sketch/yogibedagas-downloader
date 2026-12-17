import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import requests
from bs4 import BeautifulSoup

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>All-in-One Downloader</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0; padding: 16px; background: #f2f4f7; color: #111827;
      display: flex; justify-content: center; min-height: 100vh;
    }
    .container { width: 100%; max-width: 460px; display: flex; flex-direction: column; gap: 14px; }
    .card {
      background: #fff; border-radius: 16px; padding: 20px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.06);
    }
    h1 { margin: 0 0 6px; font-size: 20px; text-align: center; }
    .subtitle { margin: 0 0 14px; font-size: 12.5px; color: #6b7280; text-align: center; line-height: 1.5; }
    .badges { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-bottom: 16px; }
    .badge {
      font-size: 11px; font-weight: 600; padding: 4px 10px;
      border-radius: 999px; background: #f3f4f6; color: #374151;
    }
    label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 6px; }
    input[type="text"] {
      width: 100%; padding: 12px 14px; border: 1.5px solid #d1d5db;
      border-radius: 10px; font-size: 14px; outline: none;
    }
    .row { display: flex; gap: 8px; margin-top: 10px; }
    button {
      width: 100%; padding: 12px; border: none; border-radius: 10px;
      font-size: 14px; font-weight: 600; cursor: pointer;
    }
    .btn-primary { background: #111827; color: #fff; margin-top: 10px; }
    .btn-primary:disabled { background: #9ca3af; }
    .btn-secondary { background: #f3f4f6; color: #111827; border: 1px solid #e5e7eb; }
    .btn-dl {
      display: block; text-align: center; text-decoration: none; background: #16a34a;
      color: #fff; padding: 12px; border-radius: 10px; font-weight: 600; font-size: 14px; margin-top: 12px;
    }
    video, img { width: 100%; max-height: 400px; border-radius: 12px; background: #000; object-fit: contain; display: block; }
    .error-box { background: #fef2f2; color: #dc2626; border: 1px solid #fecaca; border-radius: 12px; padding: 12px; font-size: 13px; line-height: 1.5; }
    .meta { font-size: 12px; color: #6b7280; margin-top: 8px; word-break: break-all; }
    .plat-tag {
      display: inline-block; font-size: 11px; font-weight: 700; text-transform: uppercase;
      background: #111827; color: #fff; padding: 3px 8px; border-radius: 6px; margin-bottom: 10px;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="card">
      <h1>All-in-One Downloader</h1>
      <p class="subtitle">Tempel link postingan atau video publik dari platform di bawah</p>
      <div class="badges">
        <span class="badge">Threads</span>
        <span class="badge">Facebook</span>
        <span class="badge">TikTok</span>
        <span class="badge">Instagram</span>
        <span class="badge">X / Twitter</span>
      </div>
      <label for="urlInput">Link Media</label>
      <input type="text" id="urlInput" placeholder="https://..." />
      <div class="row">
        <button class="btn-secondary" onclick="pasteLink()">Tempel</button>
        <button class="btn-secondary" onclick="clearLink()">Hapus</button>
      </div>
      <button class="btn-primary" id="fetchBtn" onclick="fetchMedia()">Ambil Media</button>
    </div>
    <div id="resultArea"></div>
  </div>
  <script>
    async function pasteLink() {
      try {
        document.getElementById('urlInput').value = (await navigator.clipboard.readText()).trim();
      } catch (e) {
        alert('Tempel manual di kolom input ya.');
      }
    }
    function clearLink() {
      document.getElementById('urlInput').value = '';
      document.getElementById('resultArea').innerHTML = '';
    }
    async function fetchMedia() {
      const url = document.getElementById('urlInput').value.trim();
      const btn = document.getElementById('fetchBtn');
      const resultArea = document.getElementById('resultArea');
      if (!url) {
        resultArea.innerHTML = '<div class="card error-box">Masukkan link terlebih dahulu.</div>';
        return;
      }
      btn.disabled = true; btn.textContent = 'Mengambil data...'; resultArea.innerHTML = '';
      try {
        const res = await fetch('/api/download?url=' + encodeURIComponent(url));
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Gagal mengambil media.');
        const isVideo = data.type === 'video';
        resultArea.innerHTML = `
          <div class="card">
            <span class="plat-tag">${data.platform || 'Media'}</span>
            ${isVideo ? `<video controls playsinline src="${data.media_url}"></video>` : `<img src="${data.media_url}" />`}
            <a class="btn-dl" href="${data.media_url}" target="_blank" download>Download ${isVideo ? 'Video (MP4)' : 'Gambar (JPG)'}</a>
            <div class="meta">${data.title ? data.title : data.resolved_url}</div>
          </div>`;
      } catch (err) {
        resultArea.innerHTML = `<div class="card error-box"><b>Gagal:</b> ${err.message}</div>`;
      } finally {
        btn.disabled = false; btn.textContent = 'Ambil Media';
      }
    }
  </script>
</body>
</html>
"""

HEADERS_MOBILE = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
}

HEADERS_FB = {
    "User-Agent": "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
}

def fetch_tiktok(url):
    # Jalur 1: API tikwm (timeout singkat 10 detik supaya tidak macet)
    try:
        r = requests.get(
            "https://www.tikwm.com/api/",
            params={"url": url},
            headers={"User-Agent": HEADERS_MOBILE["User-Agent"], "Accept": "application/json"},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            if data.get("code") == 0 and data.get("data"):
                d = data["data"]
                if d.get("play"):
                    return {"platform": "TikTok", "type": "video", "media_url": d["play"], "title": d.get("title", ""), "resolved_url": url}
                if d.get("images"):
                    return {"platform": "TikTok", "type": "image", "media_url": d["images"][0], "title": d.get("title", ""), "resolved_url": url}
    except Exception:
        pass

    # Jalur 2 (Cadangan): Langsung ambil metadata dari halaman TikTok
    resp = requests.get(url, headers=HEADERS_MOBILE, allow_redirects=True, timeout=15)
    resp.raise_for_status()
    html = resp.text
    for pat in [
        r'"playAddr":"(https:[^"]+)"',
        r'"downloadAddr":"(https:[^"]+)"',
    ]:
        m = re.search(pat, html)
        if m:
            video_url = m.group(1).replace("\\u002F", "/").replace("\\u0026", "&").replace("\\/", "/")
            return {"platform": "TikTok", "type": "video", "media_url": video_url, "resolved_url": resp.url}

    soup = BeautifulSoup(html, "html.parser")
    og_video = soup.find("meta", property="og:video")
    if og_video and og_video.get("content"):
        return {"platform": "TikTok", "type": "video", "media_url": og_video["content"], "resolved_url": resp.url}

    raise ValueError("Server TikTok/tikwm sedang lambat atau video dibatasi. Coba ulangi beberapa saat lagi atau gunakan link panjang TikTok.")

def fetch_twitter(url):
    m = re.search(r'(?:twitter\.com|x\.com)/([^/]+)/status/(\d+)', url)
    if not m:
        raise ValueError("Format link X/Twitter tidak valid.")
    api_url = f"https://api.fxtwitter.com/{m.group(1)}/status/{m.group(2)}"
    r = requests.get(api_url, headers={"User-Agent": HEADERS_MOBILE["User-Agent"]}, timeout=15)
    r.raise_for_status()
    tweet = r.json().get("tweet", {})
    media = tweet.get("media", {})
    if media.get("videos"):
        return {"platform": "X / Twitter", "type": "video", "media_url": media["videos"][0]["url"], "title": tweet.get("text", ""), "resolved_url": url}
    if media.get("photos"):
        return {"platform": "X / Twitter", "type": "image", "media_url": media["photos"][0]["url"], "title": tweet.get("text", ""), "resolved_url": url}
    raise ValueError("Media X/Twitter tidak ditemukan.")

def fetch_meta_generic(url, platform_name):
    resp = requests.get(url, headers=HEADERS_FB, allow_redirects=True, timeout=15)
    resp.raise_for_status()
    html = resp.text
    soup = BeautifulSoup(html, "html.parser")

    # 1. Cek og:video
    og_video = soup.find("meta", property="og:video") or soup.find("meta", property="og:video:secure_url")
    if og_video and og_video.get("content"):
        return {"platform": platform_name, "type": "video", "media_url": og_video["content"], "resolved_url": resp.url}

    # 2. Khusus Facebook: cari playable_url_quality_hd / playable_url
    if platform_name == "Facebook":
        for pat in [
            r'"playable_url_quality_hd":"(https:[^"]+)"',
            r'"playable_url":"(https:[^"]+)"',
            r'"browser_native_hd_url":"(https:[^"]+)"',
            r'"browser_native_sd_url":"(https:[^"]+)"',
        ]:
            m = re.search(pat, html)
            if m:
                video_url = m.group(1).replace("\\/", "/").replace("\\u0026", "&").replace("\\u0025", "%")
                return {"platform": "Facebook", "type": "video", "media_url": video_url, "resolved_url": resp.url}

    # 3. Cari link .mp4 umum di script
    mp4_matches = re.findall(r'"url":"(https:[^"]+\.mp4[^"]*)"', html)
    if not mp4_matches:
        mp4_matches = re.findall(r'(https:\\/\\/[^"\\]+\.mp4[^"\\]*)', html)
    if mp4_matches:
        video_url = mp4_matches[0].replace("\\/", "/").replace("\\u0026", "&")
        return {"platform": platform_name, "type": "video", "media_url": video_url, "resolved_url": resp.url}

    # 4. Fallback gambar
    og_image = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
    if og_image and og_image.get("content"):
        return {"platform": platform_name, "type": "image", "media_url": og_image["content"], "resolved_url": resp.url}

    raise ValueError(f"Media {platform_name} tidak ditemukan. Pastikan postingan bersifat publik dan bukan link pendek /share/ yang terkunci.")

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_CONTENT.encode("utf-8"))
            return

        if parsed.path == "/api/download":
            url = parse_qs(parsed.query).get("url", [""])[0].strip()
            if not url:
                return self.send_json(400, {"detail": "URL kosong."})
            if not url.startswith("http"):
                url = "https://" + url.lstrip("/")

            low = url.lower()
            try:
                if "tiktok.com" in low:
                    result = fetch_tiktok(url)
                elif "twitter.com" in low or "x.com" in low:
                    result = fetch_twitter(url)
                elif "facebook.com" in low or "fb.watch" in low or "fb.com" in low:
                    result = fetch_meta_generic(url, "Facebook")
                elif "instagram.com" in low:
                    result = fetch_meta_generic(url, "Instagram")
                elif "threads.net" in low or "threads.com" in low:
                    result = fetch_meta_generic(url, "Threads")
                else:
                    return self.send_json(400, {"detail": "Platform belum didukung. Gunakan link Threads, FB, TikTok, IG, atau X."})
                return self.send_json(200, result)
            except requests.exceptions.Timeout:
                return self.send_json(504, {"detail": "Server tujuan terlalu lama merespons (timeout). Coba buka link-nya di Chrome dulu untuk dapat link asli, lalu ulangi."})
            except Exception as e:
                return self.send_json(502, {"detail": str(e)})

        self.send_json(404, {"detail": "Endpoint tidak ditemukan"})

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Server jalan di port {port}")
    server.serve_forever()
