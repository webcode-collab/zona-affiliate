import asyncio
from datetime import datetime, timedelta, timezone
import glob
import json
import os
import random
import shutil
import subprocess
import urllib.parse
import urllib.request

import edge_tts
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
import requests

WIB = timezone(timedelta(hours=7))
STATE_FILE = "status_affiliate.json"
CATALOG_FILE = "katalog_produk.json"
ASET_DIR = "aset_produk"
TEMP_DIR = "temp_affiliate"
REFRESH_OUT_FILE = "tiktok_refresh_terbaru.txt"
FLOW_URL = "https://flow.google.com"

KATALOG_DEFAULT = [
    {
        "kode": "JHG-01",
        "kategori": "Fashion & Perlengkapan Hujan",
        "nama": "Jas Hujan Gamis Syari Anti Rembes",
        "kata_kunci_aset": "gamis",
        "query_video": "raincoat woman walking rain fashion",
        "prompt_flow": (
            "Vertical 9:16 commercial product film, elegant Muslimah woman wearing a thick "
            "waterproof syari raincoat gamis walking gracefully on a wet city sidewalk in light rain, "
            "water droplets beading off the fabric, soft cinematic lighting, ultra smooth gimbal camera motion, no text"
        ),
        "skor_pencarian": 95,
        "komisi_est": "12% - 15%",
        "hooks": [
            "Musim hujan pakai gamis sering ribet dan bagian bawahnya basah kena cipratan? Coba pakai jas hujan model gamis ini!",
            "Hujan deras tetap anggun dan kering total! Jas hujan gamis bahan tebal anti rembes, gak perlu takut rok atau gamis basah lagi.",
        ],
        "cta": "Klik keranjang kuning di pojok kiri bawah sebelum warna favoritmu habis!",
        "caption": (
            "Musim hujan gak perlu takut gamis basah lagi! Bahan tebal, lebar, "
            "anti rembes sampai bawah. Cek keranjang kuning sekarang! "
            "#jashujangamis #fashionmuslimah #racuntiktok #shoptokopedia"
        ),
        "balasan_komentar": {
            "harga_promo": "Kak, untuk harga & promo terbaru bisa langsung cek di keranjang kuning ya, sering ada potongan/gratis ongkir.",
            "ukuran_bahan": "Bahan tebal anti rembes dengan potongan lebar supaya nyaman dipakai di atas gamis/outer kak.",
            "cara_order": "Klik ikon keranjang kuning di pojok kiri bawah video ini lalu pilih warna yang ready ya kak.",
        },
    },
    {
        "kode": "CSP-02",
        "kategori": "Aksesoris & Perlengkapan Hujan",
        "nama": "Cover Sepatu Hujan PVC Anti Slip",
        "kata_kunci_aset": "sepatu",
        "query_video": "rainy street shoes puddle walking",
        "prompt_flow": (
            "Vertical 9:16 close-up commercial shot of clean sneakers protected by thick transparent "
            "waterproof PVC rain shoe covers with anti-slip rubber soles stepping confidently over a wet puddle, "
            "crystal clear water droplets, modern daylight, smooth low-angle tracking shot, no text"
        ),
        "skor_pencarian": 90,
        "komisi_est": "10% - 15%",
        "hooks": [
            "Sepatu mahal rusak dan bau apek gara-gara kehujanan di jalan? Langsung bungkus pakai cover sepatu PVC anti slip ini!",
            "Gak perlu nyeker lagi pas hujan deras! Cover sepatu hujan elastis dengan sol karet bergerigi, anti licin dan gampang dilipat.",
        ],
        "cta": "Ambil promo gratis ongkirnya di keranjang kuning kiri bawah sekarang!",
        "caption": (
            "Selamatkan sepatumu dari becek dan hujan deras! Cover sepatu PVC tebal "
            "anti slip, tinggal slup langsung aman. Klik keranjang kuning! "
            "#coversepatu #perlengkapanhujan #racuntiktok #tiktokaffiliate"
        ),
        "balasan_komentar": {
            "harga_promo": "Detail harga & voucher aktif ada di keranjang kuning kiri bawah ya kak, silakan dicek.",
            "ukuran_bahan": "Material PVC lentur dengan sol anti slip supaya tidak licin saat melangkah kak.",
            "cara_order": "Tinggal klik keranjang kuning di bawah dan sesuaikan ukuran sepatu kakak ya.",
        },
    },
    {
        "kode": "SKN-03",
        "kategori": "Beauty & Skincare",
        "nama": "Serum & Skincare Barrier Hydrating",
        "kata_kunci_aset": "skincare",
        "query_video": "skincare routine serum glowing skin",
        "prompt_flow": (
            "Vertical 9:16 beauty commercial film, glass dropper bottle of hydrating barrier serum with golden "
            "dew droplets on a clean minimalist marble surface, soft morning sunlight, silky liquid texture, "
            "macro lens, ultra smooth slow-motion camera glide, no text"
        ),
        "skor_pencarian": 96,
        "komisi_est": "15% - 20%",
        "hooks": [
            "Kulit wajah terasa kering, kusam, dan gampang rewel? Ini urutan skincare harian yang paling banyak dicari buat jaga skin barrier!",
            "Rahasia kulit kelihatan lebih lembap dan segar tanpa ribet: cek detail produk perawatan wajah terlaris ini di keranjang kuning.",
        ],
        "cta": "Cek detail & promo paketnya di keranjang kuning sekarang juga!",
        "caption": (
            "Wajib masuk rutin harian buat jaga kelembapan kulit! Cek keranjang kuning "
            "sebelum kehabisan promo. #skincare #perawatanwajah #beautyfyp #racuntiktok"
        ),
        "balasan_komentar": {
            "harga_promo": "Untuk harga satuan atau bundling promo bisa langsung lihat di keranjang kuning ya kak.",
            "ukuran_bahan": "Cocok dipakai rutin pagi dan malam, pastikan sesuaikan dengan kebutuhan kulit kakak ya.",
            "cara_order": "Klik keranjang kuning di pojok kiri bawah untuk melihat varian dan stok terbarunya kak.",
        },
    },
    {
        "kode": "HOM-04",
        "kategori": "Home & Living",
        "nama": "Organizer & Perlengkapan Rumah Minimalis",
        "kata_kunci_aset": "rumah",
        "query_video": "modern home interior organization tidy",
        "prompt_flow": (
            "Vertical 9:16 aesthetic home organization film, hands neatly arranging sleek minimalist storage "
            "boxes on a modern wooden desk and kitchen shelf, warm natural daylight, clutter-free transformation, "
            "smooth gimbal pan shot, no text"
        ),
        "skor_pencarian": 94,
        "komisi_est": "10% - 18%",
        "hooks": [
            "Meja dan sudut rumah berantakan bikin mood turun? Solusi praktis biar ruangan langsung rapi dalam hitungan menit!",
            "Barang kecil receh yang bikin rumah auto estetik dan efisien—wajib banget punya di rumah!",
        ],
        "cta": "Klik keranjang kuning di bawah buat amankan harga promonya!",
        "caption": (
            "Bikin rumah lebih rapi dan nyaman tanpa makan banyak tempat. Cek keranjang "
            "kuning sekarang! #homeorganizer #dekorasirumah #perlengkapanrumah #fyp"
        ),
        "balasan_komentar": {
            "harga_promo": "Harga promo dan ongkir bisa langsung dicek lewat keranjang kuning di video ini ya kak.",
            "ukuran_bahan": "Desain ringkas dan kokoh untuk pemakaian harian di rumah maupun meja kerja kak.",
            "cara_order": "Silakan klik keranjang kuning kiri bawah lalu checkout sesuai varian yang diinginkan kak.",
        },
    },
    {
        "kode": "TCH-05",
        "kategori": "Gadget & Aksesoris HP",
        "nama": "Aksesoris Charging & Audio Harian",
        "kata_kunci_aset": "gadget",
        "query_video": "smartphone desk setup tech accessories",
        "prompt_flow": (
            "Vertical 9:16 sleek tech product film, magnetic wireless fast charger and compact wireless earbuds "
            "snapping onto a modern smartphone on a clean minimalist workspace, soft studio rim light, "
            "ultra smooth cinematic camera orbit, no text"
        ),
        "skor_pencarian": 91,
        "komisi_est": "8% - 14%",
        "hooks": [
            "Baterai HP sering nge-drop pas lagi mobilitas tinggi? Cek aksesoris praktis yang paling dicari anak muda & pekerja aktif!",
            "Upgrade perlengkapan HP harian biar makin praktis, cepat, dan anti ribet ke mana-mana.",
        ],
        "cta": "Lihat spesifikasi lengkap & promonya di keranjang kuning!",
        "caption": (
            "Aksesoris wajib buat teman aktivitas seharian. Klik keranjang kuning "
            "sebelum promonya berakhir! #aksesorishp #gadget #racuntiktok #fyp"
        ),
        "balasan_komentar": {
            "harga_promo": "Cek harga flash sale atau voucher aktif langsung di keranjang kuning ya kak.",
            "ukuran_bahan": "Kompatibel untuk penggunaan harian dan mudah dibawa ke mana saja kak.",
            "cara_order": "Klik keranjang kuning di kiri bawah video ini untuk cek stok & detailnya ya kak.",
        },
    },
]


def waktu_wib() -> datetime:
    return datetime.now(WIB)


def get_gemini_client() -> genai.Client | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as e:
        print(f"[Info Gemini Client] {e}", flush=True)
        return None


def load_catalog() -> list[dict]:
    if not os.path.exists(CATALOG_FILE):
        with open(CATALOG_FILE, "w", encoding="utf-8") as f:
            json.dump(KATALOG_DEFAULT, f, ensure_ascii=False, indent=2)
        return [dict(item) for item in KATALOG_DEFAULT]
    try:
        with open(CATALOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                return data
    except Exception:
        pass
    return [dict(item) for item in KATALOG_DEFAULT]


def save_catalog(katalog: list[dict]) -> None:
    with open(CATALOG_FILE, "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=2)


def riset_produk_google_workflow(katalog: list[dict], state: dict) -> tuple[list[dict], dict]:
    """
    Vina menggunakan Gemini untuk meriset produk fisik viral TikTok/ShopTokopedia
    dan menyiapkan prompt sinematik untuk Google Flow.
    """
    diperbarui = [dict(item) for item in katalog]
    client = get_gemini_client()

    if client:
        try:
            prompt_riset = (
                "Kamu adalah Vina, Product Trend Scout untuk TikTok Affiliate & ShopTokopedia Indonesia. "
                "Berikan 1 produk fisik yang sedang tinggi permintaannya di Indonesia saat ini. "
                "Keluarkan HANYA JSON valid tanpa markdown dengan struktur persis:\n"
                '{"kode":"PRD-AUTO","kategori":"...","nama":"...","kata_kunci_aset":"...",'
                '"query_video":"english search query for stock video",'
                '"prompt_flow":"detailed vertical 9:16 cinematic commercial scene prompt in English for Google Flow, smooth camera movement, realistic product showcase, no text on screen",'
                '"skor_pencarian":95,"komisi_est":"10% - 18%",'
                '"hooks":["hook 1 bahasa indonesia","hook 2 bahasa indonesia"],'
                '"cta":"ajakan klik keranjang kuning",'
                '"caption":"caption tiktok bahasa indonesia dengan hashtag relevan",'
                '"balasan_komentar":{"harga_promo":"...","ukuran_bahan":"...","cara_order":"..."}}'
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt_riset,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.8,
                ),
            )
            if resp and resp.text:
                produk_ai = json.loads(resp.text.strip())
                if isinstance(produk_ai, dict) and produk_ai.get("nama"):
                    produk_ai["kode"] = f"FLW-{random.randint(100, 999)}"
                    nama_sudah_ada = {p.get("nama", "").lower() for p in diperbarui}
                    if produk_ai["nama"].lower() not in nama_sudah_ada:
                        diperbarui.insert(0, produk_ai)
                        diperbarui = diperbarui[:15]
                    save_catalog(diperbarui)
                    teratas = sorted(diperbarui, key=lambda x: int(x.get("skor_pencarian", 0)), reverse=True)[:4]
                    state["watchlist"] = [
                        {
                            "title": f"[{p.get('kategori', 'Umum')}] {p['nama']}",
                            "url": "https://webcode-collab.github.io/zona-affiliate/",
                            "engagement_score": int(p.get("skor_pencarian", 90)) * 55,
                            "dub_type": f"Komisi {p.get('komisi_est', '12%')} • Google Flow 60fps",
                        }
                        for p in teratas
                    ]
                    return diperbarui, produk_ai
        except Exception as e:
            print(f"[Info Riset Gemini] Fallback ke katalog lokal: {e}", flush=True)

    for item in diperbarui:
        skor_awal = int(item.get("skor_pencarian", 90))
        item["skor_pencarian"] = max(85, min(99, skor_awal + random.choice([-1, 0, 1, 2])))
    save_catalog(diperbarui)

    teratas = sorted(diperbarui, key=lambda x: int(x.get("skor_pencarian", 0)), reverse=True)[:4]
    state["watchlist"] = [
        {
            "title": f"[{p.get('kategori', 'Umum')}] {p['nama']}",
            "url": "https://webcode-collab.github.io/zona-affiliate/",
            "engagement_score": int(p.get("skor_pencarian", 85)) * 55,
            "dub_type": f"Komisi {p.get('komisi_est', '10%')} • Google Flow 60fps",
        }
        for p in teratas
    ]
    bobot = [max(int(item.get("skor_pencarian", 80)), 10) for item in diperbarui]
    return diperbarui, dict(random.choices(diperbarui, weights=bobot, k=1)[0])


def susun_naskah_tio(produk: dict) -> tuple[str, str, list[dict]]:
    client = get_gemini_client()
    if client:
        try:
            prompt_tio = (
                f"Buatkan copywriting TikTok Affiliate Bahasa Indonesia yang natural dan persuasif untuk produk:\n"
                f"Nama: {produk['nama']}\nKategori: {produk.get('kategori', 'Umum')}\n"
                f"Keluarkan HANYA JSON valid:\n"
                '{"hook":"1 kalimat pembuka 12-18 kata untuk voiceover","caption":"caption singkat + hashtag","cta":"ajakan keranjang kuning"}'
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt_tio,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.85,
                ),
            )
            if resp and resp.text:
                hasil = json.loads(resp.text.strip())
                hook = hasil.get("hook") or random.choice(produk.get("hooks") or [produk["nama"]])
                cta = hasil.get("cta") or produk.get("cta", "Cek keranjang kuning sekarang!")
                caption = f"{hasil.get('caption', produk.get('caption', ''))} {cta}".strip()
                balasan_map = produk.get("balasan_komentar") or {}
                draf_komentar = [
                    {"topik": "Harga & Promo", "balasan": balasan_map.get("harga_promo", "Cek promo & harga di keranjang kuning ya kak.")},
                    {"topik": "Detail & Varian", "balasan": balasan_map.get("ukuran_bahan", "Detail bahan/varian ada di deskripsi keranjang kuning ya kak.")},
                    {"topik": "Cara Checkout", "balasan": balasan_map.get("cara_order", "Klik keranjang kuning di kiri bawah video lalu checkout ya kak.")},
                ]
                return hook, caption, draf_komentar
        except Exception as e:
            print(f"[Info Tio Gemini] {e}", flush=True)

    hooks_dasar = list(produk.get("hooks") or [f"Rekomendasi populer: {produk['nama']}!"])
    hook_terpilih = random.choice(hooks_dasar)
    cta = produk.get("cta", "Cek keranjang kuning sekarang!")
    caption_final = f"{produk.get('caption', produk['nama'])} {cta}".strip()
    balasan_map = produk.get("balasan_komentar") or {}
    draf_komentar = [
        {"topik": "Harga & Promo", "balasan": balasan_map.get("harga_promo", "Cek promo & harga di keranjang kuning ya kak.")},
        {"topik": "Detail & Varian", "balasan": balasan_map.get("ukuran_bahan", "Detail bahan/varian ada di deskripsi keranjang kuning ya kak.")},
        {"topik": "Cara Checkout", "balasan": balasan_map.get("cara_order", "Klik keranjang kuning di kiri bawah video lalu checkout ya kak.")},
    ]
    return hook_terpilih, caption_final, draf_komentar


def load_state() -> dict:
    default_state = {
        "office_open": True,
        "last_updated": "",
        "active_work": 0,
        "total_drafts": 0,
        "watchlist": [],
        "latest_promo": {},
        "comment_replies": [],
        "logs": [],
        "crew": {
            "vina": {"name": "Vina", "role": "Google AI Trend & Product Scout", "division": "Riset Tren & Prompt Flow", "status": "Standby", "bubble": "Siap riset produk viral"},
            "bima": {"name": "Bima", "role": "Google Flow & 60FPS Video Editor", "division": "Generate Google Flow & Render 1080p 60fps", "status": "Standby", "bubble": "Siap buat video via Google Flow"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Product Manager", "division": "Manajemen Produk & Inbox Draft", "status": "Standby", "bubble": "Siap kelola produk & draf TikTok"},
            "tio": {"name": "Tio", "role": "AI Copywriter & CTR Specialist", "division": "Naskah Gemini, Komen & CTA", "status": "Standby", "bubble": "Menyiapkan hook & balasan komen"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Katalog & Google Flow Pipeline", "status": "Monitoring", "bubble": "Mengawasi pipeline Google Flow 60fps"},
        },
    }
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                default_state.update(loaded)
                if "crew" in loaded and isinstance(loaded["crew"], dict):
                    default_state["crew"].update(loaded["crew"])
        except Exception:
            pass
    return default_state


def save_state(state: dict) -> None:
    state["last_updated"] = waktu_wib().strftime("%Y-%m-%d %H:%M:%S WIB")
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def tambah_log(state: dict, pesan: str) -> None:
    jam_str = waktu_wib().strftime("%H:%M:%S WIB")
    logs = state.get("logs", [])
    logs.insert(0, f"[{jam_str}] {pesan}")
    state["logs"] = logs[:30]
    print(f"[{jam_str}] {pesan}", flush=True)
    save_state(state)


def set_staf(state: dict, key: str, status: str, bubble: str) -> None:
    if key in state["crew"]:
        state["crew"][key]["status"] = status
        state["crew"][key]["bubble"] = bubble
    save_state(state)


def kirim_telegram_bos(pesan_teks: str, video_file: str | None = None) -> None:
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tg_token or not tg_chat_id:
        return
    try:
        url_msg = f"https://api.telegram.org/bot{tg_token}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": tg_chat_id, "text": pesan_teks}).encode("utf-8")
        urllib.request.urlopen(url_msg, data=data, timeout=15)
        if video_file and os.path.exists(video_file):
            with open(video_file, "rb") as vf:
                requests.post(
                    f"https://api.telegram.org/bot{tg_token}/sendVideo",
                    data={"chat_id": tg_chat_id, "caption": "Preview Video Google Flow 9:16 60FPS"},
                    files={"video": vf},
                    timeout=90,
                )
    except Exception as e:
        print(f"Info Telegram: {e}", flush=True)


async def buat_suara_promo_id(teks_naskah: str, audio_out: str) -> None:
    communicate = edge_tts.Communicate(teks_naskah, "id-ID-GadisNeural", rate="+6%")
    await communicate.save(audio_out)


def _normalkan_cookies_playwright(raw_text: str) -> list[dict]:
    """
    Mendukung input cookies dalam format JSON (Cookie-Editor)
    MAUPUN format Netscape HTTP Cookie File (teks tab-separated).
    """
    text = raw_text.strip()
    if not text:
        return []

    valid_same_site = {"Strict", "Lax", "None"}
    cleaned: list[dict] = []

    if text.startswith("["):
        try:
            raw_cookies = json.loads(text)
            for c in raw_cookies:
                if not isinstance(c, dict) or "name" not in c or "value" not in c:
                    continue
                item = {
                    "name": str(c["name"]),
                    "value": str(c["value"]),
                    "domain": str(c.get("domain", ".google.com")),
                    "path": str(c.get("path", "/")),
                    "httpOnly": bool(c.get("httpOnly", False)),
                    "secure": bool(c.get("secure", True)),
                }
                ss = str(c.get("sameSite", "Lax")).capitalize()
                if ss == "No_restriction":
                    ss = "None"
                item["sameSite"] = ss if ss in valid_same_site else "Lax"
                if c.get("expirationDate"):
                    item["expires"] = float(c["expirationDate"])
                cleaned.append(item)
            return cleaned
        except Exception:
            pass

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        http_only = False
        if line.startswith("#HttpOnly_"):
            http_only = True
            line = line[len("#HttpOnly_"):]
        elif line.startswith("#"):
            continue

        parts = line.split("\t")
        if len(parts) < 7:
            continue

        domain, _flag, path, secure_str, expires_str, name, value = parts[:7]
        item = {
            "name": name.strip(),
            "value": value.strip(),
            "domain": domain.strip(),
            "path": path.strip() or "/",
            "httpOnly": http_only,
            "secure": secure_str.strip().upper() == "TRUE",
            "sameSite": "Lax",
        }
        try:
            exp_val = float(expires_str.strip())
            if exp_val > 0:
                item["expires"] = exp_val
        except ValueError:
            pass
        cleaned.append(item)

    return cleaned


def generate_video_google_flow(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
    """
    Bima mengoperasikan Google Flow (flow.google.com) secara otomatis
    lewat Playwright menggunakan GOOGLE_FLOW_COOKIES_JSON.
    """
    cookies_env = os.environ.get("GOOGLE_FLOW_COOKIES_JSON", "").strip()
    if not cookies_env:
        return False, "GOOGLE_FLOW_COOKIES_JSON belum diisi di GitHub Secrets"

    cookies = _normalkan_cookies_playwright(cookies_env)
    if not cookies:
        return False, "Format cookies Google Flow tidak valid"

    prompt_flow = produk.get("prompt_flow") or (
        f"Vertical 9:16 commercial product showcase video of {produk.get('nama', 'trending product')}, "
        "clean studio lighting, ultra smooth gimbal camera motion, realistic details, no text"
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 900},
                accept_downloads=True,
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
                ),
            )
            context.add_cookies(cookies)
            page = context.new_page()

            captured_mp4_urls: list[str] = []

            def on_response(resp):
                try:
                    url = resp.url
                    ct = resp.headers.get("content-type", "")
                    if ("video/mp4" in ct or ".mp4" in url) and resp.status in (200, 206):
                        if ("googleusercontent.com" in url or "googleapis.com" in url) and not url.startswith("blob:"):
                            captured_mp4_urls.append(url)
                except Exception:
                    pass

            page.on("response", on_response)
            page.goto(FLOW_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)

            if "accounts.google.com" in page.url:
                browser.close()
                return False, "Sesi Google Flow expired — perbarui GOOGLE_FLOW_COOKIES_JSON"

            for label_btn in ["New project", "Create with Flow", "Buat project baru", "Get started"]:
                btn = page.get_by_role("button", name=label_btn, exact=False).first
                if btn.count() > 0 and btn.is_visible():
                    btn.click()
                    page.wait_for_timeout(3500)
                    break

            for ratio_text in ["9:16", "Portrait"]:
                ratio_opt = page.get_by_text(ratio_text, exact=False).first
                if ratio_opt.count() > 0 and ratio_opt.is_visible():
                    try:
                        ratio_opt.click()
                        page.wait_for_timeout(1000)
                        break
                    except Exception:
                        pass

            prompt_box = page.locator("textarea, [contenteditable='true'], input[type='text']").first
            if prompt_box.count() == 0:
                browser.close()
                return False, "Kolom prompt Google Flow tidak ditemukan"

            prompt_box.click()
            prompt_box.fill(prompt_flow)
            page.wait_for_timeout(1000)

            submitted = False
            for gen_label in ["Generate", "Create", "Buat", "Send"]:
                gen_btn = page.get_by_role("button", name=gen_label, exact=False).last
                if gen_btn.count() > 0 and gen_btn.is_visible() and gen_btn.is_enabled():
                    gen_btn.click()
                    submitted = True
                    break
            if not submitted:
                prompt_box.press("Enter")

            video_src_url = None
            for _ in range(42):
                page.wait_for_timeout(5000)
                vid_loc = page.locator("video[src]").last
                if vid_loc.count() > 0:
                    src = vid_loc.get_attribute("src")
                    if src and src.startswith("http"):
                        video_src_url = src
                        break
                if captured_mp4_urls:
                    video_src_url = captured_mp4_urls[-1]
                    break

            if video_src_url:
                api_req = context.request.get(video_src_url, timeout=60000)
                if api_req.ok:
                    with open(raw_clip_out, "wb") as f:
                        f.write(api_req.body())
                    if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 20000:
                        browser.close()
                        return True, "Google Flow AI (flow.google.com)"

            dl_btn = page.get_by_role("button", name="Download", exact=False).last
            if dl_btn.count() > 0 and dl_btn.is_visible():
                with page.expect_download(timeout=45000) as download_info:
                    dl_btn.click()
                download = download_info.value
                download.save_as(raw_clip_out)
                if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 20000:
                    browser.close()
                    return True, "Google Flow AI (Download Direct)"

            browser.close()
    except Exception as e:
        print(f"[Info Google Flow] Beralih ke cadangan: {e}", flush=True)

    return False, "Google Flow belum menghasilkan file video pada siklus ini"


def ambil_klip_cadangan_hd(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
    """
    Cadangan video otomatis tanpa memerlukan API key apa pun (Wikimedia Commons).
    """
    query = produk.get("query_video") or f"{produk.get('nama', '')} product"
    try:
        r_wm = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            headers={"User-Agent": "ZonaAffiliateBot/1.0 (https://github.com/webcode-collab)"},
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": f"filetype:video {query}",
                "gsrnamespace": 6,
                "gsrlimit": 6,
                "prop": "imageinfo",
                "iiprop": "url|mime|size",
                "format": "json",
            },
            timeout=20,
        )
        if r_wm.status_code == 200:
            pages = (r_wm.json().get("query") or {}).get("pages") or {}
            page_list = list(pages.values())
            random.shuffle(page_list)
            for pg in page_list:
                ii = (pg.get("imageinfo") or [{}])[0]
                mime = ii.get("mime", "")
                v_url = ii.get("url", "")
                if v_url and ("mp4" in mime or "webm" in mime):
                    dl = requests.get(
                        v_url,
                        headers={"User-Agent": "ZonaAffiliateBot/1.0 (https://github.com/webcode-collab)"},
                        timeout=45,
                        stream=True,
                    )
                    if dl.status_code == 200:
                        with open(raw_clip_out, "wb") as f:
                            for chunk in dl.iter_content(chunk_size=65536):
                                if chunk:
                                    f.write(chunk)
                        if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 15000:
                            return True, f"Wikimedia Commons ('{query}')"
    except Exception as e:
        print(f"[Info Wikimedia] {e}", flush=True)

    return False, "Klip stok tidak tersedia"


def buat_banner_overlay_transparan(produk: dict, hook_teks: str, overlay_png: str) -> None:
    w, h = 1080, 1920
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")

    draw.rounded_rectangle([(48, 150), (w - 48, 470)], radius=28, fill=(15, 23, 42, 195), outline=(250, 204, 21, 235), width=4)
    draw.rounded_rectangle([(48, 1440), (w - 180, 1610)], radius=24, fill=(15, 23, 42, 205), outline=(250, 204, 21, 235), width=4)

    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    font_path = next((p for p in font_paths if os.path.exists(p)), None)
    if font_path:
        font_judul = ImageFont.truetype(font_path, 46)
        font_isi = ImageFont.truetype(font_path, 34)
    else:
        font_judul = ImageFont.load_default()
        font_isi = ImageFont.load_default()

    kategori_label = produk.get("kategori", "TRENDING")[:24].upper()
    draw.text((82, 178), f"{kategori_label} • PILIHAN POPULER", fill=(250, 204, 21, 255), font=font_isi)

    kata_kata = hook_teks.split()
    baris_list = []
    baris_kini = ""
    for kata in kata_kata:
        calon = f"{baris_kini} {kata}".strip()
        if len(calon) <= 36:
            baris_kini = calon
        else:
            if baris_kini:
                baris_list.append(baris_kini)
            baris_kini = kata
    if baris_kini:
        baris_list.append(baris_kini)

    y_pos = 235
    for baris in baris_list[:3]:
        draw.text((82, y_pos), baris, fill=(255, 255, 255, 255), font=font_judul)
        y_pos += 58

    draw.text((82, 1472), "Cek Promo di Keranjang Kuning", fill=(255, 255, 255, 255), font=font_judul)
    draw.text((82, 1538), f"{produk['nama'][:34]}", fill=(250, 204, 21, 255), font=font_isi)

    canvas.save(overlay_png, "PNG")


def siapkan_gambar_dasar_hd(produk: dict, base_img_out: str) -> None:
    w, h = 1440, 2560
    os.makedirs(ASET_DIR, exist_ok=True)
    pola = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        pola.extend(glob.glob(os.path.join(ASET_DIR, ext)))
        pola.extend(glob.glob(os.path.join(ASET_DIR, ext.upper())))

    kata_kunci = produk.get("kata_kunci_aset", "").lower()
    cocok = [g for g in pola if kata_kunci and kata_kunci in os.path.basename(g).lower()]
    kandidat = cocok if cocok else pola
    random.shuffle(kandidat)

    for cal in kandidat:
        try:
            with Image.open(cal) as raw:
                img = raw.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
                img.save(base_img_out, quality=95)
                return
        except Exception:
            continue

    bg = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(bg)
    for y in range(0, h, 8):
        ratio = y / max(h, 1)
        draw.line([(0, y), (w, y)], fill=(int(15 + 25 * ratio), int(23 + 30 * ratio), int(42 + 45 * ratio)), width=8)
    bg.save(base_img_out, quality=95)


def bersihkan_temp_lama(simpan_file: str | None = None) -> None:
    if not os.path.isdir(TEMP_DIR):
        return
    for nama in os.listdir(TEMP_DIR):
        jalur = os.path.join(TEMP_DIR, nama)
        if simpan_file and os.path.abspath(jalur) == os.path.abspath(simpan_file):
            continue
        try:
            if os.path.isfile(jalur) or os.path.islink(jalur):
                os.unlink(jalur)
            elif os.path.isdir(jalur):
                shutil.rmtree(jalur)
        except Exception:
            pass


def render_video_bima_60fps(produk: dict, hook_teks: str, video_out: str) -> tuple[str, str]:
    """
    Merender video vertikal 1080x1920 @ 60fps:
    1. Google Flow (flow.google.com)
    2. Wikimedia Commons Video (tanpa API key)
    3. Smooth Ken Burns Zoom-In 60fps (foto produk lokal / studio HD)
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    raw_clip_path = os.path.join(TEMP_DIR, f"flow_or_web_{produk['kode']}.mp4")
    overlay_path = os.path.join(TEMP_DIR, f"overlay_{produk['kode']}.png")
    base_img_path = os.path.join(TEMP_DIR, f"base_{produk['kode']}.jpg")

    naskah_suara = f"{hook_teks} {produk.get('cta', '')}".strip()
    asyncio.run(buat_suara_promo_id(naskah_suara, audio_path))
    buat_banner_overlay_transparan(produk, hook_teks, overlay_path)

    ada_klip, sumber_info = generate_video_google_flow(produk, raw_clip_path)
    if not ada_klip:
        ada_klip, sumber_info = ambil_klip_cadangan_hd(produk, raw_clip_path)

    if ada_klip and os.path.exists(raw_clip_path):
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,setsar=1,fps=60[bg];"
            "[bg][1:v]overlay=0:0:format=auto[vout]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", raw_clip_path,
            "-i", overlay_path,
            "-i", audio_path,
            "-filter_complex", filter_complex,
            "-map", "[vout]",
            "-map", "2:a",
            "-r", "60",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k",
            "-shortest",
            "-movflags", "+faststart",
            video_out,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        bersihkan_temp_lama(simpan_file=video_out)
        return video_out, sumber_info

    siapkan_gambar_dasar_hd(produk, base_img_path)
    filter_complex = (
        "[0:v]zoompan=z='min(zoom+0.0006,1.18)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        "s=1080x1920:fps=60[bg];"
        "[bg][1:v]overlay=0:0:format=auto[vout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "60", "-i", base_img_path,
        "-i", overlay_path,
        "-i", audio_path,
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "2:a",
        "-r", "60",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        video_out,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bersihkan_temp_lama(simpan_file=video_out)
    return video_out, "Smooth Ken Burns 60FPS (Aset/Studio HD)"


def dapatkan_access_token_tiktok() -> tuple[str | None, str]:
    client_key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
    client_secret = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()

    if not client_key or not client_secret or not refresh_token:
        return None, "Kredensial TikTok belum lengkap di GitHub Secrets."

    try:
        res = requests.post(
            "https://open.tiktokapis.com/v2/oauth/token/",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Cache-Control": "no-cache",
            },
            data={
                "client_key": client_key,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            timeout=30,
        )
        payload = res.json()
        access_token = payload.get("access_token")
        if access_token:
            new_refresh = payload.get("refresh_token")
            if new_refresh:
                with open(REFRESH_OUT_FILE, "w", encoding="utf-8") as rf:
                    rf.write(new_refresh.strip() + "\n")
            return access_token, "Access token Sandbox aktif."
        return None, f"Gagal refresh token: {payload.get('error_description', payload)}"
    except Exception as e:
        return None, f"Error koneksi refresh token: {e}"


def kirim_draft_ke_tiktok_maya(video_path: str, caption_teks: str) -> str:
    access_token, info_token = dapatkan_access_token_tiktok()
    if not access_token:
        return f"Draft Lokal 60FPS Siap ({info_token})"

    try:
        file_size = os.path.getsize(video_path)
        init_res = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json={
                "post_info": {
                    "title": caption_teks[:150],
                },
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": file_size,
                    "chunk_size": file_size,
                    "total_chunk_count": 1,
                },
            },
            timeout=30,
        ).json()

        data_obj = init_res.get("data") or {}
        upload_url = data_obj.get("upload_url")
        publish_id = data_obj.get("publish_id", "")

        if not upload_url:
            err_msg = (init_res.get("error") or {}).get("message") or str(init_res)
            return f"Gagal init draft TikTok: {err_msg}"

        with open(video_path, "rb") as vf:
            put_res = requests.put(
                upload_url,
                headers={
                    "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
                    "Content-Type": "video/mp4",
                },
                data=vf,
                timeout=120,
            )

        if put_res.status_code in (200, 201, 204):
            return f"Terkirim ke Draft TikTok Sandbox (ID: {publish_id or 'OK'})"
        return f"Gagal unggah chunk video (HTTP {put_res.status_code})"
    except Exception as e:
        return f"Error kirim draft TikTok: {e}"


def jalankan_shift_affiliate() -> None:
    state = load_state()
    katalog_awal = load_catalog()
    state["active_work"] = 1
    set_staf(state, "reza", "Monitoring", "Menjalankan Google Flow Pipeline & render 60fps")
    tambah_log(state, "Shift otomatis dimulai — Vina riset tren produk & prompt Google Flow.")

    set_staf(state, "vina", "Working", "Riset produk & prompt Google Flow...")
    _, produk = riset_produk_google_workflow(katalog_awal, state)
    set_staf(state, "vina", "Standby", f"Pilihan: {produk['nama'][:18]}...")
    tambah_log(state, f"Vina memilih [{produk.get('kategori', 'Umum')}] '{produk['nama']}'.")

    set_staf(state, "tio", "Working", "Menulis hook, caption & balasan komen...")
    hook_terpilih, caption_final, draf_komentar = susun_naskah_tio(produk)
    state["comment_replies"] = draf_komentar
    set_staf(state, "tio", "Standby", "Naskah & balasan komen siap")

    set_staf(state, "bima", "Working", "Generate klip Google Flow & render 1080p 60fps...")
    video_hasil = os.path.join(TEMP_DIR, f"draft_{produk['kode']}.mp4")
    _, sumber_video = render_video_bima_60fps(produk, hook_terpilih, video_hasil)
    set_staf(state, "bima", "Standby", f"Selesai 60fps ({sumber_video[:20]})")
    tambah_log(state, f"Bima merender video 1080x1920 60fps menggunakan: {sumber_video}.")

    set_staf(state, "maya", "Working", "Mengelola produk & mengirim draf ke TikTok...")
    status_kirim = kirim_draft_ke_tiktok_maya(video_hasil, caption_final)
    state["total_drafts"] = int(state.get("total_drafts", 0)) + 1
    state["latest_promo"] = {
        "product_name": f"{produk['nama']} ({produk.get('kategori', 'Umum')})",
        "delivery_status": status_kirim,
        "caption": caption_final,
    }
    set_staf(state, "maya", "Standby", "Produk dikelola & draf dikirim")
    tambah_log(state, f"Maya selesai: {status_kirim} ({produk['nama']}).")

    teks_komen_tg = "\n".join([f"• {item['topik']}: {item['balasan']}" for item in draf_komentar])
    kirim_telegram_bos(
        f"🎬 *ZONA AFFILIATE HQ — VIDEO GOOGLE FLOW 60FPS*\n"
        f"Kategori: {produk.get('kategori', 'Umum')}\n"
        f"Produk: {produk['nama']}\n"
        f"Engine Visual: {sumber_video}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}\n\n"
        f"💬 *Draf Balas Komentar:*\n{teks_komen_tg}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — video Google Flow 60fps terbarui")


if __name__ == "__main__":
    jalankan_shift_affiliate()
