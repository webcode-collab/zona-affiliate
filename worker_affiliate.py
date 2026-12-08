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

KANDIDAT_PRODUK_OTOMATIS = [
    {
        "kode": "KTP-06",
        "kategori": "Fashion & Perlengkapan Hujan",
        "nama": "Ponco & Tas Anti Air Komuter",
        "kata_kunci_aset": "hujan",
        "query_video": "commuter umbrella rain city street",
        "skor_pencarian": 92,
        "komisi_est": "12% - 16%",
        "hooks": [
            "Berangkat kerja atau kuliah pas gerimis sering bikin tas laptop lembap? Ini solusi praktis yang wajib disiapin!",
            "Anti repot pas cuaca tiba-tiba berubah! Perlengkapan hujan ringkas yang muat masuk tas harian.",
        ],
        "cta": "Klik keranjang kuning di kiri bawah sebelum stok promo menipis!",
        "caption": (
            "Siap hadapi cuaca tak menentu tanpa bikin aktivitas terhambat. Cek "
            "keranjang kuning sekarang! #perlengkapanhujan #komuter #racuntiktok #fyp"
        ),
        "balasan_komentar": {
            "harga_promo": "Harga & voucher promo aktif bisa dicek langsung di keranjang kuning ya kak.",
            "ukuran_bahan": "Bahan tahan air dan mudah dilipat saat tidak digunakan kak.",
            "cara_order": "Klik keranjang kuning di pojok kiri bawah lalu pilih varian yang tersedia ya kak.",
        },
    },
    {
        "kode": "DPR-07",
        "kategori": "Home & Living",
        "nama": "Lampu LED Sensor Gerak & Meja Estetik",
        "kata_kunci_aset": "lampu",
        "query_video": "warm ambient desk lamp room aesthetic",
        "skor_pencarian": 93,
        "komisi_est": "12% - 18%",
        "hooks": [
            "Sudut kamar atau lemari gelap bikin susah cari barang malam hari? Pasang lampu praktis ini tanpa ribet kabel!",
            "Cahaya hangat yang bikin suasana ruangan langsung beda—cek detailnya di keranjang kuning.",
        ],
        "cta": "Amankan harga promonya di keranjang kuning sekarang!",
        "caption": (
            "Pencahayaan praktis bikin ruangan makin nyaman dan estetik. Cek keranjang "
            "kuning sebelum kehabisan! #lampuled #dekorrumah #racuntiktok #shoptokopedia"
        ),
        "balasan_komentar": {
            "harga_promo": "Cek harga promo dan gratis ongkir langsung di keranjang kuning ya kak.",
            "ukuran_bahan": "Ringkas, praktis dipasang, dan nyaman untuk penggunaan harian di rumah kak.",
            "cara_order": "Klik keranjang kuning kiri bawah video ini untuk checkout ya kak.",
        },
    },
]


def waktu_wib() -> datetime:
    return datetime.now(WIB)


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


def riset_produk_otomatis(katalog: list[dict], state: dict) -> tuple[list[dict], dict]:
    """
    Vina melakukan riset otomatis: memperbarui skor tren dinamis dan menambahkan
    kandidat produk baru secara berkala ke katalog jika belum ada.
    """
    diperbarui = [dict(item) for item in katalog]
    kode_ada = {item.get("kode") for item in diperbarui}

    # Sesekali tambahkan kandidat baru agar katalog terus berkembang otomatis
    kandidat_baru = [c for c in KANDIDAT_PRODUK_OTOMATIS if c.get("kode") not in kode_ada]
    if kandidat_baru and random.random() < 0.5:
        tambahan = dict(random.choice(kandidat_baru))
        diperbarui.append(tambahan)

    # Perbarui skor pencarian secara dinamis (rentang wajar 85..99)
    for item in diperbarui:
        skor_awal = int(item.get("skor_pencarian", 90))
        delta = random.choice([-2, -1, 0, 1, 2, 3])
        item["skor_pencarian"] = max(85, min(99, skor_awal + delta))

    save_catalog(diperbarui)
    teratas = sorted(diperbarui, key=lambda x: int(x.get("skor_pencarian", 0)), reverse=True)[:4]
    state["watchlist"] = [
        {
            "title": f"[{p.get('kategori', 'Umum')}] {p['nama']}",
            "url": "https://webcode-collab.github.io/zona-affiliate/",
            "engagement_score": int(p.get("skor_pencarian", 85)) * 55,
            "dub_type": f"Komisi {p.get('komisi_est', '10%')} • 9:16 ID",
        }
        for p in teratas
    ]

    bobot = [max(int(item.get("skor_pencarian", 80)), 10) for item in diperbarui]
    produk_terpilih = dict(random.choices(diperbarui, weights=bobot, k=1)[0])
    return diperbarui, produk_terpilih


def susun_naskah_dinamis(produk: dict) -> tuple[str, str, list[dict]]:
    """
    Tio menyusun variasi hook, caption, dan draf balasan komentar secara otomatis.
    """
    hooks_dasar = list(produk.get("hooks") or [])
    angle_tambahan = [
        f"Lagi banyak dicari! {produk['nama']} ({produk.get('kategori', 'Produk Pilihan')}) bikin aktivitas makin praktis.",
        f"Stop scroll dulu! Kalau kamu butuh solusi {produk.get('kategori', 'harian')}, {produk['nama']} ini layak dicek.",
    ]
    kandidat_hook = hooks_dasar + angle_tambahan
    hook_terpilih = random.choice(kandidat_hook)

    cta = produk.get("cta", "Cek keranjang kuning sekarang!")
    caption_dasar = produk.get("caption", produk["nama"])
    penutup_variasi = [
        "Stok & promo bisa berubah sewaktu-waktu.",
        "Cocok buat stok harian di rumah.",
        "Banyak yang checkout sebelum promo selesai.",
    ]
    caption_final = f"{caption_dasar} {random.choice(penutup_variasi)} {cta}".strip()

    balasan_map = produk.get("balasan_komentar") or {}
    draf_komentar = [
        {"topik": "Harga & Promo", "balasan": balasan_map.get("harga_promo", "Cek promo & harga di keranjang kuning ya kak.")},
        {"topik": "Detail & Varian", "balasan": balasan_map.get("ukuran_bahan", "Detail bahan/varian ada di deskripsi keranjang kuning ya kak.")},
        {"topik": "Cara Checkout", "balasan": balasan_map.get("cara_order", "Klik keranjang kuning di kiri bawah video lalu checkout ya kak.")},
    ]
    return hook_terpilih, caption_final, draf_komentar


def push_live_status() -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return
    try:
        subprocess.run(["git", "config", "user.name", "Reza Head Commerce"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "reza@zonaaffiliate.local"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        files_to_add = [STATE_FILE]
        if os.path.exists(CATALOG_FILE):
            files_to_add.append(CATALOG_FILE)
        subprocess.run(["git", "add", *files_to_add], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        diff = subprocess.run(["git", "diff", "--staged", "--quiet"], check=False)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", "Live update studio affiliate & katalog"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "fetch", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rb = subprocess.run(["git", "rebase", "-X", "ours", "origin/main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if rb.returncode != 0:
            subprocess.run(["git", "rebase", "--abort"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "push", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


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
            "vina": {"name": "Vina", "role": "Cross-Category Trend & Product Scout", "division": "Riset Semua Produk TikTok", "status": "Standby", "bubble": "Siap riset produk paling dicari"},
            "bima": {"name": "Bima", "role": "9:16 Vertical Video Editor", "division": "Ambil Video Internet & Render 9:16", "status": "Standby", "bubble": "Siap tarik klip relevan & render 9:16"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Product Manager", "division": "Manajemen Produk & Inbox Draft", "status": "Standby", "bubble": "Siap kelola produk & draf TikTok"},
            "tio": {"name": "Tio", "role": "Caption, Comment & CTR Specialist", "division": "Draf Balas Komen & CTA", "status": "Standby", "bubble": "Menyiapkan balasan komen & CTA"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Katalog & Laporan", "status": "Monitoring", "bubble": "Mengawasi katalog & performa"},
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


def save_state(state: dict, sync_github: bool = False) -> None:
    state["last_updated"] = waktu_wib().strftime("%Y-%m-%d %H:%M:%S WIB")
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    if sync_github:
        push_live_status()


def tambah_log(state: dict, pesan: str, sync_github: bool = False) -> None:
    jam_str = waktu_wib().strftime("%H:%M:%S WIB")
    logs = state.get("logs", [])
    logs.insert(0, f"[{jam_str}] {pesan}")
    state["logs"] = logs[:30]
    print(f"[{jam_str}] {pesan}", flush=True)
    save_state(state, sync_github=sync_github)


def set_staf(state: dict, key: str, status: str, bubble: str, sync_github: bool = False) -> None:
    if key in state["crew"]:
        state["crew"][key]["status"] = status
        state["crew"][key]["bubble"] = bubble
    save_state(state, sync_github=sync_github)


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
                    data={"chat_id": tg_chat_id, "caption": "Preview Video 9:16 (Siap Keranjang Kuning)"},
                    files={"video": vf},
                    timeout=90,
                )
    except Exception as e:
        print(f"Info Telegram: {e}", flush=True)


async def buat_suara_promo_id(teks_naskah: str, audio_out: str) -> None:
    communicate = edge_tts.Communicate(teks_naskah, "id-ID-GadisNeural", rate="+8%")
    await communicate.save(audio_out)


def ambil_sumber_video_internet(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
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
                    mp4s.sort(key=lambda x: abs((x.get("width") or 720) - 720))
                    if mp4s:
                        dl = requests.get(mp4s[0]["link"], timeout=45, stream=True)
                        if dl.status_code == 200:
                            with open(raw_clip_out, "wb") as f:
                                for chunk in dl.iter_content(chunk_size=65536):
                                    if chunk:
                                        f.write(chunk)
                            if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 10000:
                                return True, f"Klip internet Pexels ('{query}')"
        except Exception as e:
            print(f"[Info Pexels] {e}", flush=True)

    try:
        check_yt = subprocess.run(["yt-dlp", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if check_yt.returncode == 0:
            search_term = f"ytsearch3:{query}"
            cmd = [
                "yt-dlp",
                "--no-playlist",
                "--max-filesize", "35M",
                "--match-filter", "duration <= 45",
                "-f", "best[ext=mp4]/best",
                "-o", raw_clip_out,
                search_term,
            ]
            res = subprocess.run(cmd, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if res.returncode == 0 and os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 10000:
                return True, f"Klip internet ({query})"
    except Exception as e:
        print(f"[Info yt-dlp] {e}", flush=True)

    return False, "Fallback visual lokal/studio (belum ada PEXELS_API_KEY atau klip publik)"


def muat_gambar_aman(sumber_gambar: str | None, w: int, h: int) -> Image.Image:
    if sumber_gambar and os.path.isfile(sumber_gambar):
        try:
            with Image.open(sumber_gambar) as raw:
                img = raw.convert("RGB")
                img.verify()
            with Image.open(sumber_gambar) as verified_raw:
                return verified_raw.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        except Exception as e:
            print(f"[Aset Dilewati - Bukan Gambar Valid] {sumber_gambar}: {e}", flush=True)

    bg = Image.new("RGB", (w, h), (15, 23, 42))
    draw = ImageDraw.Draw(bg)
    for y in range(0, h, 8):
        ratio = y / max(h, 1)
        r = int(15 + 25 * ratio)
        g = int(23 + 30 * ratio)
        b = int(42 + 45 * ratio)
        draw.line([(0, y), (w, y)], fill=(r, g, b), width=8)
    draw.rectangle([(90, 260), (w - 90, h - 260)], outline=(234, 179, 8), width=4)
    return bg


def buat_frame_vertikal_9_16(produk: dict, hook_teks: str, frame_out: str) -> None:
    w, h = 1080, 1920
    os.makedirs(ASET_DIR, exist_ok=True)
    pola = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        pola.extend(glob.glob(os.path.join(ASET_DIR, ext)))
        pola.extend(glob.glob(os.path.join(ASET_DIR, ext.upper())))

    kata_kunci = produk.get("kata_kunci_aset", "").lower()
    cocok = [g for g in pola if kata_kunci and kata_kunci in os.path.basename(g).lower()]
    kandidat = cocok if cocok else pola
    random.shuffle(kandidat)

    sumber_terpilih = None
    for cal in kandidat:
        try:
            with Image.open(cal) as test_img:
                test_img.verify()
            sumber_terpilih = cal
            break
        except Exception:
            continue

    frame = muat_gambar_aman(sumber_terpilih, w, h)
    draw = ImageDraw.Draw(frame, "RGBA")

    draw.rectangle([(40, 160), (w - 40, 560)], fill=(15, 23, 42, 225), outline=(250, 204, 21, 255), width=6)
    draw.rectangle([(40, 1340), (w - 40, 1660)], fill=(20, 28, 46, 235), outline=(250, 204, 21, 220), width=4)

    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    font_path = next((p for p in font_paths if os.path.exists(p)), None)
    if font_path:
        font_judul = ImageFont.truetype(font_path, 52)
        font_isi = ImageFont.truetype(font_path, 40)
    else:
        font_judul = ImageFont.load_default()
        font_isi = ImageFont.load_default()

    kategori_label = produk.get("kategori", "TRENDING TIKTOK")[:26].upper()
    draw.text((80, 195), f"{kategori_label} • {produk['nama'][:22].upper()}", fill=(250, 204, 21, 255), font=font_isi)

    kata_kata = hook_teks.split()
    baris_list = []
    baris_kini = ""
    for kata in kata_kata:
        calon = f"{baris_kini} {kata}".strip()
        if len(calon) <= 34:
            baris_kini = calon
        else:
            if baris_kini:
                baris_list.append(baris_kini)
            baris_kini = kata
    if baris_kini:
        baris_list.append(baris_kini)

    y_pos = 275
    for baris in baris_list[:4]:
        draw.text((80, y_pos), baris, fill=(255, 255, 255, 255), font=font_judul)
        y_pos += 64

    draw.text((80, 1390), "KLIK KERANJANG KUNING DI BAWAH", fill=(255, 255, 255, 255), font=font_judul)
    draw.text((80, 1480), f"Komisi Est. {produk['komisi_est']} • Pilihan Populer", fill=(250, 204, 21, 255), font=font_isi)

    frame.convert("RGB").save(frame_out, quality=92)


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


def render_video_bima(produk: dict, hook_teks: str, video_out: str) -> str:
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    raw_clip_path = os.path.join(TEMP_DIR, f"webclip_{produk['kode']}.mp4")
    frame_path = os.path.join(TEMP_DIR, f"frame_{produk['kode']}.jpg")

    naskah_suara = f"{hook_teks} {produk.get('cta', '')}".strip()
    asyncio.run(buat_suara_promo_id(naskah_suara, audio_path))

    ada_klip_web, info_sumber = ambil_sumber_video_internet(produk, raw_clip_path)
    print(f"[Bima Sumber Video] {info_sumber}", flush=True)

    if ada_klip_web and os.path.exists(raw_clip_path):
        vf_filter = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", raw_clip_path,
            "-i", audio_path,
            "-vf", vf_filter,
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            "-movflags", "+faststart",
            video_out,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        bersihkan_temp_lama(simpan_file=video_out)
        return video_out

    buat_frame_vertikal_9_16(produk, hook_teks, frame_path)
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", frame_path,
        "-i", audio_path,
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        video_out,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bersihkan_temp_lama(simpan_file=video_out)
    return video_out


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
        return f"Draft Lokal Siap ({info_token})"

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


def jalankan_shift_affiliate(sync_github: bool = True) -> None:
    state = load_state()
    katalog_awal = load_catalog()
    state["active_work"] = 1
    set_staf(state, "reza", "Monitoring", "Mengelola katalog lintas kategori & shift tim", sync_github=False)
    tambah_log(state, "Shift otomatis dimulai — Vina melakukan riset & pembaruan katalog.", sync_github=False)

    set_staf(state, "vina", "Working", "Riset tren & memperbarui katalog produk...", sync_github=False)
    katalog, produk = riset_produk_otomatis(katalog_awal, state)
    set_staf(state, "vina", "Standby", f"Pilihan: {produk['nama'][:18]}...", sync_github=False)
    tambah_log(
        state,
        f"Vina memilih [{produk.get('kategori', 'Umum')}] '{produk['nama']}' (skor {produk.get('skor_pencarian')}).",
        sync_github=False,
    )

    set_staf(state, "tio", "Working", "Menyusun hook, caption, CTA & balasan komen...", sync_github=False)
    hook_terpilih, caption_final, draf_komentar = susun_naskah_dinamis(produk)
    state["comment_replies"] = draf_komentar
    set_staf(state, "tio", "Standby", "Naskah & balasan komen siap", sync_github=False)

    query_klip = produk.get("query_video") or produk["nama"]
    set_staf(state, "bima", "Working", f"Mengambil video ({query_klip[:20]}) & render 9:16...", sync_github=False)
    video_hasil = os.path.join(TEMP_DIR, f"draft_{produk['kode']}.mp4")
    render_video_bima(produk, hook_terpilih, video_hasil)
    set_staf(state, "bima", "Standby", "Video 9:16 selesai di-render", sync_github=False)

    set_staf(state, "maya", "Working", "Mengelola produk & mengirim draf ke TikTok...", sync_github=False)
    status_kirim = kirim_draft_ke_tiktok_maya(video_hasil, caption_final)
    state["total_drafts"] = int(state.get("total_drafts", 0)) + 1
    state["latest_promo"] = {
        "product_name": f"{produk['nama']} ({produk.get('kategori', 'Umum')})",
        "delivery_status": status_kirim,
        "caption": caption_final,
    }
    set_staf(state, "maya", "Standby", "Produk dikelola & draf dikirim", sync_github=False)
    tambah_log(state, f"Maya & Tio selesai: {status_kirim} ({produk['nama']}).", sync_github=False)

    teks_komen_tg = "\n".join([f"• {item['topik']}: {item['balasan']}" for item in draf_komentar])
    kirim_telegram_bos(
        f"📦 *ZONA AFFILIATE HQ — PRODUK & DRAFT SIAP*\n"
        f"Kategori: {produk.get('kategori', 'Umum')}\n"
        f"Produk: {produk['nama']}\n"
        f"Keyword Video: {query_klip}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}\n\n"
        f"💬 *Draf Balas Komentar (Siap Pakai):*\n{teks_komen_tg}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — otomatis lanjut siklus berikutnya", sync_github=sync_github)


def jalankan_otomatis_berkelanjutan() -> None:
    """
    Menjalankan tim AI secara terus-menerus sesuai interval (detik).
    Atur AUTO_LOOP=false untuk menjalankan tepat 1 shift (cocok untuk cron job).
    Atur SHIFT_INTERVAL_SECONDS (default: 1800 = 30 menit).
    """
    auto_loop = os.environ.get("AUTO_LOOP", "true").strip().lower() in ("1", "true", "yes", "on")
    interval = max(10, int(os.environ.get("SHIFT_INTERVAL_SECONDS", "1800")))

    if not auto_loop:
        jalankan_shift_affiliate(sync_github=True)
        return

    while True:
        try:
            jalankan_shift_affiliate(sync_github=True)
        except Exception as e:
            state = load_state()
            state["active_work"] = 0
            tambah_log(state, f"Error pada shift otomatis: {e}", sync_github=False)
        time.sleep(interval)


if __name__ == "__main__":
    jalankan_otomatis_berkelanjutan()
