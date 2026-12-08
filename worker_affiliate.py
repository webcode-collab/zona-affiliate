import asyncio
from datetime import datetime, timedelta, timezone
import glob
import json
import os
import random
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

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

KATALOG_CADANGAN_LUAS = [
    {
        "kode": "SKN-101",
        "kategori": "Beauty & Skincare",
        "nama": "Tinted Sunscreen SPF 50 PA++++ Matte",
        "query_visual": "tinted sunscreen bottle skincare product",
        "prompt_flow": "Vertical 9:16 commercial beauty film, sleek matte bottle of tinted sunscreen on travertine stone with warm golden sunlight and soft shadows, smooth macro camera glide, no text",
        "komisi_est": "15% - 20%",
    },
    {
        "kode": "TCH-102",
        "kategori": "Gadget & Aksesoris",
        "nama": "Mini Powerbank Magnetic Wireless 10000mAh",
        "query_visual": "magnetic wireless powerbank iphone",
        "prompt_flow": "Vertical 9:16 modern tech commercial, ultra-slim magnetic wireless powerbank snapping onto the back of a smartphone on a clean minimalist desk, studio rim lighting, smooth camera orbit, no text",
        "komisi_est": "10% - 15%",
    },
    {
        "kode": "HOM-103",
        "kategori": "Home & Living",
        "nama": "Blender Portable USB Juicer 6 Mata Pisau",
        "query_visual": "portable mini blender smoothie cup",
        "prompt_flow": "Vertical 9:16 lifestyle commercial video, sleek portable USB smoothie blender blending fresh strawberries and ice on a bright modern kitchen counter, crisp splash motion, smooth camera push-in, no text",
        "komisi_est": "12% - 18%",
    },
    {
        "kode": "FSH-104",
        "kategori": "Fashion & Tas",
        "nama": "Tas Selempang Sling Bag Anti Air Minimalis",
        "query_visual": "waterproof crossbody sling bag minimalist",
        "prompt_flow": "Vertical 9:16 fashion commercial shot, stylish minimalist waterproof crossbody sling bag worn over casual streetwear in a modern urban cafe setting, soft natural daylight, smooth gimbal tracking, no text",
        "komisi_est": "12% - 16%",
    },
    {
        "kode": "KCH-105",
        "kategori": "Dapur & Rumah Tangga",
        "nama": "Air Fryer Kaca Transparan Digital 4L",
        "query_visual": "glass air fryer digital kitchen appliance",
        "prompt_flow": "Vertical 9:16 kitchen appliance commercial, modern transparent glass basket air fryer cooking crispy golden food with warm interior glow on a clean marble countertop, smooth cinematic pan, no text",
        "komisi_est": "10% - 15%",
    },
    {
        "kode": "HLT-106",
        "kategori": "Kesehatan & Minuman",
        "nama": "Tumbler Stainless Tahan Dingin 24 Jam",
        "query_visual": "insulated stainless steel tumbler bottle",
        "prompt_flow": "Vertical 9:16 lifestyle commercial, matte pastel insulated stainless steel tumbler with condensation droplets on an outdoor wooden table in morning sun, smooth slow-motion camera glide, no text",
        "komisi_est": "12% - 18%",
    },
    {
        "kode": "OTM-107",
        "kategori": "Otomotif & Harian",
        "nama": "Vacuum Cleaner Mobil & Sofa Portable Cordless",
        "query_visual": "cordless handheld mini car vacuum cleaner",
        "prompt_flow": "Vertical 9:16 product demonstration film, sleek cordless handheld mini vacuum cleaner effortlessly cleaning crumbs from a modern car seat interior, crisp daylight, smooth tracking shot, no text",
        "komisi_est": "12% - 17%",
    },
    {
        "kode": "LMP-108",
        "kategori": "Home & Decor",
        "nama": "Diffuser Aromaterapi Humidifier Efek Api",
        "query_visual": "flame aroma diffuser humidifier",
        "prompt_flow": "Vertical 9:16 cozy interior commercial, realistic warm flame-effect aromatherapy diffuser emitting gentle mist on a wooden bedside table at dusk, warm ambient lighting, smooth camera push, no text",
        "komisi_est": "14% - 20%",
    },
    {
        "kode": "AUD-109",
        "kategori": "Audio & Gadget",
        "nama": "TWS Earbuds Wireless Bass ENC Noise Cancelling",
        "query_visual": "wireless earbuds charging case minimalist",
        "prompt_flow": "Vertical 9:16 sleek tech commercial, modern wireless earbuds inside an open matte charging case with subtle LED indicator on a dark slate desk, soft studio rim light, smooth macro orbit, no text",
        "komisi_est": "10% - 15%",
    },
    {
        "kode": "ORG-110",
        "kategori": "Home & Organizer",
        "nama": "Rak Kosmetik & Skincare Putar 360 Derajat",
        "query_visual": "360 rotating makeup skincare organizer",
        "prompt_flow": "Vertical 9:16 aesthetic vanity video, clear acrylic 360 rotating skincare organizer neatly holding serum and moisturizer bottles in a bright modern bedroom, soft morning sunbeams, smooth pan, no text",
        "komisi_est": "12% - 18%",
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
    except Exception:
        return None


def ambil_topik_google_trends_id() -> list[str]:
    try:
        url = "https://trends.google.com/trending/rss?geo=ID"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        return [item.text.strip() for item in root.findall(".//item/title") if item.text][:10]
    except Exception:
        return []


def riset_produk_dinamis_vina(state: dict) -> dict:
    riwayat_produk: list[str] = [p.lower() for p in state.get("used_products", [])]
    tren_id = ambil_topik_google_trends_id()
    client = get_gemini_client()

    if client:
        try:
            hindari_str = ", ".join(state.get("used_products", [])[-12:]) or "belum ada"
            tren_str = ", ".join(tren_id[:6]) or "fashion, skincare, gadget, perlengkapan rumah"
            prompt_riset = (
                "Kamu adalah Vina, Product Trend Scout TikTok Affiliate & ShopTokopedia Indonesia.\n"
                f"Tren pencarian Indonesia hari ini: {tren_str}.\n"
                f"JANGAN pilih produk yang mirip atau sama dengan daftar berikut: [{hindari_str}].\n"
                "Pilih 1 produk fisik terlaris dan unik di TikTok Shop Indonesia sekarang.\n"
                "Balas HANYA JSON valid tanpa markdown:\n"
                '{"kode":"AI-01","kategori":"...","nama":"Nama Produk Spesifik Bahasa Indonesia",'
                '"query_visual":"3-5 english keywords for product photography",'
                '"prompt_flow":"Vertical 9:16 commercial product film in English, realistic product showcase, smooth cinematic camera motion, natural lighting, no text",'
                '"komisi_est":"12% - 18%",'
                '"hook":"1 kalimat pembuka Bahasa Indonesia yang bikin penasaran (12-16 kata)",'
                '"cta":"Klik keranjang kuning di pojok kiri bawah sebelum stok promonya habis!",'
                '"caption":"Caption TikTok singkat & menarik + 4 hashtag relevan",'
                '"balasan_komentar":{"harga_promo":"...","ukuran_bahan":"...","cara_order":"..."}}'
            )
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt_riset,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.95,
                ),
            )
            if resp and resp.text:
                produk_ai = json.loads(resp.text.strip())
                nama_ai = str(produk_ai.get("nama", "")).strip()
                if nama_ai and nama_ai.lower() not in riwayat_produk:
                    produk_ai["kode"] = f"TRD-{random.randint(100, 999)}"
                    produk_ai["sumber_riset"] = "Gemini AI + Google Trends ID"
                    return produk_ai
        except Exception as e:
            print(f"[Info Vina Gemini] {e}", flush=True)

    kandidat_baru = [p for p in KATALOG_CADANGAN_LUAS if p["nama"].lower() not in riwayat_produk]
    if not kandidat_baru:
        state["used_products"] = []
        kandidat_baru = list(KATALOG_CADANGAN_LUAS)

    terpilih = dict(random.choice(kandidat_baru))
    terpilih["sumber_riset"] = "Katalog Dinamis Anti-Duplikat"
    terpilih["hook"] = random.choice([
        f"Lagi ramai dicari di TikTok! {terpilih['nama']} ini bikin aktivitas harian jauh lebih praktis.",
        f"Banyak yang nyesel baru tahu! Cek keunggulan {terpilih['nama']} sebelum kehabisan promo.",
        f"Wajib masuk keranjang bulan ini: {terpilih['nama']} kualitas juara dengan harga terjangkau!",
    ])
    terpilih["cta"] = "Klik keranjang kuning di pojok kiri bawah sebelum promo berakhir!"
    tag_kat = re.sub(r"[^a-zA-Z0-9]", "", terpilih["kategori"].lower())[:14]
    terpilih["caption"] = (
        f"{terpilih['hook']} Cek detail & promonya di keranjang kuning sekarang! "
        f"#{tag_kat} #racuntiktok #shoptokopedia #tiktokaffiliate"
    )
    terpilih["balasan_komentar"] = {
        "harga_promo": "Kak, harga promo & voucher gratis ongkir terbaru bisa langsung dicek di keranjang kuning ya.",
        "ukuran_bahan": "Spesifikasi lengkap, varian warna, dan ulasan pembeli sudah ada di keranjang kuning ya kak.",
        "cara_order": "Klik ikon keranjang kuning di pojok kiri bawah video ini lalu pilih varian yang ready ya kak.",
    }
    return terpilih


def _normalkan_cookies_playwright(raw_text: str) -> list[dict]:
    text = raw_text.strip()
    if not text:
        return []
    valid_same_site = {"Strict", "Lax", "None"}
    cleaned: list[dict] = []

    if text.startswith("["):
        try:
            for c in json.loads(text):
                if isinstance(c, dict) and "name" in c and "value" in c:
                    ss = str(c.get("sameSite", "Lax")).capitalize()
                    if ss == "No_restriction":
                        ss = "None"
                    item = {
                        "name": str(c["name"]),
                        "value": str(c["value"]),
                        "domain": str(c.get("domain", ".google.com")),
                        "path": str(c.get("path", "/")),
                        "httpOnly": bool(c.get("httpOnly", False)),
                        "secure": bool(c.get("secure", True)),
                        "sameSite": ss if ss in valid_same_site else "Lax",
                    }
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
    cookies_env = os.environ.get("GOOGLE_FLOW_COOKIES_JSON", "").strip()
    if not cookies_env:
        return False, "Secret GOOGLE_FLOW_COOKIES_JSON kosong"

    cookies = _normalkan_cookies_playwright(cookies_env)
    if not cookies:
        return False, "Format GOOGLE_FLOW_COOKIES_JSON tidak valid"

    prompt_flow = produk.get("prompt_flow") or (
        f"Vertical 9:16 commercial product film of {produk.get('query_visual', produk['nama'])}, "
        "realistic studio lighting, ultra smooth gimbal camera movement, no text"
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
                return False, "Cookies Google Flow expired (dialihkan ke login)"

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
                judul_hal = page.title()
                browser.close()
                return False, f"Input prompt Google Flow tidak muncul (Halaman: {judul_hal[:30]})"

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
            return False, "Google Flow timeout menunggu video selesai dirender"
    except Exception as e:
        return False, f"Error Google Flow: {str(e)[:60]}"


def unduh_foto_produk_nyata(produk: dict, jumlah: int = 3) -> list[str]:
    """
    Mengunduh 3 foto produk HD nyata dari pencarian gambar web (tanpa API key)
    agar video selalu menampilkan wujud produk sungguhan, bukan latar polos.
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    hasil_paths: list[str] = []

    # 1. Cek foto lokal di aset_produk/ terlebih dahulu
    os.makedirs(ASET_DIR, exist_ok=True)
    kata_kunci = produk.get("nama", "").lower().split()[0]
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        for f in glob.glob(os.path.join(ASET_DIR, ext)):
            if kata_kunci in os.path.basename(f).lower():
                hasil_paths.append(f)

    if len(hasil_paths) >= jumlah:
        return hasil_paths[:jumlah]

    # 2. Cari foto produk HD dari Bing Images HTML (tanpa API key)
    query = produk.get("query_visual") or produk.get("nama", "product")
    try:
        q_enc = urllib.parse.quote_plus(query)
        url = f"https://www.bing.com/images/search?q={q_enc}&qft=+filterui:aspect-tall+filterui:imagesize-large&form=IRFLTR"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
        resp = requests.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            # Ekstrak URL gambar asli (murl) dari atribut JSON di halaman Bing Images
            urls_ditemukan = re.findall(r'murl&quot;:&quot;(https?://[^&]+?\.(?:jpg|jpeg|png|webp))', resp.text, re.IGNORECASE)
            if not urls_ditemukan:
                urls_ditemukan = re.findall(r'"murl":"(https?://[^"]+?\.(?:jpg|jpeg|png|webp))"', resp.text, re.IGNORECASE)

            random.shuffle(urls_ditemukan)
            for idx, img_url in enumerate(urls_ditemukan):
                if len(hasil_paths) >= jumlah:
                    break
                try:
                    r_img = requests.get(img_url, headers=headers, timeout=15)
                    if r_img.status_code == 200 and len(r_img.content) > 25000:
                        out_img = os.path.join(TEMP_DIR, f"prod_real_{idx}_{random.randint(10,99)}.jpg")
                        with open(out_img, "wb") as f:
                            f.write(r_img.content)
                        with Image.open(out_img) as im:
                            w_im, h_im = im.size
                            if w_im >= 400 and h_im >= 400:
                                im.convert("RGB").resize((1296, 2304), Image.Resampling.LANCZOS).save(out_img, quality=95)
                                hasil_paths.append(out_img)
                            else:
                                os.unlink(out_img)
                except Exception:
                    continue
    except Exception as e:
        print(f"[Info Foto Produk] {e}", flush=True)

    return hasil_paths


def buat_banner_overlay_transparan(produk: dict, hook_teks: str, overlay_png: str) -> None:
    w, h = 1080, 1920
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")

    draw.rounded_rectangle([(48, 145), (w - 48, 455)], radius=28, fill=(15, 23, 42, 200), outline=(250, 204, 21, 240), width=4)
    draw.rounded_rectangle([(48, 1445), (w - 170, 1615)], radius=24, fill=(15, 23, 42, 210), outline=(250, 204, 21, 240), width=4)

    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    font_path = next((p for p in font_paths if os.path.exists(p)), None)
    if font_path:
        font_judul = ImageFont.truetype(font_path, 45)
        font_isi = ImageFont.truetype(font_path, 33)
    else:
        font_judul = ImageFont.load_default()
        font_isi = ImageFont.load_default()

    kategori_label = produk.get("kategori", "TRENDING")[:24].upper()
    draw.text((80, 172), f"{kategori_label} • REKOMENDASI HARI INI", fill=(250, 204, 21, 255), font=font_isi)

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

    y_pos = 228
    for baris in baris_list[:3]:
        draw.text((80, y_pos), baris, fill=(255, 255, 255, 255), font=font_judul)
        y_pos += 56

    draw.text((80, 1478), "Cek Promo di Keranjang Kuning", fill=(255, 255, 255, 255), font=font_judul)
    draw.text((80, 1544), f"{produk['nama'][:34]}", fill=(250, 204, 21, 255), font=font_isi)

    canvas.save(overlay_png, "PNG")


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
    1. Google Flow AI (flow.google.com)
    2. Multi-Scene Cinematic Showcase 60FPS menggunakan 3 Foto Produk Nyata dari Web
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    raw_clip_path = os.path.join(TEMP_DIR, f"flow_{produk['kode']}.mp4")
    overlay_path = os.path.join(TEMP_DIR, f"overlay_{produk['kode']}.png")

    naskah_suara = f"{hook_teks} {produk.get('cta', '')}".strip()
    asyncio.run(buat_suara_promo_id(naskah_suara, audio_path))
    buat_banner_overlay_transparan(produk, hook_teks, overlay_path)

    # Jalur 1: Google Flow AI
    ada_flow, info_flow = generate_video_google_flow(produk, raw_clip_path)
    if ada_flow and os.path.exists(raw_clip_path):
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
        return video_out, info_flow

    # Jalur 2: Multi-Scene Cinematic Motion 60FPS dari Foto Produk Nyata
    foto_produk_list = unduh_foto_produk_nyata(produk, jumlah=3)
    if not foto_produk_list:
        fallback_img = os.path.join(TEMP_DIR, "fallback_studio.jpg")
        bg = Image.new("RGB", (1296, 2304), (20, 30, 52))
        bg.save(fallback_img, quality=95)
        foto_produk_list = [fallback_img]

    # Pastikan ada 3 scene dengan gerakan kamera berbeda (Zoom In, Pan Kanan, Zoom Out)
    while len(foto_produk_list) < 3:
        foto_produk_list.append(foto_produk_list[0])

    scene_clips = []
    gerakan_list = [
        "zoompan=z='min(zoom+0.0008,1.16)':d=240:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=60",
        "zoompan=z='1.14':d=240:x='min(iw*0.12, on*0.6)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=60",
        "zoompan=z='max(1.16-on*0.0007,1.0)':d=240:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=60",
    ]
    for idx, img_p in enumerate(foto_produk_list[:3]):
        sc_out = os.path.join(TEMP_DIR, f"scene_{idx}.mp4")
        cmd_sc = [
            "ffmpeg", "-y",
            "-loop", "1", "-framerate", "60", "-i", img_p,
            "-vf", gerakan_list[idx],
            "-t", "4",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            sc_out,
        ]
        subprocess.run(cmd_sc, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        scene_clips.append(sc_out)

    # Gabungkan 3 scene dengan crossfade halus (xfade 0.5 detik) + overlay + audio
    filter_gabung = (
        "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=3.5[v01];"
        "[v01][2:v]xfade=transition=fade:duration=0.5:offset=7.0[vbg];"
        "[vbg][3:v]overlay=0:0:format=auto[vout]"
    )
    cmd_final = [
        "ffmpeg", "-y",
        "-i", scene_clips[0],
        "-i", scene_clips[1],
        "-i", scene_clips[2],
        "-i", overlay_path,
        "-i", audio_path,
        "-filter_complex", filter_gabung,
        "-map", "[vout]",
        "-map", "4:a",
        "-r", "60",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k",
        "-shortest",
        "-movflags", "+faststart",
        video_out,
    ]
    subprocess.run(cmd_final, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bersihkan_temp_lama(simpan_file=video_out)
    return video_out, f"Multi-Scene Produk Nyata 60FPS ({info_flow})"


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


def load_state() -> dict:
    default_state = {
        "office_open": True,
        "last_updated": "",
        "active_work": 0,
        "total_drafts": 0,
        "used_products": [],
        "watchlist": [],
        "latest_promo": {},
        "comment_replies": [],
        "logs": [],
        "crew": {
            "vina": {"name": "Vina", "role": "Dynamic Trend & Product Scout", "division": "Riset Produk Baru Anti-Duplikat", "status": "Standby", "bubble": "Siap riset produk baru"},
            "bima": {"name": "Bima", "role": "Google Flow & 60FPS Video Editor", "division": "Generate Flow & Multi-Scene 60fps", "status": "Standby", "bubble": "Siap render video produk 60fps"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Product Manager", "division": "Manajemen Produk & Inbox Draft", "status": "Standby", "bubble": "Siap kelola produk & draf TikTok"},
            "tio": {"name": "Tio", "role": "AI Copywriter & CTR Specialist", "division": "Hook, Caption & Balasan Komen", "status": "Standby", "bubble": "Menyiapkan hook & balasan komen"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Katalog & Anti-Duplikat", "status": "Monitoring", "bubble": "Mengawasi rotasi produk & render 60fps"},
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
                    data={"chat_id": tg_chat_id, "caption": "Preview Video Produk 9:16 60FPS"},
                    files={"video": vf},
                    timeout=90,
                )
    except Exception as e:
        print(f"Info Telegram: {e}", flush=True)


def jalankan_shift_affiliate() -> None:
    state = load_state()
    state["active_work"] = 1
    set_staf(state, "reza", "Monitoring", "Menjalankan riset produk baru & render 60fps")
    tambah_log(state, "Shift otomatis dimulai — Vina mencari produk baru yang belum pernah tayang.")

    set_staf(state, "vina", "Working", "Riset produk baru lintas kategori...")
    produk = riset_produk_dinamis_vina(state)

    # Catat ke riwayat anti-duplikat
    used = state.get("used_products", [])
    used.append(produk["nama"])
    state["used_products"] = used[-20:]

    # Simpan juga ke katalog_produk.json untuk dashboard
    katalog_hist = []
    if os.path.exists(CATALOG_FILE):
        try:
            with open(CATALOG_FILE, "r", encoding="utf-8") as f:
                katalog_hist = json.load(f)
        except Exception:
            katalog_hist = []
    katalog_hist.insert(0, {
        "kode": produk["kode"],
        "kategori": produk.get("kategori", "Umum"),
        "nama": produk["nama"],
        "komisi_est": produk.get("komisi_est", "12% - 18%"),
        "waktu_riset": waktu_wib().strftime("%Y-%m-%d %H:%M WIB"),
    })
    with open(CATALOG_FILE, "w", encoding="utf-8") as f:
        json.dump(katalog_hist[:20], f, ensure_ascii=False, indent=2)

    state["watchlist"] = [
        {
            "title": f"[{item['kategori']}] {item['nama']}",
            "url": "https://webcode-collab.github.io/zona-affiliate/",
            "engagement_score": 5200 - (idx * 150),
            "dub_type": f"Komisi {item['komisi_est']} • 60fps",
        }
        for idx, item in enumerate(katalog_hist[:4])
    ]
    set_staf(state, "vina", "Standby", f"Pilihan baru: {produk['nama'][:18]}...")
    tambah_log(state, f"Vina memilih [{produk.get('kategori', 'Umum')}] '{produk['nama']}' ({produk.get('sumber_riset')}).")

    set_staf(state, "tio", "Working", "Menyusun hook, caption & balasan komen...")
    hook_terpilih = produk.get("hook") or f"Rekomendasi produk terbaru: {produk['nama']}!"
    caption_final = produk.get("caption") or f"{hook_terpilih} {produk.get('cta', '')}"
    balasan_map = produk.get("balasan_komentar") or {}
    draf_komentar = [
        {"topik": "Harga & Promo", "balasan": balasan_map.get("harga_promo", "Cek promo & harga di keranjang kuning ya kak.")},
        {"topik": "Detail & Varian", "balasan": balasan_map.get("ukuran_bahan", "Detail bahan/varian ada di deskripsi keranjang kuning ya kak.")},
        {"topik": "Cara Checkout", "balasan": balasan_map.get("cara_order", "Klik keranjang kuning di kiri bawah video lalu checkout ya kak.")},
    ]
    state["comment_replies"] = draf_komentar
    set_staf(state, "tio", "Standby", "Hook & balasan komen siap")

    set_staf(state, "bima", "Working", "Membuat video produk 1080p 60fps...")
    video_hasil = os.path.join(TEMP_DIR, f"draft_{produk['kode']}.mp4")
    _, sumber_video = render_video_bima_60fps(produk, hook_terpilih, video_hasil)
    set_staf(state, "bima", "Standby", f"Selesai 60fps ({sumber_video[:20]})")
    tambah_log(state, f"Bima merender video 1080x1920 60fps: {sumber_video}.")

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
        f"🎬 *ZONA AFFILIATE HQ — PRODUK BARU & VIDEO 60FPS*\n"
        f"Kategori: {produk.get('kategori', 'Umum')}\n"
        f"Produk: {produk['nama']}\n"
        f"Engine Visual: {sumber_video}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}\n\n"
        f"💬 *Draf Balas Komentar:*\n{teks_komen_tg}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — produk baru & video 60fps siap")


if __name__ == "__main__":
    jalankan_shift_affiliate()
