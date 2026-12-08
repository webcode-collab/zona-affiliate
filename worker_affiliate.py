import asyncio
from datetime import datetime, timedelta, timezone
import glob
import json
import os
import random
import shutil
import subprocess
import time
import urllib.parse
import urllib.request

import edge_tts
from google import genai
from google.genai import types
from PIL import Image, ImageDraw, ImageFont
import requests

WIB = timezone(timedelta(hours=7))
STATE_FILE = "status_affiliate.json"
CATALOG_FILE = "katalog_produk.json"
ASET_DIR = "aset_produk"
TEMP_DIR = "temp_affiliate"
REFRESH_OUT_FILE = "tiktok_refresh_terbaru.txt"

KATALOG_DEFAULT = [
    {
        "kode": "JHG-01",
        "kategori": "Fashion & Perlengkapan Hujan",
        "nama": "Jas Hujan Gamis Syari Anti Rembes",
        "kata_kunci_aset": "gamis",
        "query_video": "raincoat woman walking rain fashion",
        "prompt_veo": (
            "Vertical 9:16 commercial product video, elegant Muslimah woman wearing a thick "
            "waterproof syari raincoat gamis walking gracefully on a wet city sidewalk in light rain, "
            "water droplets beading off the fabric, soft cinematic lighting, ultra smooth motion, 60fps"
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
        "prompt_veo": (
            "Vertical 9:16 close-up commercial video of clean sneakers protected by transparent thick "
            "waterproof PVC rain shoe covers with anti-slip rubber soles stepping confidently over a wet puddle, "
            "crystal clear water splashes, crisp modern lighting, smooth camera tracking"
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
        "prompt_veo": (
            "Vertical 9:16 beauty commercial shot, glass dropper bottle of hydrating barrier serum with golden "
            "dew droplets on a clean minimalist marble surface, soft morning sunlight, silky liquid texture, "
            "macro lens, ultra smooth slow-motion camera glide"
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
        "prompt_veo": (
            "Vertical 9:16 aesthetic home organization video, hands neatly arranging sleek minimalist storage "
            "boxes on a modern wooden desk and kitchen shelf, warm natural daylight, clean clutter-free transformation, "
            "smooth gimbal pan shot"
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
        "prompt_veo": (
            "Vertical 9:16 sleek tech product video, magnetic wireless fast charger and compact wireless earbuds "
            "snapping onto a modern smartphone on a clean minimalist workspace, soft studio rim light, "
            "ultra smooth cinematic camera orbit"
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
    Vina memakai Google Gemini API untuk riset tren produk TikTok Indonesia secara otomatis,
    memperbarui katalog, dan menyiapkan prompt video Veo.
    """
    diperbarui = [dict(item) for item in katalog]
    client = get_gemini_client()

    if client:
        try:
            prompt_riset = (
                "Kamu adalah Vina, Product Trend Scout untuk TikTok Affiliate & ShopTokopedia Indonesia. "
                "Berikan 1 produk fisik yang sedang tinggi permintaannya di Indonesia saat ini "
                "(kategori bisa Fashion/Perlengkapan Hujan, Skincare, Home & Living, atau Gadget). "
                "Keluarkan HANYA JSON valid tanpa markdown dengan struktur persis:\n"
                '{"kode":"PRD-AUTO","kategori":"...","nama":"...","kata_kunci_aset":"...",'
                '"query_video":"english search query for stock video",'
                '"prompt_veo":"detailed vertical 9:16 cinematic commercial video prompt in English, smooth 60fps motion, no text on screen",'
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
                    produk_ai["kode"] = f"AI-{random.randint(100, 999)}"
                    # Hindari duplikasi nama persis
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
                            "dub_type": f"Komisi {p.get('komisi_est', '12%')} • Google AI 60fps",
                        }
                        for p in teratas
                    ]
                    return diperbarui, produk_ai
        except Exception as e:
            print(f"[Info Riset Gemini] Fallback ke katalog lokal: {e}", flush=True)

    # Fallback jika GEMINI_API_KEY belum terpasang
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
            "dub_type": f"Komisi {p.get('komisi_est', '10%')} • 9:16 60fps",
        }
        for p in teratas
    ]
    bobot = [max(int(item.get("skor_pencarian", 80)), 10) for item in diperbarui]
    return diperbarui, dict(random.choices(diperbarui, weights=bobot, k=1)[0])


def susun_naskah_tio(produk: dict) -> tuple[str, str, list[dict]]:
    """
    Tio menyusun hook, caption, dan draf balasan komentar (memakai Gemini jika aktif).
    """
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
            "vina": {"name": "Vina", "role": "Google AI Trend & Product Scout", "division": "Riset Tren via Gemini AI", "status": "Standby", "bubble": "Siap riset produk viral"},
            "bima": {"name": "Bima", "role": "Google Veo & 60FPS Video Editor", "division": "Generate Veo & Render 1080p 60fps", "status": "Standby", "bubble": "Siap render video 9:16 60fps"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Product Manager", "division": "Manajemen Produk & Inbox Draft", "status": "Standby", "bubble": "Siap kelola produk & draf TikTok"},
            "tio": {"name": "Tio", "role": "AI Copywriter & CTR Specialist", "division": "Naskah Gemini, Komen & CTA", "status": "Standby", "bubble": "Menyiapkan hook & balasan komen"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Katalog & Google Workflow", "status": "Monitoring", "bubble": "Mengawasi pipeline AI 60fps"},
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
                    data={"chat_id": tg_chat_id, "caption": "Preview Video 9:16 60FPS (Siap Keranjang Kuning)"},
                    files={"video": vf},
                    timeout=90,
                )
    except Exception as e:
        print(f"Info Telegram: {e}", flush=True)


async def buat_suara_promo_id(teks_naskah: str, audio_out: str) -> None:
    communicate = edge_tts.Communicate(teks_naskah, "id-ID-GadisNeural", rate="+6%")
    await communicate.save(audio_out)


def generate_video_google_veo(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
    """
    Menghasilkan klip video sinematik 9:16 menggunakan Google Veo API (via google-genai).
    """
    client = get_gemini_client()
    if not client:
        return False, "GEMINI_API_KEY belum terpasang"

    prompt_veo = produk.get("prompt_veo") or (
        f"Vertical 9:16 commercial product showcase video of {produk.get('nama', 'trending product')}, "
        "clean studio lighting, natural realistic motion, smooth camera movement, no text"
    )
    veo_model = os.environ.get("VEO_MODEL", "veo-2.0-generate-001").strip()

    try:
        operation = client.models.generate_videos(
            model=veo_model,
            prompt=prompt_veo,
            config=types.GenerateVideosConfig(
                aspect_ratio="9:16",
                person_generation="allow_adult",
            ),
        )
        # Tunggu maksimal ~4 menit hingga render Veo selesai
        for _ in range(24):
            if operation.done:
                break
            time.sleep(10)
            operation = client.operations.get(operation)

        if operation.done and operation.response and operation.response.generated_videos:
            gen_vid = operation.response.generated_videos[0]
            client.files.download(file=gen_vid.video)
            gen_vid.video.save(raw_clip_out)
            if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 10000:
                return True, f"Google Veo ({veo_model})"
    except Exception as e:
        print(f"[Info Google Veo] Beralih ke sumber cadangan: {e}", flush=True)

    return False, "Google Veo tidak tersedia / kuota habis"


def ambil_klip_pexels_atau_yt(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
    query = produk.get("query_video") or f"{produk.get('nama', '')} product"
    pexels_key = os.environ.get("PEXELS_API_KEY", "").strip()

    if pexels_key:
        try:
            r = requests.get(
                "https://api.pexels.com/videos/search",
                headers={"Authorization": pexels_key},
                params={"query": query, "per_page": 6, "orientation": "portrait"},
                timeout=20,
            )
            if r.status_code == 200:
                videos = r.json().get("videos") or []
                random.shuffle(videos)
                for vid in videos:
                    files = vid.get("video_files") or []
                    mp4s = [vf for vf in files if vf.get("file_type") == "video/mp4" and vf.get("link")]
                    # Prioritaskan resolusi tinggi HD (1080p) agar tajam & smooth
                    mp4s.sort(key=lambda x: abs((x.get("width") or 1080) - 1080))
                    if mp4s:
                        dl = requests.get(mp4s[0]["link"], timeout=45, stream=True)
                        if dl.status_code == 200:
                            with open(raw_clip_out, "wb") as f:
                                for chunk in dl.iter_content(chunk_size=65536):
                                    if chunk:
                                        f.write(chunk)
                            if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 10000:
                                return True, f"Pexels HD ('{query}')"
        except Exception as e:
            print(f"[Info Pexels] {e}", flush=True)

    return False, "Klip stok tidak tersedia"


def buat_banner_overlay_transparan(produk: dict, hook_teks: str, overlay_png: str) -> None:
    """
    Membuat lapisan overlay teks bersih (PNG transparan) untuk ditempel di atas video 60fps.
    """
    w, h = 1080, 1920
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")

    # Header hook lembut di bagian atas (aman dari UI TikTok)
    draw.rounded_rectangle([(48, 150), (w - 48, 470)], radius=28, fill=(15, 23, 42, 195), outline=(250, 204, 21, 235), width=4)
    # Badge CTA keranjang kuning di bawah kiri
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
    w, h = 1440, 2560  # Resolusi lebih tinggi agar zoom/pan 1080x1920 tetap tajam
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
    Merender video vertikal 1080x1920 @ 60fps yang sangat halus (smooth):
    1. Google Veo API (video AI sinematik)
    2. Pexels HD Video + interpolasi 60fps
    3. Ken Burns Smooth Zoom-In 60fps jika memakai gambar produk lokal
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    raw_clip_path = os.path.join(TEMP_DIR, f"veo_or_web_{produk['kode']}.mp4")
    overlay_path = os.path.join(TEMP_DIR, f"overlay_{produk['kode']}.png")
    base_img_path = os.path.join(TEMP_DIR, f"base_{produk['kode']}.jpg")

    naskah_suara = f"{hook_teks} {produk.get('cta', '')}".strip()
    asyncio.run(buat_suara_promo_id(naskah_suara, audio_path))
    buat_banner_overlay_transparan(produk, hook_teks, overlay_path)

    # 1. Coba Google Veo
    ada_klip, sumber_info = generate_video_google_veo(produk, raw_clip_path)
    # 2. Cadangan Pexels HD
    if not ada_klip:
        ada_klip, sumber_info = ambil_klip_pexels_atau_yt(produk, raw_clip_path)

    if ada_klip and os.path.exists(raw_clip_path):
        # Gabungkan video klip + interpolasi 60fps + overlay teks transparan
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

    # 3. Cadangan Smooth Ken Burns Zoom-In 60fps (bukan gambar diam kaku)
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
    set_staf(state, "reza", "Monitoring", "Menjalankan Google AI Workflow & render 60fps")
    tambah_log(state, "Shift otomatis dimulai — Vina riset tren produk via Google Gemini.")

    set_staf(state, "vina", "Working", "Riset produk & prompt Veo via Gemini...")
    _, produk = riset_produk_google_workflow(katalog_awal, state)
    set_staf(state, "vina", "Standby", f"Pilihan: {produk['nama'][:18]}...")
    tambah_log(state, f"Vina memilih [{produk.get('kategori', 'Umum')}] '{produk['nama']}'.")

    set_staf(state, "tio", "Working", "Menulis hook, caption & balasan komen...")
    hook_terpilih, caption_final, draf_komentar = susun_naskah_tio(produk)
    state["comment_replies"] = draf_komentar
    set_staf(state, "tio", "Standby", "Naskah & balasan komen siap")

    set_staf(state, "bima", "Working", "Generate klip Google Veo & render 1080p 60fps...")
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
        f"🎬 *ZONA AFFILIATE HQ — VIDEO 60FPS SIAP*\n"
        f"Kategori: {produk.get('kategori', 'Umum')}\n"
        f"Produk: {produk['nama']}\n"
        f"Engine Visual: {sumber_video}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}\n\n"
        f"💬 *Draf Balas Komentar:*\n{teks_komen_tg}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — video 60fps & katalog terbarui")


if __name__ == "__main__":
    jalankan_shift_affiliate()
