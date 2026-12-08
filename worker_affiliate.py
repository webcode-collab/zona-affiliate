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

GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
]

WINNING_PRODUCTS_ID = [
    {
        "kode": "BEST-01",
        "kategori": "Fashion Muslimah & Hujan",
        "nama": "Jas Hujan Gamis Syari Tebal Anti Rembes",
        "query_visual": "long raincoat muslimah waterproof fashion",
        "query_video": "raincoat waterproof rain umbrella street",
        "prompt_flow": "Vertical 9:16 commercial product film, Muslimah woman wearing an elegant thick waterproof syari raincoat gamis walking on a wet city sidewalk in rain, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 15%",
        "alasan_laku": "Pencarian tertinggi saat musim hujan, ukuran lebar menutup gamis sampai bawah.",
    },
    {
        "kode": "BEST-02",
        "kategori": "Perlengkapan Hujan Harian",
        "nama": "Cover Sepatu Hujan PVC Tinggi Anti Slip",
        "query_visual": "waterproof silicone pvc rain shoe cover",
        "query_video": "rain puddle shoes walking wet street",
        "prompt_flow": "Vertical 9:16 close-up commercial video, clean sneakers covered with thick waterproof PVC rain shoe covers with anti-slip soles stepping across a wet puddle, quick fast-paced cuts showing different color variations and natural movement in real setting, no text",
        "komisi_est": "10% - 15%",
        "alasan_laku": "Barang impulsif murah untuk pemotor & pekerja kantoran agar sepatu tidak basah.",
    },
    {
        "kode": "BEST-03",
        "kategori": "Skincare & Perawatan Wajah",
        "nama": "Moisturizer Gel Ceramide Skin Barrier 5X",
        "query_visual": "ceramide gel moisturizer jar skincare",
        "query_video": "skincare cream texture water droplets",
        "prompt_flow": "Vertical 9:16 beauty commercial film, hydrating ceramide gel moisturizer texture and clean glowing skin, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "15% - 22%",
        "alasan_laku": "Kategori nomor 1 di TikTok Shop dengan repeat order tinggi setiap bulan.",
    },
    {
        "kode": "BEST-04",
        "kategori": "Skincare & Sunscreen",
        "nama": "Sunscreen Gel SPF 50 PA++++ No Whitecast",
        "query_visual": "lightweight sunscreen tube skincare aesthetic",
        "query_video": "sunlight skincare morning routine",
        "prompt_flow": "Vertical 9:16 skincare commercial shot, lightweight sunscreen tube and daily outdoor glow, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "15% - 20%",
        "alasan_laku": "Produk wajib harian dengan konversi keranjang kuning tertinggi di kelas perawatan kulit.",
    },
    {
        "kode": "BEST-05",
        "kategori": "Kebutuhan Rumah & Dapur",
        "nama": "Tisu Dapur Kompor Anti Minyak Bisa Dicuci",
        "query_visual": "reusable kitchen cleaning roll wipes",
        "query_video": "cleaning kitchen counter wipe",
        "prompt_flow": "Vertical 9:16 home demonstration film, reusable kitchen cleaning roll wiping modern stove and countertop effortlessly, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 18%",
        "alasan_laku": "Harga receh, ibu rumah tangga sering beli bundling 3-5 roll sekaligus.",
    },
    {
        "kode": "BEST-06",
        "kategori": "Home & Kamar Mandi",
        "nama": "Rak Sudut Kamar Mandi Aluminium Tanpa Bor",
        "query_visual": "corner bathroom shower shelf organizer wall",
        "query_video": "bathroom shelf bottles water",
        "prompt_flow": "Vertical 9:16 interior organization film, sleek corner bathroom shelf holding daily bath essentials cleanly, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 18%",
        "alasan_laku": "Solusi langsung untuk kamar mandi berantakan tanpa perlu melubangi keramik.",
    },
    {
        "kode": "BEST-07",
        "kategori": "Gadget & Aksesoris HP",
        "nama": "Kabel Data Fast Charging 3-in-1 Braided Nylon",
        "query_visual": "braided fast charging usb cable smartphone",
        "query_video": "charging smartphone cable desk",
        "prompt_flow": "Vertical 9:16 tech commercial shot, braided 3-in-1 fast charging cable powering smartphone on daily desk and travel setup, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "10% - 15%",
        "alasan_laku": "Kebutuhan universal semua pengguna HP dengan tingkat checkout impulsif tinggi.",
    },
    {
        "kode": "BEST-08",
        "kategori": "Kesehatan & Minuman",
        "nama": "Tumbler Stainless Vacuum 900ml dengan Sedotan",
        "query_visual": "insulated stainless tumbler cup with straw",
        "query_video": "pouring iced drink tumbler",
        "prompt_flow": "Vertical 9:16 lifestyle commercial film, insulated 900ml stainless tumbler with straw carried during daily commute and workout, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 18%",
        "alasan_laku": "Tren bawa tumbler harian untuk kerja, kuliah, dan olahraga.",
    },
    {
        "kode": "BEST-09",
        "kategori": "Pakaian & Innerwear",
        "nama": "Kaos Kaki Jempol Muslimah Anti Licin Premium",
        "query_visual": "modest cotton socks pastel fashion",
        "query_video": "folded clothes fabric aesthetic",
        "prompt_flow": "Vertical 9:16 fashion detail shot, soft modest cotton socks styled for daily outfit comfort, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 16%",
        "alasan_laku": "Harga terjangkau, pembeli hampir selalu checkout paket 3-6 pasang.",
    },
    {
        "kode": "BEST-10",
        "kategori": "Laundry & Kebersihan",
        "nama": "Parfum Laundry & Pelicin Pakaian Tahan Lama",
        "query_visual": "fresh folded laundry towels home aesthetic",
        "query_video": "folded towels laundry breeze",
        "prompt_flow": "Vertical 9:16 home lifestyle video, fresh clean clothes and folded laundry in bright home setting, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",
        "komisi_est": "12% - 18%",
        "alasan_laku": "Produk habis pakai (consumable) dengan repeat order tinggi tiap minggu.",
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


async def buat_suara_promo_id(teks_naskah: str, audio_out: str) -> None:
    communicate = edge_tts.Communicate(teks_naskah, "id-ID-GadisNeural", rate="+10%")
    await communicate.save(audio_out)


def ambil_sinyal_pasar_indonesia() -> list[str]:
    sinyal: list[str] = []
    seed_queries = [
        "rekomendasi tiktok shop ",
        "racun shopee ",
        "skincare viral ",
        "perlengkapan rumah viral ",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}

    for seed in seed_queries:
        try:
            q = urllib.parse.quote_plus(seed)
            url = f"https://suggestqueries.google.com/complete/search?client=firefox&hl=id&gl=id&q={q}"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if isinstance(data, list) and len(data) > 1:
                    sinyal.extend([str(item) for item in data[1][:4]])
        except Exception:
            continue

    try:
        req_tr = urllib.request.Request("https://trends.google.com/trending/rss?geo=ID", headers=headers)
        with urllib.request.urlopen(req_tr, timeout=10) as resp:
            root = ET.fromstring(resp.read())
            sinyal.extend([item.text.strip() for item in root.findall(".//item/title") if item.text][:6])
    except Exception:
        pass

    return sinyal[:15]


def riset_produk_dinamis_vina(state: dict) -> dict:
    riwayat_produk: list[str] = [p.lower() for p in state.get("used_products", [])]
    sinyal_pasar = ambil_sinyal_pasar_indonesia()
    client = get_gemini_client()

    if client:
        hindari_str = ", ".join(state.get("used_products", [])[-12:]) or "belum ada"
        sinyal_str = ", ".join(sinyal_pasar[:10]) or "skincare barrier, jas hujan gamis, tisu dapur, tumbler, rak kamar mandi"
        prompt_riset = (
            "Kamu adalah Vina, Senior E-Commerce & TikTok Shop Market Researcher di Indonesia.\n"
            f"Data pencarian pembeli Indonesia saat ini: [{sinyal_str}].\n"
            f"Daftar produk yang SUDAH tayang (JANGAN dipilih lagi): [{hindari_str}].\n"
            "Tugasmu: Pilih 1 produk fisik yang BENAR-BENAR LAKU KERAS, banyak dicari, dan tinggi tingkat checkout-nya "
            "di TikTok Shop by Tokopedia Indonesia (harga Rp25.000 - Rp150.000, solusi masalah harian / kebutuhan rutin / musiman).\n"
            "DILARANG memilih barang aneh, mahal, atau niche sepi peminat.\n"
            "Balas HANYA JSON valid tanpa markdown:\n"
            '{"kode":"BEST-AI","kategori":"...","nama":"Nama Produk Laris Bahasa Indonesia",'
            '"query_visual":"3-5 english keywords for clean product photo",'
            '"query_video":"3-4 english keywords for commercial product motion video",'
            '"prompt_flow":"Vertical 9:16 commercial product film in English, quick fast-paced cuts showing different color variations and natural smile in real setting, no text",'
            '"komisi_est":"12% - 18%",'
            '"alasan_laku":"alasan singkat kenapa produk ini laris manis",'
            '"hook":"1 kalimat hook Bahasa Indonesia yang langsung menyentuh masalah pembeli (10-14 kata)",'
            '"cta":"Cek keranjang kuning sebelum stok promonya habis!",'
            '"caption":"Caption TikTok persuasif + 4 hashtag jualan relevan",'
            '"balasan_komentar":{"harga_promo":"...","ukuran_bahan":"...","cara_order":"..."}}'
        )

        for model_name in GEMINI_MODELS:
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt_riset,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.85,
                    ),
                )
                if resp and resp.text:
                    produk_ai = json.loads(resp.text.strip())
                    nama_ai = str(produk_ai.get("nama", "")).strip()
                    if nama_ai and nama_ai.lower() not in riwayat_produk:
                        produk_ai["kode"] = f"TOP-{random.randint(100, 999)}"
                        produk_ai["sumber_riset"] = f"Riset Pasar Aktif ({model_name})"
                        return produk_ai
            except Exception as e:
                print(f"[Info Vina {model_name}] {e}", flush=True)

    kandidat_baru = [p for p in WINNING_PRODUCTS_ID if p["nama"].lower() not in riwayat_produk]
    if not kandidat_baru:
        state["used_products"] = []
        kandidat_baru = list(WINNING_PRODUCTS_ID)

    terpilih = dict(random.choice(kandidat_baru))
    terpilih["sumber_riset"] = "Database Produk Terlaris ID"
    terpilih["hook"] = random.choice([
        f"Pantesan ribuan orang checkout! {terpilih['nama']} ini kepakai banget tiap hari.",
        f"Jangan tunggu stok habis—{terpilih['nama']} lagi banyak promo di keranjang kuning!",
        f"Solusi praktis yang paling dicari: {terpilih['nama']} harga ramah di kantong.",
    ])
    terpilih["cta"] = "Cek keranjang kuning sebelum promo berakhir!"
    tag_kat = re.sub(r"[^a-zA-Z0-9]", "", terpilih["kategori"].lower())[:14]
    terpilih["caption"] = (
        f"{terpilih['hook']} Cek harga promo & gratis ongkir di keranjang kuning! "
        f"#{tag_kat} #racuntiktok #shoptokopedia #tiktokaffiliate"
    )
    terpilih["balasan_komentar"] = {
        "harga_promo": "Kak, harga promo & voucher gratis ongkir terbaru bisa langsung dicek di keranjang kuning ya.",
        "ukuran_bahan": "Spesifikasi lengkap, varian, dan ribuan ulasan pembeli sudah ada di keranjang kuning ya kak.",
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
        parts = line.split("\t") if "\t" in line else line.split()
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


def _cari_kotak_prompt_flow(page):
    selectors = [
        "textarea",
        "[contenteditable='true']",
        "input[type='text']",
        "[role='textbox']",
    ]
    for sel in selectors:
        loc = page.locator(sel)
        total = loc.count()
        for idx in range(total - 1, -1, -1):
            el = loc.nth(idx)
            try:
                if el.is_visible() and el.is_enabled():
                    return el
            except Exception:
                continue
    return None


def generate_video_google_flow(produk: dict, raw_clip_out: str) -> tuple[bool, str]:
    cookies_env = os.environ.get("GOOGLE_FLOW_COOKIES_JSON", "").strip()
    if not cookies_env:
        return False, "Secret GOOGLE_FLOW_COOKIES_JSON kosong"

    cookies = _normalkan_cookies_playwright(cookies_env)
    if not cookies:
        return False, "Format GOOGLE_FLOW_COOKIES_JSON tidak valid"

    prompt_flow = produk.get("prompt_flow") or (
        f"Vertical 9:16 commercial product film of {produk.get('query_visual', produk['nama'])}, "
        "quick fast-paced cuts showing different color variations and natural smile in real setting, no text"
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
            page.wait_for_timeout(6000)

            if "accounts.google.com" in page.url:
                browser.close()
                return False, "Cookies Google Flow expired"

            prompt_box = _cari_kotak_prompt_flow(page)
            if prompt_box is None:
                for label_btn in ["New project", "Create with Flow", "Buat project baru", "Get started", "Create", "New"]:
                    try:
                        btn = page.get_by_role("button", name=re.compile(label_btn, re.I)).first
                        if btn.count() > 0 and btn.is_visible():
                            btn.click()
                            page.wait_for_timeout(4000)
                            prompt_box = _cari_kotak_prompt_flow(page)
                            if prompt_box is not None:
                                break
                    except Exception:
                        continue

            if prompt_box is None:
                judul_hal = page.title()
                browser.close()
                return False, f"Input prompt Flow tidak muncul ({judul_hal[:25]})"

            for ratio_text in ["9:16", "Portrait"]:
                try:
                    ratio_opt = page.get_by_text(ratio_text, exact=False).first
                    if ratio_opt.count() > 0 and ratio_opt.is_visible():
                        ratio_opt.click()
                        page.wait_for_timeout(1000)
                        break
                except Exception:
                    pass

            prompt_box.click()
            try:
                prompt_box.fill(prompt_flow)
            except Exception:
                page.keyboard.type(prompt_flow, delay=15)
            page.wait_for_timeout(1000)

            submitted = False
            for gen_label in ["Generate", "Create", "Buat", "Send", "Submit"]:
                try:
                    gen_btn = page.get_by_role("button", name=re.compile(gen_label, re.I)).last
                    if gen_btn.count() > 0 and gen_btn.is_visible() and gen_btn.is_enabled():
                        gen_btn.click()
                        submitted = True
                        break
                except Exception:
                    continue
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
                        return True, "Google Flow AI"

            dl_btn = page.get_by_role("button", name=re.compile("Download", re.I)).last
            if dl_btn.count() > 0 and dl_btn.is_visible():
                with page.expect_download(timeout=45000) as download_info:
                    dl_btn.click()
                download = download_info.value
                download.save_as(raw_clip_out)
                if os.path.exists(raw_clip_out) and os.path.getsize(raw_clip_out) > 20000:
                    browser.close()
                    return True, "Google Flow AI"

            browser.close()
            return False, "Google Flow timeout"
    except Exception as e:
        return False, f"Error Flow: {str(e)[:45]}"


def unduh_foto_produk_nyata(produk: dict, jumlah: int = 4) -> list[str]:
    os.makedirs(TEMP_DIR, exist_ok=True)
    hasil_paths: list[str] = []

    os.makedirs(ASET_DIR, exist_ok=True)
    kata_kunci = produk.get("nama", "").lower().split()[0]
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp"):
        for f in glob.glob(os.path.join(ASET_DIR, ext)):
            if kata_kunci in os.path.basename(f).lower():
                hasil_paths.append(f)

    if len(hasil_paths) >= jumlah:
        return hasil_paths[:jumlah]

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
                            if w_im >= 360 and h_im >= 360:
                                im.convert("RGB").resize((920, 1636), Image.Resampling.LANCZOS).save(out_img, quality=90)
                                hasil_paths.append(out_img)
                            else:
                                os.unlink(out_img)
                except Exception:
                    continue
    except Exception as e:
        print(f"[Info Foto Produk] {e}", flush=True)

    return hasil_paths


def _cari_banyak_klip_video_web(produk: dict, jumlah: int = 2) -> list[str]:
    os.makedirs(TEMP_DIR, exist_ok=True)
    klip_paths: list[str] = []
    queries = [
        produk.get("query_video") or produk.get("nama", "product"),
        f"{produk.get('kategori', 'shopping')} product",
    ]
    headers = {"User-Agent": "ZonaAffiliateBot/1.0 (https://github.com/webcode-collab)"}

    for q in queries:
        if len(klip_paths) >= jumlah:
            break
        try:
            r_wm = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                headers=headers,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": f"filetype:video {q}",
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url|mime|size",
                    "format": "json",
                },
                timeout=20,
            )
            if r_wm.status_code == 200:
                pages = list(((r_wm.json().get("query") or {}).get("pages") or {}).values())
                random.shuffle(pages)
                for pg in pages:
                    if len(klip_paths) >= jumlah:
                        break
                    ii = (pg.get("imageinfo") or [{}])[0]
                    mime = ii.get("mime", "")
                    v_url = ii.get("url", "")
                    size_bytes = int(ii.get("size") or 0)
                    if v_url and ("mp4" in mime or "webm" in mime) and 20000 < size_bytes < 45_000_000:
                        out_v = os.path.join(TEMP_DIR, f"web_motion_{len(klip_paths)}_{random.randint(10,99)}.mp4")
                        dl = requests.get(v_url, headers=headers, timeout=35, stream=True)
                        if dl.status_code == 200:
                            with open(out_v, "wb") as f:
                                for chunk in dl.iter_content(chunk_size=65536):
                                    if chunk:
                                        f.write(chunk)
                            if os.path.exists(out_v) and os.path.getsize(out_v) > 20000:
                                klip_paths.append(out_v)
        except Exception as e:
            print(f"[Info Klip Gerak Web] {e}", flush=True)

    return klip_paths


def buat_banner_overlay_transparan(produk: dict, hook_teks: str, overlay_png: str) -> None:
    w, h = 720, 1280
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas, "RGBA")

    draw.rounded_rectangle([(32, 100), (w - 32, 310)], radius=20, fill=(15, 23, 42, 200), outline=(250, 204, 21, 240), width=3)
    draw.rounded_rectangle([(32, 960), (w - 115, 1080)], radius=18, fill=(15, 23, 42, 210), outline=(250, 204, 21, 240), width=3)

    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    font_path = next((p for p in font_paths if os.path.exists(p)), None)
    if font_path:
        font_judul = ImageFont.truetype(font_path, 30)
        font_isi = ImageFont.truetype(font_path, 22)
    else:
        font_judul = ImageFont.load_default()
        font_isi = ImageFont.load_default()

    kategori_label = produk.get("kategori", "TRENDING")[:24].upper()
    draw.text((54, 118), f"{kategori_label} • PRODUK LARIS", fill=(250, 204, 21, 255), font=font_isi)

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

    y_pos = 155
    for baris in baris_list[:3]:
        draw.text((54, y_pos), baris, fill=(255, 255, 255, 255), font=font_judul)
        y_pos += 38

    draw.text((54, 982), "Cek Promo di Keranjang Kuning", fill=(255, 255, 255, 255), font=font_judul)
    draw.text((54, 1028), f"{produk['nama'][:34]}", fill=(250, 204, 21, 255), font=font_isi)

    canvas.save(overlay_png, "PNG")


def _buat_potongan_cepat_dari_sumber(sumber_path: str, is_video: bool, out_cut: str, durasi: float = 1.5) -> bool:
    if not sumber_path or not os.path.exists(sumber_path):
        return False

    if is_video:
        if os.path.getsize(sumber_path) < 15000:
            return False
        vf = "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,fps=30"
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", sumber_path,
            "-vf", vf,
            "-t", str(durasi),
            "-r", "30",
            "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
            out_cut,
        ]
    else:
        vf = (
            "scale=920:1636:force_original_aspect_ratio=increase,crop=920:1636,"
            "zoompan=z='min(zoom+0.0025,1.15)':d=1:x='(iw-ow)/2':y='(ih-oh)/2':s=720x1280:fps=30"
        )
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-framerate", "30", "-i", sumber_path,
            "-vf", vf,
            "-t", str(durasi),
            "-r", "30",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
            out_cut,
        ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return os.path.exists(out_cut) and os.path.getsize(out_cut) > 5000
    except Exception:
        return False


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


def render_video_bima_720p_30fps(produk: dict, hook_teks: str, video_out: str) -> tuple[str, str]:
    os.makedirs(TEMP_DIR, exist_ok=True)
    audio_path = os.path.join(TEMP_DIR, f"voice_{produk['kode']}.mp3")
    raw_flow_path = os.path.join(TEMP_DIR, f"flow_{produk['kode']}.mp4")
    overlay_path = os.path.join(TEMP_DIR, f"overlay_{produk['kode']}.png")

    cta_singkat = "Cek keranjang kuning sekarang!"
    naskah_promo = f"{hook_teks} {cta_singkat}".strip()
    asyncio.run(buat_suara_promo_id(naskah_promo, audio_path))
    buat_banner_overlay_transparan(produk, hook_teks, overlay_path)

    label_sumber: list[str] = []
    klip_gerak_tersedia: list[str] = []

    ada_flow, info_flow = generate_video_google_flow(produk, raw_flow_path)
    label_sumber.append(info_flow)
    if ada_flow and os.path.exists(raw_flow_path):
        klip_gerak_tersedia.append(raw_flow_path)

    klip_web = _cari_banyak_klip_video_web(produk, jumlah=2)
    klip_gerak_tersedia.extend(klip_web)
    if klip_web:
        label_sumber.append(f"{len(klip_web)} Klip Web")

    foto_produk_list = unduh_foto_produk_nyata(produk, jumlah=4)
    if not foto_produk_list:
        fallback_img = os.path.join(TEMP_DIR, "fallback_studio.jpg")
        bg = Image.new("RGB", (920, 1636), (20, 30, 52))
        bg.save(fallback_img, quality=90)
        foto_produk_list = [fallback_img]

    cuts_list: list[str] = []
    for i in range(8):
        cut_file = os.path.join(TEMP_DIR, f"fast_cut_{i}.mp4")
        dibuat = False

        if klip_gerak_tersedia:
            src_vid = klip_gerak_tersedia[i % len(klip_gerak_tersedia)]
            dibuat = _buat_potongan_cepat_dari_sumber(src_vid, is_video=True, out_cut=cut_file, durasi=1.5)

        if not dibuat:
            src_img = foto_produk_list[i % len(foto_produk_list)]
            dibuat = _buat_potongan_cepat_dari_sumber(src_img, is_video=False, out_cut=cut_file, durasi=1.5)

        if dibuat:
            cuts_list.append(cut_file)

    concat_list_path = os.path.join(TEMP_DIR, "cuts_concat.txt")
    with open(concat_list_path, "w", encoding="utf-8") as cf:
        for c_path in cuts_list:
            cf.write(f"file '{os.path.abspath(c_path)}'\n")

    merged_cuts_path = os.path.join(TEMP_DIR, "merged_cuts_12s.mp4")
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", concat_list_path,
            "-t", "12",
            "-r", "30",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
            merged_cuts_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cmd_final = [
        "ffmpeg", "-y",
        "-i", merged_cuts_path,
        "-i", overlay_path,
        "-i", audio_path,
        "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[vout]",
        "-map", "[vout]",
        "-map", "2:a",
        "-t", "12",
        "-r", "30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        video_out,
    ]
    subprocess.run(cmd_final, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bersihkan_temp_lama(simpan_file=video_out)

    info_gabungan = " + ".join(dict.fromkeys(label_sumber))
    return video_out, f"Promo Cepat 12s 720p 30FPS ({info_gabungan})"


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
        return f"Draft Lokal 720p 30FPS Siap ({info_token})"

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
            err_code = (init_res.get("error") or {}).get("code") or ""
            err_msg = (init_res.get("error") or {}).get("message") or str(init_res)
            if "spam_risk_too_many_pending_share" in err_msg or "spam_risk_too_many_pending_share" in err_code:
                return "Limit Pending Draft TikTok Sandbox (bersihkan draf pending di akun TikTok lalu coba lagi)"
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
            "vina": {"name": "Vina", "role": "Market Demand & Trend Scout", "division": "Riset Produk Terlaris Anti-Duplikat", "status": "Standby", "bubble": "Siap riset produk paling laku"},
            "bima": {"name": "Bima", "role": "Promo Video Editor 720p 30fps", "division": "Promo Cepat 12s 720p 30fps", "status": "Standby", "bubble": "Siap render video promo 720p 30fps"},
            "maya": {"name": "Maya", "role": "TikTok Draft & Product Manager", "division": "Manajemen Produk & Inbox Draft", "status": "Standby", "bubble": "Siap kelola produk & draf TikTok"},
            "tio": {"name": "Tio", "role": "AI Copywriter & CTR Specialist", "division": "Hook, Caption & Balasan Komen", "status": "Standby", "bubble": "Menyiapkan hook & balasan komen"},
            "reza": {"name": "Reza", "role": "Head of Affiliate Commerce", "division": "Kontrol Konversi & Katalog", "status": "Monitoring", "bubble": "Mengawasi produk terlaris & promo"},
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
                    data={"chat_id": tg_chat_id, "caption": "Preview Video Promo 12s 720p 30FPS"},
                    files={"video": vf},
                    timeout=90,
                )
    except Exception as e:
        print(f"Info Telegram: {e}", flush=True)


def jalankan_shift_affiliate() -> None:
    state = load_state()
    state["active_work"] = 1
    set_staf(state, "reza", "Monitoring", "Menjalankan riset produk laku & promo 720p 30fps")
    tambah_log(state, "Shift otomatis dimulai — Vina riset produk terlaris yang paling banyak dicari & dibeli.")

    set_staf(state, "vina", "Working", "Menganalisis permintaan pasar & produk terlaris...")
    produk = riset_produk_dinamis_vina(state)

    used = state.get("used_products", [])
    used.append(produk["nama"])
    state["used_products"] = used[-20:]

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
            "dub_type": f"Komisi {item['komisi_est']} • 720p 30fps",
        }
        for idx, item in enumerate(katalog_hist[:4])
    ]
    set_staf(state, "vina", "Standby", f"Produk laku: {produk['nama'][:18]}...")
    tambah_log(state, f"Vina memilih [{produk.get('kategori', 'Umum')}] '{produk['nama']}' ({produk.get('sumber_riset')}).")

    set_staf(state, "tio", "Working", "Menyusun hook jualan, caption & balasan komen...")
    hook_terpilih = produk.get("hook") or f"Produk terlaris yang paling banyak dicari: {produk['nama']}!"
    caption_final = produk.get("caption") or f"{hook_terpilih} {produk.get('cta', '')}"
    balasan_map = produk.get("balasan_komentar") or {}
    draf_komentar = [
        {"topik": "Harga & Promo", "balasan": balasan_map.get("harga_promo", "Cek promo & harga di keranjang kuning ya kak.")},
        {"topik": "Detail & Varian", "balasan": balasan_map.get("ukuran_bahan", "Detail bahan/varian ada di deskripsi keranjang kuning ya kak.")},
        {"topik": "Cara Checkout", "balasan": balasan_map.get("cara_order", "Klik keranjang kuning di kiri bawah video lalu checkout ya kak.")},
    ]
    state["comment_replies"] = draf_komentar
    set_staf(state, "tio", "Standby", "Hook & balasan komen siap")

    set_staf(state, "bima", "Working", "Merender video promo 12s 720p 30fps...")
    video_hasil = os.path.join(TEMP_DIR, f"draft_{produk['kode']}.mp4")
    _, sumber_video = render_video_bima_720p_30fps(produk, hook_terpilih, video_hasil)
    set_staf(state, "bima", "Standby", f"Selesai 720p 30fps ({sumber_video[:18]})")
    tambah_log(state, f"Bima merender video 720x1280 30fps: {sumber_video}.")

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
        f"🎬 *ZONA AFFILIATE HQ — PRODUK TERLARIS & PROMO 720P 30FPS*\n"
        f"Kategori: {produk.get('kategori', 'Umum')}\n"
        f"Produk: {produk['nama']}\n"
        f"Alasan Laku: {produk.get('alasan_laku', '-')}\n"
        f"Engine Video: {sumber_video}\n"
        f"Status: {status_kirim}\n\n"
        f"Caption & CTA:\n{caption_final}\n\n"
        f"💬 *Draf Balas Komentar:*\n{teks_komen_tg}",
        video_file=video_hasil,
    )

    state["active_work"] = 0
    set_staf(state, "reza", "Monitoring", "Shift selesai — video promo 12s 720p 30fps siap")


if __name__ == "__main__":
    jalankan_shift_affiliate()
