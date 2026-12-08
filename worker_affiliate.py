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
from playwright.sync_api import sync_playwright
import requests

WIB = timezone(timedelta(hours=7))
STATE_FILE = "status_affiliate.json"
CATALOG_FILE = "katalog_produk.json"
ASET_DIR = "aset_produk"
TEMP_DIR = "temp_affiliate"
REFRESH_OUT_FILE = "tiktok_refresh_terbaru.txt"
FLOW_URL = "https://labs.google/fx/tools/flow"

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
            "dew droplets on a minimalist marble surface, soft morning sunlight, silky liquid texture, "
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
                    f"
