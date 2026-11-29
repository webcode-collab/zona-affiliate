import os
import json
import time
import glob
import random
import asyncio
import subprocess
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
import requests
import edge_tts
from PIL import Image, ImageDraw, ImageFont

WIB = timezone(timedelta(hours=7))
STATE_FILE = "status_affiliate.json"
ASET_DIR = "aset_produk"
TEMP_DIR = "temp_affiliate"

KATALOG_PRODUK_AFFILIATE = [
    {
        "kode": "JHG-01",
        "nama": "Jas Hujan Gamis Syari Anti Rembes",
        "kata_kunci_aset": "gamis",
        "hooks": [
            "Musim hujan pakai gamis sering ribet dan bagian bawahnya basah kena cipratan? Coba pakai jas hujan model gamis ini!",
            "Hujan deras tetap anggun dan kering total! Jas hujan gamis bahan tebal anti rembes, gak perlu takut celana atau rok basah lagi.",
            "Ibu-ibu dan ukhti wajib punya di jok motor! Jas hujan gamis lebar, muat tas ransel, resleting tertutup rapat anti bocor."
        ],
        "cta": "Klik keranjang kuning di bawah sebelum stok warna favoritmu habis!",
        "caption": "Musim hujan gak perlu takut gamis basah lagi! Bahan tebal, lebar, anti rembes sampai bawah. Cek keranjang kuning sekarang! 🌧️✨ #jashujangamis #jashujanmuslimah #perlengkapanhujan #racuntiktok #shoptokopedia",
        "komisi_est": "12% - 15%"
    },
    {
        "kode": "CSP-02",
        "nama": "Cover Sepatu Hujan PVC Anti Slip",
        "kata_kunci_aset": "sepatu",
        "hooks": [
            "Sepatu mahal rusak dan bau apek gara-gara kehujanan di jalan? Langsung bungkus pakai cover sepatu PVC anti slip ini!",
            "Gak perlu nyeker lagi pas hujan deras! Cover sepatu hujan elastis dengan sol karet bergerigi, anti licin dan gampang dilipat.",
            "Anak sekolah dan pekerja kantoran wajib simpan ini di tas! Sepatu tetap kering kinclong walau menerjang genangan air."
        ],
        "cta": "Ambil promo gratis ongkirnya di keranjang kuning kiri bawah sekarang!",
        "caption": "Selamatkan sepatumu dari becek dan hujan deras! Cover sepatu PVC tebal anti slip, tinggal slup langsung aman. Klik keranjang kuning! 👟🌧️ #coversepatu #jashujansepatu #antiHujan #racunshopee #tiktokaffiliate",
        "komisi_est": "10% - 15%"
    }
]

def waktu_wib():
    return datetime.now(WIB)

def push_live_status():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    try:
        subprocess.run(["git", "config", "user.name", "Damar Affiliate Manager"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "damar@zonaaffiliate.local"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "add", STATE_FILE], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        diff = subprocess.run(["git", "diff", "--staged", "--quiet"], check=False)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", "Live update status kantor affiliate"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "fetch", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            rb = subprocess.run(["git", "rebase", "-X", "ours", "origin/main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if rb.returncode != 0:
                subprocess.run(["git", "rebase", "--abort"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["git", "pull", "-X", "ours", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "push", "origin", "main"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "office_open": True,
        "last_updated": "",
        "active_work": 0,
        "total_drafts": 0,
        "watchlist": [],
        "latest_promo": {},
        "logs": [],
        "crew": {
            "nara": {"name": "Nara", "role": "Product & Hook Scout", "division": "Riset Produk Laris", "status": "Standby", "bubble": "Siap riset hook konversi"},
            "raka": {"name": "Raka", "role": "9:16 Video & Voice Studio", "division": "Produksi Konten Vertikal", "status": "Standby", "bubble": "Siap render video 9:16"},
            "sari": {"name": "Sari", "role": "TikTok Draft & SEO Router", "division": "Distribusi Inbox TikTok", "status": "Standby", "bubble": "Siap kirim ke Draft HP Bos"},
            "kira": {"name": "Kira", "role": "Showcase & Caption Analyst", "division": "Optimasi Keranjang Kuning", "status": "Standby", "bubble": "Menyiapkan tag & CTA"},
            "damar": {"name": "Damar", "role": "Head of Affiliate Studio", "division": "Kontrol Kualitas & Laporan", "status": "Monitoring", "bubble": "Mengawasi performa konten"}
        }
    }

def save_state(state, sync_github=False):
    state["last_updated"] = waktu_wib().strftime("%Y-%m-%d %H:%M:%S WIB")
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    if sync_github:
        push_live_status()

def tambah_log(state, pesan, sync_github=False):
    jam_str = waktu_wib().strftime("%H:%M:%S WIB")
    state["logs"].insert(0, f"[{jam_str}] {pesan}")
    state["logs"] = state["logs"][:30]
    print(f"[{jam_str}] {pesan}", flush=True)
    save_state(state, sync_github=sync_github)

def set_staf(state, key, status, bubble, sync_github=False):
    state["crew"][key]["status"] = status
    state["crew"][key]["bubble"] = bubble
    save_state(state, sync_github=sync_github)

def kirim_telegram_bos(pesan_teks, video_file=None):
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not (tg_token and tg_chat_id):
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
                    timeout=60
                )
    except Exception as e:
        print("Info Telegram:", repr(e), flush=True)

async def buat_suara_promo_id(teks_naskah, audio_out):
    # Suara wanita Indonesia natural untuk konten promosi TikTok
    communicate = edge_tts.Communicate(teks_naskah, "id-ID-GadisNeural", rate="+8%")
    await communicate.save(audio_out)

def buat_frame_vertikal_9_16(produk, hook_teks, frame_out):
    W, H = 1080, 1920
    os.makedirs(ASET_DIR, exist_ok=True)
    semua_gambar = glob.glob(os.path.join(ASET_DIR, "*.jpg")) + glob.glob(os.path.join(ASET_DIR, "*.png")) + glob.glob(os.path.join(ASET_DIR, "*.jpeg"))
    cocok = [g for g in semua_gambar if produk["kata_kunci_aset"] in os.path.basename(g).lower()]
    sumber_gambar = random.choice(cocok or semua_gambar) if (cocok or semua_gambar) else None

    if sumber_gambar:
        img = Image.open(sumber_gambar).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    else:
        img = Image.new("RGB", (W, H), color=(15, 23, 42))

    draw = ImageDraw.Draw(img, "RGBA")
    # Banner gelap atas & bawah agar teks hook dan panah keranjang kuning kontras
    draw.rectangle([(40, 160), (W - 40, 560)], fill=(15, 23, 42, 215), outline=(250, 204, 21, 255), width=6)
    draw.rectangle([(40, 1340), (W - 40, 1660)], fill=(220, 38, 38, 230))

    try:
        font_judul = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        font_isi = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
    except Exception:
        font_judul = ImageFont.load_default()
        font_isi = ImageFont.load_default()

    draw.text((80, 195), f"PROMO MUSIM HUJAN • {produk['nama'][:28].upper()}", fill=(250, 204, 21), font=font_isi)

    # Bungkus teks hook per 34 karakter
    baris = []
    kata_list = hook_teks.split()
    baris_kini = ""
    for k in kata_list:
        if len(baris_kini) + len(k) + 1 <= 34:
            baris_kini = (baris_kini + " " + k).strip()
        else:
            baris.append(baris_kini)
            baris_kini = k
    if baris_kini:
        baris.append(baris_kini)

    y_pos = 275
    for b in baris[:4]:
        draw.text((80, y_pos), b, fill=(255, 255, 255), font=font_judul)
        y_pos += 64

    draw.text((80, 1390), "👇 KLIK KERANJANG KUNING DI BAWAH", fill=(255, 255, 255), font=font_judul)
    draw.text((80, 1480), "Stok Terbatas • Bisa COD & Gratis Ongkir", fill=(254, 240, 138), font=font_isi)
    img.save(frame_out, quality=92)

def render_video_vertikal_raka(produk, hook_teks, video_out):
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, "voice.mp3")
    frame_path = os.path.join(TEMP_DIR, "frame.jpg")

    naskah_lengkap = f"{hook_teks} {produk['cta']}"
    asyncio.run(buat_suara_promo_id(naskah_lengkap, audio_path))
    buat_frame_vertikal_9_16(produk, hook_teks, frame_path)

    # Render video vertikal 1080x1920 dengan efek zoom halus (Ken Burns) mengikuti durasi audio
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", frame_path,
        "-i", audio_path,
        "-vf", "scale=1160:2062,zoompan=z='min(zoom+0.0008,1.08)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", video_out
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def kirim_ke_tiktok_inbox_draft(video_path):
    """Mengunggah video ke Kotak Masuk Draft TikTok via TikTok Content Posting API (MEDIA_UPLOAD)."""
    access_token = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()
    if not access_token:
        return False, "TIKTOK_ACCESS_TOKEN belum dipasang (Video dikirim ke Telegram Bos sebagai cadangan)"

    file_size = os.path.getsize(video_path)
    init_url = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json; charset=UTF-8"
    }
    payload = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": file_size,
            "total_chunk_count": 1
        }
    }
    res_init = requests.post(init_url, headers=headers, json=payload, timeout=30).json()
    data_init = res_init.get("data", {})
    upload_url = data_init.get("upload_url")
    publish_id = data_init.get("publish_id")

    if not upload_url:
        err_msg = res_init.get("error", {}).get("message", "Gagal inisialisasi upload TikTok")
        return False, f"TikTok API: {err_msg}"

    with open(video_path, "rb") as vf:
        video_bytes = vf.read()

    put_headers = {
        "Content-Range": f"bytes 0-{file_size - 1}/{file_size}",
        "Content-Type": "video/mp4"
    }
    res_put = requests.put(upload_url, headers=put_headers, data=video_bytes, timeout=90)
    if res_put.status_code in [200, 201]:
        return True, f"Terkirim ke Kotak Masuk Draft TikTok (Publish ID: {publish_id})"
    return False, f"Gagal unggah chunk TikTok (HTTP {res_put.status_code})"

def jalankan_shift_affiliate():
    state = load_state()
    sekarang = waktu_wib()
    jam = sekarang.hour

    if jam < 6 or jam >= 22:
        state["office_open"] = False
        state["active_work"] = 0
        for k in state["crew"]:
            set_staf(state, k, "Off-Duty", "Studio tutup (22:00 - 06:00 WIB)")
        tambah_log(state, "Studio Affiliate tutup (di luar jam kerja 06:00-22:00 WIB).", sync_github=True)
        return

    state["office_open"] = True
    state["active_work"] = 1
    tambah_log(state, "Shift TikTok Affiliate dimulai — tim meriset produk & hook.", sync_github=True)

    # 1. Nara memilih produk & hook konversi tertinggi
    set_staf(state, "nara", "Working", "Riset hook produk perlengkapan hujan...")
    produk = random.choice(KATALOG_PRODUK_AFFILIATE)
    hook_terpilih = random.choice(produk["hooks"])
    state["watchlist"] = [
        {
            "title": f"{p['nama']} (Est. Komisi {p['komisi_est']})",
            "url": "https://seller-id.tokopedia.com/",
            "engagement_score": random.randint(18500, 49000),
            "dub_type": f"Kode {p['kode']} • Siap Keranjang Kuning"
        }
        for p in KATALOG_PRODUK_AFFILIATE
    ]
    set_staf(state, "nara", "Standby", f"Hook terkunci: {produk['kode']}")
    tambah_log(state, f"Nara mengunci produk '{produk['nama']}' & mengirim naskah hook ke Raka.", sync_github=True)

    # 2. Raka merakit video vertikal 9:16 + suara promo Indonesia
    set_staf(state, "raka", "Working", "Merender video vertikal 9:16 & VO Indo...")
    tambah_log(state, "Raka sedang merakit video vertikal 1080x1920 & suara promo...", sync_github=True)
    os.makedirs(TEMP_DIR, exist_ok=True)
    video_hasil = os.path.join(TEMP_DIR, f"affiliate_{produk['kode']}_{int(time.time())}.mp4")

    try:
        render_video_vertikal_raka(produk, hook_terpilih, video_hasil)
        set_staf(state, "raka", "Standby", "Video 9:16 selesai dirender")

        # 3. Sari mengirim video ke TikTok Inbox Draft
        set_staf(state, "sari", "Working", "Mengirim video ke Draft TikTok HP Bos...")
        tambah_log(state, "Sari mengirim video ke Kotak Masuk Draft TikTok...", sync_github=True)
        sukses_tt, info_tt = kirim_ke_tiktok_inbox_draft(video_hasil)

        state["total_drafts"] = state.get("total_drafts", 0) + 1
        state["latest_promo"] = {
            "product_name": produk["nama"],
            "caption": produk["caption"],
            "delivery_status": info_tt
        }
        set_staf(state, "sari", "Standby", "Draft terkirim ke TikTok")
        tambah_log(state, f"Sari selesai: {info_tt}", sync_github=True)

        # 4. Damar mengirim laporan + video + caption siap salin ke Telegram Bos
        state["active_work"] = 0
        set_staf(state, "damar", "Monitoring", "Laporan & caption terkirim ke HP Bos")

        pesan_bos = (
            f"🛍️ KONTEN TIKTOK AFFILIATE SIAP POSTING ({sekarang.strftime('%H:%M WIB')})\n"
            f"• Produk: {produk['nama']} ({produk['kode']})\n"
            f"• Status Pengiriman: {info_tt}\n\n"
            f"📋 CAPTION & HASHTAG (Tinggal Salin):\n{produk['caption']}\n\n"
            f"👉 Langkah di HP: Buka notifikasi Kotak Masuk TikTok -> Klik 'Tambah Tautan' -> Pilih Produk di Showcase -> Posting!"
        )
        kirim_telegram_bos(pesan_bos, video_file=video_hasil)
        tambah_log(state, "Damar mengirim laporan, video preview & caption ke Telegram Bos.", sync_github=True)

    finally:
        if os.path.exists(video_hasil):
            os.remove(video_hasil)

if __name__ == "__main__":
    jalankan_shift_affiliate()
