import asyncio
from datetime import datetime, timedelta, timezone
import glob
import json
import os
import random
import subprocess
import time
import urllib.parse
import urllib.request

import edge_tts
from PIL import Image, ImageDraw, ImageFont
import requests

WIB = timezone(timedelta(hours=7))
STATE_FILE = "status_affiliate.json"
ASET_DIR = "aset_produk"
TEMP_DIR = "temp_affiliate"
REFRESH_OUT_FILE = "tiktok_refresh_terbaru.txt"

KATALOG_PRODUK_AFFILIATE = [
    {
        "kode": "JHG-01",
        "nama": "Jas Hujan Gamis Syari Anti Rembes",
        "kata_kunci_aset": "gamis",
        "hooks": [
            "Musim hujan pakai gamis sering ribet dan bagian bawahnya basah kena cipratan? Coba pakai jas hujan model gamis ini!",
            "Hujan deras tetap anggun dan kering total! Jas hujan gamis bahan tebal anti rembes, gak perlu takut rok atau gamis basah lagi.",
            "Ibu-ibu dan ukhti wajib simpan ini di jok motor! Jas hujan gamis lebar, muat tas ransel, resleting tertutup rapat anti bocor.",
        ],
        "cta": "Klik keranjang kuning di pojok kiri bawah sebelum warna favoritmu habis!",
        "caption": (
            "Musim hujan gak perlu takut gamis basah lagi! Bahan tebal, lebar, "
            "anti rembes sampai bawah. Cek keranjang kuning sekarang! "
            "#jashujangamis #jashujanmuslimah #perlengkapanhujan #racuntiktok #shoptokopedia"
        ),
        "komisi_est": "12% - 15%",
    },
    {
        "kode": "CSP-02",
        "nama": "Cover Sepatu Hujan PVC Anti Slip",
        "kata_kunci_aset": "sepatu",
        "hooks": [
            "Sepatu mahal rusak dan bau apek gara-gara kehujanan di jalan? Langsung bungkus pakai cover sepatu PVC anti slip ini!",
            "Gak perlu nyeker lagi pas hujan deras! Cover sepatu hujan elastis dengan sol karet bergerigi, anti licin dan gampang dilipat.",
            "Anak sekolah dan pekerja kantoran wajib simpan ini di tas! Sepatu tetap kering kinclong walau menerjang genangan air.",
        ],
        "cta": "Ambil promo gratis ongkirnya di keranjang kuning kiri bawah sekarang!",
        "caption": (
            "Selamatkan sepatumu dari becek dan hujan deras! Cover sepatu PVC tebal "
            "anti slip, tinggal slup langsung aman. Klik keranjang kuning! "
            "#coversepatu #jashujansepatu #antiHujan #racunshopee #tiktokaffiliate"
        ),
        "komisi_est": "10% - 15%",
    },
]


def waktu_wib() -> datetime:
    return datetime.now(WIB)


def push_live_status() -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return
    try:
        subprocess.run(["git", "config", "user.name", "Reza Head Commerce"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "config", "user.email", "reza@zonaaffiliate.local"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "add", STATE_FILE], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        diff = subprocess.run(["git", "diff", "--staged", "--quiet"], check=False)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", "Live update studio affiliate"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        "logs": [],
        "crew": {
            "vina": {"name": "Vina", "role": "Affiliate Trend & Hook Scout", "division": "Riset Produk Laris", "status": "Standby", "bubble": "Siap riset hook konversi"},
            "bima": {"name": "Bima", "role": "9:16 Vertical Video Editor", "division": "Produksi Konten Vertikal", "status": "Standby", "bubble": "Siap render video 9:16"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Cart Router", "division": "Distribusi Inbox TikTok", "status": "Standby", "bubble": "Siap kirim ke Draft HP Bos"},
            "tio": {"name": "Tio", "role": "Caption, Hashtag & CTR Analyst", "division": "Optimasi Keranjang Kuning", "status": "Standby", "bubble": "Menyiapkan tag & CTA"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Kualitas & Laporan", "status": "Monitoring", "bubble": "Mengawasi performa konten"},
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


def muat_gambar_aman(sumber_gambar: str | None, w: int, h: int) -> Image.Image:
    if sumber_gambar and os.path.isfile(sumber_gambar):
        try:
            with Image.open(sumber_gambar) as raw:
                img = raw.convert("RGB")
                # Pastikan gambar memiliki ukuran valid dan bukan file korup
                img.verify()
            with Image.open(sumber_gambar) as verified_raw:
                return verified_raw.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        except Exception as e:
            print(f"[Aset Dilewati - Bukan Gambar Valid] {sumber_gambar}: {e}", flush=True)

    # Fallback elegan bernuansa studio emas & gelap jika file aset tidak ada atau rusak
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

    # Panel hook atas & CTA bawah agar teks kontras dan mudah dibaca di layar HP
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

    draw.text((80, 195), f"PROMO MUSIM HUJAN • {produk['nama'][:28].upper()}", fill=(250, 204, 21, 255), font=font_isi)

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
    draw.text((80, 1480), f"Komisi Est. {produk['komisi_est']} • Stok Terbatas", fill=(250, 204, 21, 255), font=font_isi)

    frame.convert("RGB").save(frame_out, quality=92)


def render_video_bima(produk: dict, hook_teks: str, video_out: str) -> str:
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    frame_path = os.path.join(TEMP_DIR, f"frame_{produk['kode']}.jpg")

    naskah_suara = f"{hook_teks} {produk['cta']}"
    asyncio.run(buat_suara_promo_id(naskah_suara, audio_path))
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
        chunk_size = file_size
        total_chunks = 1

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
                    "chunk_size": chunk_size,
                    "total_chunk_count": total_chunks,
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
    state["active_work"] = 1
    set_staf(state, "reza", "Monitoring", "Memimpin shift produksi konten affiliate")
    tambah_log(state, "Shift TikTok Affiliate dimulai — tim meriset produk & hook.", sync_github=True)

    produk = random.choice(KATALOG_PRODUK_AFFILIATE)
    hook_terpilih = random.choice(produk["hooks"])

    set_staf(state, "vina", "Working", f"Menganalisis hook: {produk['nama'][:22]}...")
    tambah_log(state, f"Vina mengunci produk '{produk['nama']}' & mengirim naskah hook ke Bima.", sync_github=True)
    time.sleep(1)

    state["watchlist"] = [
        {
            "title": f"{produk['nama']} — Hook Konversi",
            "url": "https://webcode-collab.github.io/zona-affiliate/",
            "engagement_score": random.randint(1800, 6400),
            "dub_type": f"Komisi {produk['komisi_est']} • 9:16 ID",
        }
    ]
    set_staf(state, "vina", "Standby", "Naskah hook siap dipakai tim")

    set_staf(state, "tio", "Working", "Menyusun caption, CTA & hashtag keranjang kuning")
    caption_final = f"{produk['caption']} {produk['cta']}"
    set_staf(state, "tio", "Standby", "Caption & hashtag siap")

    set_staf(state, "bima", "Working", "Merender video vertikal 1080x1920 & suara promo...")
    tambah_log(state, "Bima sedang merakit video vertikal 1080x1920 & suara promo...", sync_github=True)
    video_hasil = os.path.join(TEMP_DIR, f"draft_{produk['kode']}.mp4")
    render_video_bima(produk, hook_terpilih, video_hasil)
    set_staf(state, "bima", "Standby", "Video 9:16 selesai di-render")

    set_staf(state, "maya", "Working", "Mengirim draf video ke Inbox TikTok Sandbox...")
    status_kirim = kirim_draft_ke_tiktok_maya(video_hasil, caption_final)
    state["total_drafts"] = int(state.get("total_drafts", 0)) + 1
    state["latest_promo"] = {
        "product_name": produk["nama"],
        "delivery_status": status_kirim,
        "caption": caption_final,
    }
    set_staf(state, "maya", "Standby", "Draft diteruskan ke HP Bos")

    tambah_log(state, f"Maya & Reza selesai: {status_kirim} ({produk['nama']}).", sync_github=False)
    kirim_telegram_bos(
        f"📦 *ZONA AFFILIATE HQ — DRAFT SIAP CEK*\n"
        f"Produk: {produk['nama']}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — siap untuk jadwal berikutnya", sync_github=True)


if __name__ == "__main__":
    jalankan_shift_affiliate()
