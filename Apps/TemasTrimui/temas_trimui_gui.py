#!/usr/bin/env python3
"""
Temas Trimui — Loja e gerenciador de temas para Trimui Smart Pro.
Creditos: Desenvolvido por Rhuan Felipe (ig: @rhuanfelipee)
Baseado na arquitetura visual e de entrada do app Baixar Port.
"""
import faulthandler
import glob
import hashlib
import json
import os
import re
import select
import shutil
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

try:
    import fcntl
except ImportError:
    fcntl = None

faulthandler.enable()

import sdl2
import sdl2.ext
import sdl2.sdlimage as sdlimage

APP_VERSION = "1.0.0-test"
SD_ROOT = "/mnt/SDCARD"
APP_DIR = os.path.join(SD_ROOT, "Apps", "TemasTrimui")
THEMES_DIR = os.path.join(SD_ROOT, "Themes")
BACKGROUNDS_DIR = os.path.join(SD_ROOT, "Backgrounds")
ICONS_DIR = os.path.join(SD_ROOT, "Icons")
EMUS_DIR = os.path.join(SD_ROOT, "Emus")
CROSSMIX_CFG_PATH = os.path.join(SD_ROOT, "System", "etc", "crossmix.json")
SYSTEM_JSON_PATH = "/mnt/UDISK/system.json"
SYSTEMVAL_BIN = "/usr/trimui/bin/systemval"
MAINUI_STATE_SH = os.path.join(SD_ROOT, "System", "usr", "trimui", "scripts", "mainui_state_update.sh")
BEST_DIR = os.path.join(SD_ROOT, "Best")
DEFAULT_UI_THEME = "CrossMix - OS"
SYSTEMTOOLS_BG_DIR = os.path.join(
    SD_ROOT, "Apps", "SystemTools", "Menu", "ADVANCED SETTINGS##BACKGROUNDS (value)"
)
BUNDLED_DIR = os.path.join(APP_DIR, "bundled_themes")
BUNDLED_PREVIEWS_DIR = os.path.join(APP_DIR, "bundled_previews")
PREVIEW_CACHE_DIR = os.path.join(APP_DIR, "previews_cache")
TMP_DIR = os.path.join(APP_DIR, "_tmp")
LOCAL_CATALOG_PATH = os.path.join(APP_DIR, "catalog_local.json")
REMOTE_CONFIG_PATH = os.path.join(APP_DIR, "remote_config.json")
CACHE_CATALOG_PATH = os.path.join(APP_DIR, "catalog_cache.json")
META_FILENAME = ".temas_trimui_meta.json"

FONT_PATH = os.path.join(SD_ROOT, "System", "resources", "DejaVuSans.ttf")
if not os.path.isfile(FONT_PATH):
    FONT_PATH = os.path.join(
        SD_ROOT, "Apps", "PortMaster", "PortMaster", "pylibs", "resources", "DejaVuSans.ttf"
    )

USER_AGENT = "TemasTrimui/1.0 (Linux aarch64)"
W, H = 1280, 720

# Colors (R, G, B, A) — Obsidian Slate + Brotherhood Gold/Crimson accents
C_BG = (11, 13, 19, 255)
C_TOPBAR = (16, 19, 28, 255)
C_PANEL = (19, 23, 33, 255)
C_CARD = (23, 27, 39, 255)
C_CARD_SEL = (32, 39, 58, 255)
C_BORDER = (46, 56, 78, 255)
C_ACCENT = (214, 176, 98, 255)
C_ACCENT_BLUE = (56, 132, 255, 255)
C_CRIMSON = (182, 34, 44, 255)
C_GREEN = (34, 197, 94, 255)
C_GREEN_DARK = (20, 74, 44, 255)
C_YELLOW = (245, 180, 45, 255)
C_RED = (232, 68, 64, 255)
C_TEXT = (244, 246, 250, 255)
C_MUTED = (148, 158, 178, 255)
C_BADGE = (34, 41, 58, 255)


def get_ssl_context():
    for ca_path in (
        "/etc/ssl/certs/ca-certificates.crt",
        os.path.join(SD_ROOT, "System", "etc", "ssl", "certs", "ca-certificates.crt"),
        os.path.join(APP_DIR, "cacert.pem"),
    ):
        if os.path.isfile(ca_path):
            return ssl.create_default_context(cafile=ca_path)
    return ssl._create_unverified_context()


SSL_CTX = get_ssl_context()


def parse_version(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v or "0"))]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def free_sd_gb():
    try:
        st = os.statvfs(SD_ROOT if os.path.isdir(SD_ROOT) else "/")
        return (st.f_bavail * st.f_frsize) / (1024 ** 3)
    except Exception:
        return 0.0


def load_json_file(path, default=None):
    if not os.path.isfile(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        print(f"[JSON] Erro ao ler {path}: {exc}", flush=True)
        return default


def save_json_file(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def read_installed_themes():
    """Return dict theme_id -> metadata for themes installed via Temas Trimui."""
    installed = {}
    if not os.path.isdir(THEMES_DIR):
        return installed
    for name in os.listdir(THEMES_DIR):
        tdir = os.path.join(THEMES_DIR, name)
        if not os.path.isdir(tdir):
            continue
        meta_path = os.path.join(tdir, META_FILENAME)
        meta = load_json_file(meta_path)
        if isinstance(meta, dict) and meta.get("id"):
            meta["folder_name"] = name
            meta["path"] = tdir
            installed[meta["id"]] = meta
    return installed


def load_remote_catalog_url():
    cfg = load_json_file(REMOTE_CONFIG_PATH, {})
    if not isinstance(cfg, dict):
        return ""
    return str(cfg.get("catalog_url") or "").strip()


def fetch_remote_catalog(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("themes"), list):
        raise ValueError("catalog.json remoto invalido")
    return data


def merge_catalogs(local_data, remote_data):
    """Merge local bundled catalog + remote GitHub catalog (remote overrides same id if newer)."""
    by_id = {}
    for src, is_local in ((local_data, True), (remote_data, False)):
        if not isinstance(src, dict):
            continue
        for item in src.get("themes", []):
            if not isinstance(item, dict) or not item.get("id"):
                continue
            tid = item["id"]
            entry = dict(item)
            entry["_source"] = "local" if is_local else "remote"
            prev = by_id.get(tid)
            if prev is None:
                by_id[tid] = entry
            else:
                if parse_version(entry.get("version")) >= parse_version(prev.get("version")):
                    # Preserve local fallback zip if remote doesn't specify one
                    if not entry.get("download_url") and prev.get("local_zip"):
                        entry["local_zip"] = prev["local_zip"]
                    if not entry.get("preview_url") and prev.get("local_preview"):
                        entry["local_preview"] = prev["local_preview"]
                    by_id[tid] = entry
    return list(by_id.values())


class EvdevInput:
    """Direct /dev/input polling matching Baixar Port for reliable Trimui Smart Pro controls."""

    def __init__(self):
        self.fds = []
        self.grabbed_fds = []
        self.last_repeat_t = {}
        self.abs_trig_state = {}
        for path in sorted(glob.glob("/dev/input/event*")):
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
                self.fds.append(fd)
                if fcntl is not None:
                    try:
                        keybits = bytearray(96)
                        fcntl.ioctl(fd, 0x80604521, keybits)
                        has_power = bool(keybits[14] & (1 << 4))
                        has_gamepad = bool(keybits[38] & 1)
                        if has_power and not has_gamepad:
                            fcntl.ioctl(fd, 0x40044590, 1)
                            self.grabbed_fds.append(fd)
                    except Exception:
                        pass
            except Exception:
                pass

    def close(self):
        for fd in self.grabbed_fds:
            try:
                if fcntl is not None:
                    fcntl.ioctl(fd, 0x40044590, 0)
            except Exception:
                pass
        self.grabbed_fds = []
        for fd in self.fds:
            try:
                os.close(fd)
            except Exception:
                pass
        self.fds = []

    def poll(self):
        actions = []
        if not self.fds:
            return actions
        try:
            readable, _, _ = select.select(self.fds, [], [], 0)
        except Exception:
            return actions
        now = time.time()
        for fd in readable:
            try:
                data = os.read(fd, 24 * 16)
            except BlockingIOError:
                continue
            except Exception:
                continue
            for off in range(0, len(data) - 23, 24):
                _, _, ev_type, code, value = struct.unpack("llHHi", data[off : off + 24])
                act = None
                if ev_type == 1 and value in (1, 2):
                    if code == 116:
                        if value == 1:
                            actions.append("POWER")
                        continue
                    if value == 2:
                        if now - self.last_repeat_t.get(code, 0) < 0.12:
                            continue
                        self.last_repeat_t[code] = now
                    else:
                        self.last_repeat_t[code] = now + 0.16
                    act = {
                        103: "UP", 544: "UP",
                        108: "DOWN", 545: "DOWN",
                        105: "LEFT", 546: "LEFT",
                        106: "RIGHT", 547: "RIGHT",
                        28: "A", 57: "A", 305: "A",
                        1: "B", 14: "B", 304: "B", 316: "B",
                        307: "Y",
                        308: "X",
                        310: "L1",
                        311: "R1",
                        312: "L2",
                        313: "R2",
                        314: "SELECT",
                        315: "START",
                    }.get(code)
                elif ev_type == 3:
                    if code == 17:
                        act = "UP" if value < 0 else ("DOWN" if value > 0 else None)
                    elif code == 16:
                        act = "LEFT" if value < 0 else ("RIGHT" if value > 0 else None)
                    elif code in (2, 10):
                        pressed = value > 64
                        prev = self.abs_trig_state.get((fd, "L2"), False)
                        self.abs_trig_state[(fd, "L2")] = pressed
                        if pressed and not prev:
                            act = "L2"
                    elif code in (5, 9):
                        pressed = value > 64
                        prev = self.abs_trig_state.get((fd, "R2"), False)
                        self.abs_trig_state[(fd, "R2")] = pressed
                        if pressed and not prev:
                            act = "R2"
                if act:
                    actions.append(act)
        return actions


class TemasTrimuiApp:
    def __init__(self):
        sdl2.ext.init(controller=False)
        self.window = sdl2.ext.Window(
            "Temas Trimui",
            size=(W, H),
            flags=sdl2.SDL_WINDOW_FULLSCREEN_DESKTOP,
        )
        self.renderer = sdl2.ext.renderer.Renderer(self.window)
        try:
            self.renderer.blendmode = sdl2.SDL_BLENDMODE_BLEND
        except Exception:
            pass
        sdl2.ext.renderer.set_texture_scale_quality("linear")
        self.window.show()

        self.font_xl = sdl2.ext.FontTTF(FONT_PATH, 30, (255, 255, 255, 255))
        self.font_lg = sdl2.ext.FontTTF(FONT_PATH, 24, (255, 255, 255, 255))
        self.font_md = sdl2.ext.FontTTF(FONT_PATH, 19, (255, 255, 255, 255))
        self.font_sm = sdl2.ext.FontTTF(FONT_PATH, 15, (255, 255, 255, 255))

        self.text_cache = {}
        self.preview_cache = {}
        self.preview_pending = set()
        self.evdev = EvdevInput()

        self.all_themes = []
        self.themes = []
        self.installed = {}
        self.idx = 0
        self.scroll = 0
        self.grid_cols = 3
        self.grid_rows = 2
        self.visible_cards = self.grid_cols * self.grid_rows

        self.focus_area = "GRID"  # GRID or NAV
        self.nav_idx = 0  # 0: Catalogo, 1: Instalados, 2: Atualizar, 3: Creditos
        self.tab = "CATALOG"  # CATALOG or INSTALLED
        self.state = "LIST"  # LIST, DETAIL, PROGRESS, DONE, ERROR, CREDITS, CONFIRM_REMOVE

        self.remote_url = load_remote_catalog_url()
        self.status_msg = "Pronto"
        self.progress_title = ""
        self.progress_step = ""
        self.progress_pct = 0.0
        self.done_msg = ""
        self.error_msg = ""
        self.lock = threading.Lock()
        self.running = True
        self.busy = False

        os.makedirs(PREVIEW_CACHE_DIR, exist_ok=True)
        os.makedirs(THEMES_DIR, exist_ok=True)
        self.reload_catalog(fetch_remote=bool(self.remote_url))

    def get_theme_status(self, item):
        tid = item["id"]
        inst = self.installed.get(tid)
        if not inst:
            return "LOCAL" if item.get("local_zip") and not item.get("download_url") else "NEW"
        local_v = parse_version(inst.get("version"))
        remote_v = parse_version(item.get("version"))
        if remote_v > local_v:
            return "UPDATE"
        return "INSTALLED"

    def apply_filter(self):
        if self.tab == "INSTALLED":
            self.themes = [t for t in self.all_themes if t["id"] in self.installed]
        else:
            self.themes = list(self.all_themes)
        if self.idx >= len(self.themes):
            self.idx = max(0, len(self.themes) - 1)
        self._clamp_scroll()

    def _clamp_scroll(self):
        if not self.themes:
            self.scroll = 0
            return
        row = self.idx // self.grid_cols
        top_row = self.scroll // self.grid_cols
        if row < top_row:
            self.scroll = row * self.grid_cols
        elif row >= top_row + self.grid_rows:
            self.scroll = (row - self.grid_rows + 1) * self.grid_cols

    def reload_catalog(self, fetch_remote=False):
        self.installed = read_installed_themes()
        local_data = load_json_file(LOCAL_CATALOG_PATH, {"themes": []})
        cache_data = load_json_file(CACHE_CATALOG_PATH, {"themes": []})
        self.all_themes = merge_catalogs(local_data, cache_data)
        self.apply_filter()
        if not fetch_remote:
            if not self.remote_url:
                self.status_msg = "Modo teste local (tema embutido pronto para instalar)"
            else:
                self.status_msg = f"{len(self.all_themes)} tema(s) disponivel(is)"
            return

        if self.busy:
            return
        self.busy = True
        self.status_msg = "Verificando catalogo no GitHub..."

        def worker():
            try:
                remote_data = fetch_remote_catalog(self.remote_url)
                save_json_file(CACHE_CATALOG_PATH, remote_data)
                with self.lock:
                    self.installed = read_installed_themes()
                    self.all_themes = merge_catalogs(local_data, remote_data)
                    self.apply_filter()
                    self.status_msg = f"Catalogo atualizado: {len(self.all_themes)} tema(s)"
            except Exception as exc:
                with self.lock:
                    self.status_msg = f"Offline/erro GitHub: {str(exc)[:60]}"
            finally:
                self.busy = False

        threading.Thread(target=worker, daemon=True).start()

    def start_install(self, item):
        if self.busy:
            return
        self.busy = True
        self.state = "PROGRESS"
        self.progress_title = item.get("name", item["id"])
        self.progress_step = "Preparando instalacao..."
        self.progress_pct = 0.05

        def worker():
            zip_path = None
            tmp_extract = os.path.join(TMP_DIR, "extract")
            try:
                os.makedirs(TMP_DIR, exist_ok=True)
                if os.path.isdir(tmp_extract):
                    shutil.rmtree(tmp_extract, ignore_errors=True)
                os.makedirs(tmp_extract, exist_ok=True)

                dl_url = str(item.get("download_url") or "").strip()
                local_rel = str(item.get("local_zip") or "").strip()
                local_zip = os.path.join(APP_DIR, local_rel) if local_rel else ""

                print(f"[START] Baixando tema id={item['id']} url={dl_url!r} local={local_zip!r}", flush=True)
                if dl_url:
                    zip_path = os.path.join(TMP_DIR, f"{item['id']}.zip")
                    with self.lock:
                        self.progress_step = "Baixando pacote do GitHub..."
                        self.progress_pct = 0.10
                    req = urllib.request.Request(dl_url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as resp:
                        total = int(resp.headers.get("Content-Length") or 0)
                        done = 0
                        with open(zip_path, "wb") as out:
                            while True:
                                chunk = resp.read(65536)
                                if not chunk:
                                    break
                                out.write(chunk)
                                done += len(chunk)
                                if total > 0:
                                    with self.lock:
                                        self.progress_pct = 0.10 + 0.50 * (done / total)
                                        self.progress_step = (
                                            f"Baixando... {done / 1048576:.2f} / {total / 1048576:.2f} MB"
                                        )
                elif local_zip and os.path.isfile(local_zip):
                    zip_path = local_zip
                    with self.lock:
                        self.progress_step = "Usando tema embutido no app..."
                        self.progress_pct = 0.35
                else:
                    raise FileNotFoundError("Pacote do tema nao encontrado.")

                expected_sha = str(item.get("sha256") or "").strip().lower()
                if expected_sha:
                    with self.lock:
                        self.progress_step = "Verificando integridade (SHA-256)..."
                        self.progress_pct = 0.65
                    actual_sha = sha256_file(zip_path)
                    if actual_sha != expected_sha:
                        raise ValueError("Arquivo corrompido (SHA-256 divergente).")

                with self.lock:
                    self.progress_step = "Extraindo tema..."
                    self.progress_pct = 0.75
                print(f"[EXTRACT] Extraindo {zip_path} -> {tmp_extract}", flush=True)
                with zipfile.ZipFile(zip_path, "r") as zf:
                    zf.extractall(tmp_extract)

                # Support both full pack (Themes/<name>/ + Backgrounds/<name>/) and legacy (<name>/config.json)
                entries = [
                    e for e in os.listdir(tmp_extract) if not e.startswith("__MACOSX")
                ]
                folder_name = item.get("folder_name") or item["id"]
                bg_src_dir = None
                bg_folder_name = None

                themes_sub = os.path.join(tmp_extract, "Themes")
                bgs_sub = os.path.join(tmp_extract, "Backgrounds")
                icons_sub = os.path.join(tmp_extract, "Icons")
                asset_map_path = os.path.join(tmp_extract, "asset_map.json")
                icons_src_dir = None
                icons_folder_name = None
                if os.path.isfile(asset_map_path) and os.path.isdir(themes_sub):
                    amap = load_json_file(asset_map_path, {}) or {}
                    t_entries = [e for e in os.listdir(themes_sub) if os.path.isdir(os.path.join(themes_sub, e))]
                    if not t_entries:
                        raise ValueError("Pasta Themes/ vazia no pacote.")
                    folder_name = t_entries[0]
                    src_dir = os.path.join(themes_sub, folder_name)
                    base_bg_dir = os.path.join(tmp_extract, "base_backgrounds")
                    bg_map = amap.get("backgrounds") or {}
                    if bg_map and os.path.isdir(base_bg_dir):
                        with self.lock:
                            self.progress_step = "Expandindo backgrounds otimizados..."
                            self.progress_pct = 0.80
                        bg_folder_name = amap.get("folder_name") or folder_name
                        bg_src_dir = os.path.join(tmp_extract, "_expanded_bg")
                        os.makedirs(bg_src_dir, exist_ok=True)
                        for dst_name, src_key in bg_map.items():
                            sp = os.path.join(base_bg_dir, src_key)
                            if os.path.isfile(sp):
                                shutil.copy2(sp, os.path.join(bg_src_dir, dst_name))
                    base_ic_dir = os.path.join(tmp_extract, "base_icons")
                    ic_map = amap.get("icons") or {}
                    if ic_map and os.path.isdir(base_ic_dir):
                        with self.lock:
                            self.progress_step = "Expandindo icones otimizados..."
                            self.progress_pct = 0.83
                        icons_folder_name = amap.get("folder_name") or folder_name
                        icons_src_dir = os.path.join(tmp_extract, "_expanded_icons")
                        ic_emus_tmp = os.path.join(icons_src_dir, "Emus")
                        os.makedirs(ic_emus_tmp, exist_ok=True)
                        for dst_name, src_key in ic_map.items():
                            sp = os.path.join(base_ic_dir, src_key)
                            if os.path.isfile(sp):
                                shutil.copy2(sp, os.path.join(ic_emus_tmp, dst_name))
                elif os.path.isdir(themes_sub):
                    t_entries = [e for e in os.listdir(themes_sub) if os.path.isdir(os.path.join(themes_sub, e))]
                    if not t_entries:
                        raise ValueError("Pasta Themes/ vazia no pacote.")
                    folder_name = t_entries[0]
                    src_dir = os.path.join(themes_sub, folder_name)
                    if os.path.isdir(bgs_sub):
                        b_entries = [e for e in os.listdir(bgs_sub) if os.path.isdir(os.path.join(bgs_sub, e))]
                        if b_entries:
                            bg_folder_name = b_entries[0]
                            bg_src_dir = os.path.join(bgs_sub, bg_folder_name)
                    if os.path.isdir(icons_sub):
                        i_entries = [e for e in os.listdir(icons_sub) if os.path.isdir(os.path.join(icons_sub, e))]
                        if i_entries:
                            icons_folder_name = i_entries[0]
                            icons_src_dir = os.path.join(icons_sub, icons_folder_name)
                else:
                    src_dir = tmp_extract
                    if len(entries) == 1 and os.path.isdir(os.path.join(tmp_extract, entries[0])):
                        folder_name = entries[0]
                        src_dir = os.path.join(tmp_extract, entries[0])

                if not os.path.isfile(os.path.join(src_dir, "config.json")):
                    raise ValueError("Tema invalido: config.json ausente.")

                with self.lock:
                    self.progress_step = "Instalando em /mnt/SDCARD/Themes..."
                    self.progress_pct = 0.85
                dest_dir = os.path.join(THEMES_DIR, folder_name)
                print(f"[INSTALL] Movendo {src_dir} -> {dest_dir}", flush=True)
                bak_dir = dest_dir + ".bak_tmp"
                if os.path.isdir(bak_dir):
                    shutil.rmtree(bak_dir, ignore_errors=True)
                if os.path.isdir(dest_dir):
                    os.rename(dest_dir, bak_dir)
                try:
                    shutil.move(src_dir, dest_dir)
                    bg_count = 0
                    prev_bg = "Default"
                    if bg_src_dir and bg_folder_name:
                        # Save previous active CrossMix background pack so uninstall can restore it
                        try:
                            cm_prev = load_json_file(CROSSMIX_CFG_PATH, {})
                            if isinstance(cm_prev, dict) and cm_prev.get("BACKGROUNDS"):
                                candidate = str(cm_prev["BACKGROUNDS"])
                                if candidate != bg_folder_name and os.path.isdir(os.path.join(BACKGROUNDS_DIR, candidate)):
                                    prev_bg = candidate
                        except Exception:
                            pass
                        os.makedirs(BACKGROUNDS_DIR, exist_ok=True)
                        bg_dest_dir = os.path.join(BACKGROUNDS_DIR, bg_folder_name)
                        bg_bak_dir = bg_dest_dir + ".bak_tmp"
                        with self.lock:
                            self.progress_step = "Instalando e aplicando fundos em Jogos..."
                            self.progress_pct = 0.91
                        print(f"[INSTALL BG] Movendo {bg_src_dir} -> {bg_dest_dir}", flush=True)
                        if os.path.isdir(bg_bak_dir):
                            shutil.rmtree(bg_bak_dir, ignore_errors=True)
                        if os.path.isdir(bg_dest_dir):
                            os.rename(bg_dest_dir, bg_bak_dir)
                        try:
                            shutil.move(bg_src_dir, bg_dest_dir)
                        except Exception:
                            if os.path.isdir(bg_bak_dir) and not os.path.isdir(bg_dest_dir):
                                os.rename(bg_bak_dir, bg_dest_dir)
                            raise
                        if os.path.isdir(bg_bak_dir):
                            shutil.rmtree(bg_bak_dir, ignore_errors=True)
                        bg_count = len([f for f in os.listdir(bg_dest_dir) if f.lower().endswith(".png")])
                        # Automatically apply backgrounds to all Emus/*/config.json
                        self._set_emus_backgrounds(bg_folder_name)
                        if os.path.isdir(SYSTEMTOOLS_BG_DIR):
                            ref_sh = os.path.join(SYSTEMTOOLS_BG_DIR, "Epic Noir.sh")
                            new_sh = os.path.join(SYSTEMTOOLS_BG_DIR, f"{bg_folder_name}.sh")
                            if os.path.isfile(ref_sh) and not os.path.isfile(new_sh):
                                try:
                                    shutil.copy2(ref_sh, new_sh)
                                except Exception:
                                    pass

                    icons_count = 0
                    prev_icons = "Default"
                    if icons_src_dir and icons_folder_name:
                        try:
                            cm_prev = load_json_file(CROSSMIX_CFG_PATH, {})
                            if isinstance(cm_prev, dict) and cm_prev.get("ICONS"):
                                cand_ic = str(cm_prev["ICONS"])
                                if cand_ic != icons_folder_name and os.path.isdir(os.path.join(ICONS_DIR, cand_ic, "Emus")):
                                    prev_icons = cand_ic
                        except Exception:
                            pass
                        os.makedirs(ICONS_DIR, exist_ok=True)
                        ic_dest_dir = os.path.join(ICONS_DIR, icons_folder_name)
                        ic_bak_dir = ic_dest_dir + ".bak_tmp"
                        with self.lock:
                            self.progress_step = "Instalando icones personalizados..."
                            self.progress_pct = 0.96
                        print(f"[INSTALL ICONS] Movendo {icons_src_dir} -> {ic_dest_dir}", flush=True)
                        if os.path.isdir(ic_bak_dir):
                            shutil.rmtree(ic_bak_dir, ignore_errors=True)
                        if os.path.isdir(ic_dest_dir):
                            os.rename(ic_dest_dir, ic_bak_dir)
                        try:
                            shutil.move(icons_src_dir, ic_dest_dir)
                        except Exception:
                            if os.path.isdir(ic_bak_dir) and not os.path.isdir(ic_dest_dir):
                                os.rename(ic_bak_dir, ic_dest_dir)
                            raise
                        if os.path.isdir(ic_bak_dir):
                            shutil.rmtree(ic_bak_dir, ignore_errors=True)
                        ic_emus_dir = os.path.join(ic_dest_dir, "Emus")
                        if os.path.isdir(ic_emus_dir):
                            icons_count = len([f for f in os.listdir(ic_emus_dir) if f.lower().endswith(".png")])
                        self._set_emus_icons(icons_folder_name)

                    meta = {
                        "id": item["id"],
                        "name": item.get("name", folder_name),
                        "version": item.get("version", "1.0.0"),
                        "author": item.get("author", "Rhuan Felipe"),
                        "folder_name": folder_name,
                        "backgrounds_folder": bg_folder_name or "",
                        "backgrounds_count": bg_count,
                        "previous_backgrounds": prev_bg,
                        "icons_folder": icons_folder_name or "",
                        "icons_count": icons_count,
                        "previous_icons": prev_icons,
                        "installed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    save_json_file(os.path.join(dest_dir, META_FILENAME), meta)
                    # Automatically activate the newly downloaded/updated theme globally (MainUI + Best + Backgrounds + Icons)
                    self._set_mainui_theme(folder_name)
                    self._set_best_backgrounds(folder_name)
                except Exception:
                    if os.path.isdir(bak_dir) and not os.path.isdir(dest_dir):
                        os.rename(bak_dir, dest_dir)
                    raise
                if os.path.isdir(bak_dir):
                    shutil.rmtree(bak_dir, ignore_errors=True)

                try:
                    os.sync()
                except Exception:
                    pass

                with self.lock:
                    self.installed = read_installed_themes()
                    self.apply_filter()
                    self.progress_pct = 1.0
                    bg_line = (
                        f"Fundos de Jogos aplicados ({bg_count} sistemas)!\n"
                        if bg_folder_name
                        else ""
                    )
                    self.done_msg = (
                        f"Tema '{item.get('name', folder_name)}' instalado e ATIVADO!\n\n"
                        f"{bg_line}"
                        "Ao sair do app, o novo visual, fonte e musica\n"
                        "ja estarao aplicados em todo o Trimui."
                    )
                    self.state = "DONE"
                    self.status_msg = "Tema e backgrounds baixados!"
                print(f"[DONE] Tema pronto em {dest_dir} (bg={bg_folder_name})", flush=True)
            except Exception as exc:
                print(f"[INSTALL ERROR] {exc}", flush=True)
                with self.lock:
                    self.error_msg = str(exc)
                    self.state = "ERROR"
            finally:
                try:
                    if os.path.isdir(TMP_DIR):
                        shutil.rmtree(TMP_DIR, ignore_errors=True)
                except Exception:
                    pass
                self.busy = False

        threading.Thread(target=worker, daemon=True).start()

    def _set_emus_backgrounds(self, bg_folder):
        bg_dir = os.path.join(BACKGROUNDS_DIR, bg_folder)
        if not os.path.isdir(bg_dir):
            return 0
        count = 0
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            bg_png = os.path.join(bg_dir, f"{name}.png")
            if not os.path.isfile(cfg_path) or not os.path.isfile(bg_png):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if isinstance(cfg, dict):
                    cfg["background"] = f"/mnt/SDCARD/Backgrounds/{bg_folder}/{name}.png"
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[BG APPLY] WARN {name}: {exc}", flush=True)
        try:
            cm = load_json_file(CROSSMIX_CFG_PATH, {})
            if not isinstance(cm, dict):
                cm = {}
            cm["BACKGROUNDS"] = bg_folder
            save_json_file(CROSSMIX_CFG_PATH, cm)
        except Exception:
            pass
        print(f"[BG APPLY] {bg_folder} -> {count} sistemas", flush=True)
        return count

    def _set_emus_icons(self, icons_folder):
        ic_dir = os.path.join(ICONS_DIR, icons_folder, "Emus")
        if not os.path.isdir(ic_dir):
            return 0
        count = 0
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            ic_png = os.path.join(ic_dir, f"{name}.png")
            if not os.path.isfile(cfg_path) or not os.path.isfile(ic_png):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if isinstance(cfg, dict):
                    cfg["icon"] = f"/mnt/SDCARD/Icons/{icons_folder}/Emus/{name}.png"
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[ICONS APPLY] WARN {name}: {exc}", flush=True)
        try:
            cm = load_json_file(CROSSMIX_CFG_PATH, {})
            if not isinstance(cm, dict):
                cm = {}
            cm["ICONS"] = icons_folder
            save_json_file(CROSSMIX_CFG_PATH, cm)
        except Exception:
            pass
        print(f"[ICONS APPLY] {icons_folder} -> {count} sistemas", flush=True)
        return count

    def _get_mainui_theme(self):
        cfg = load_json_file(SYSTEM_JSON_PATH, {})
        if isinstance(cfg, dict) and cfg.get("theme"):
            p = str(cfg["theme"]).rstrip("/")
            return os.path.basename(p)
        return ""

    def _set_mainui_theme(self, theme_folder):
        if not theme_folder:
            return False
        tdir = os.path.join(THEMES_DIR, theme_folder)
        if not os.path.isdir(tdir):
            return False
        theme_val = f"/mnt/SDCARD/Themes/{theme_folder}/"
        ok = False
        if os.path.isfile(SYSTEMVAL_BIN):
            try:
                subprocess.run([SYSTEMVAL_BIN, "theme", theme_val], check=False)
                ok = True
                print(f"[MAINUI THEME] systemval theme -> {theme_val}", flush=True)
            except Exception as exc:
                print(f"[MAINUI THEME] systemval ERR: {exc}", flush=True)
        # Fallback: update /mnt/UDISK/system.json directly if readable/writable
        if not ok and os.path.isfile(SYSTEM_JSON_PATH):
            try:
                cfg = load_json_file(SYSTEM_JSON_PATH, {})
                if isinstance(cfg, dict):
                    cfg["theme"] = theme_val
                    save_json_file(SYSTEM_JSON_PATH, cfg)
                    ok = True
                    print(f"[MAINUI THEME] json -> {theme_val}", flush=True)
            except Exception as exc:
                print(f"[MAINUI THEME] json ERR: {exc}", flush=True)
        if os.path.isfile(MAINUI_STATE_SH):
            try:
                subprocess.run(["sh", MAINUI_STATE_SH, "THEMES", theme_folder], check=False)
            except Exception:
                pass
        return ok

    def _set_best_backgrounds(self, theme_folder):
        dedicated = os.path.join(THEMES_DIR, theme_folder, "best-bg.png")
        fallback = os.path.join(THEMES_DIR, theme_folder, "skin", "bg.png")
        src_bg = dedicated if os.path.isfile(dedicated) else fallback
        if not os.path.isfile(src_bg) or not os.path.isdir(BEST_DIR):
            return 0
        count = 0
        for name in sorted(os.listdir(BEST_DIR)):
            col_dir = os.path.join(BEST_DIR, name)
            if not os.path.isdir(col_dir):
                continue
            dst_bg = os.path.join(col_dir, "bg.png")
            bak_bg = os.path.join(col_dir, "bg.png.bak")
            try:
                if os.path.isfile(dst_bg) and not os.path.isfile(bak_bg):
                    shutil.copy2(dst_bg, bak_bg)
                shutil.copy2(src_bg, dst_bg)
                count += 1
            except Exception as exc:
                print(f"[BEST BG] WARN {name}: {exc}", flush=True)
        print(f"[BEST BG] {theme_folder} -> {count} colecoes", flush=True)
        return count

    def _restore_best_backgrounds(self):
        if not os.path.isdir(BEST_DIR):
            return
        for name in sorted(os.listdir(BEST_DIR)):
            col_dir = os.path.join(BEST_DIR, name)
            dst_bg = os.path.join(col_dir, "bg.png")
            bak_bg = os.path.join(col_dir, "bg.png.bak")
            if os.path.isfile(bak_bg):
                try:
                    shutil.copy2(bak_bg, dst_bg)
                except Exception:
                    pass

    def get_active_pack_folder(self):
        cm = load_json_file(CROSSMIX_CFG_PATH, {})
        if isinstance(cm, dict):
            return str(cm.get("BACKGROUNDS") or cm.get("ICONS") or "").strip()
        return ""

    def is_theme_active(self, item):
        inst = self.installed.get(item.get("id"))
        if not inst:
            return False
        folder = inst.get("folder_name") or item.get("folder_name") or ""
        bg_f = inst.get("backgrounds_folder") or folder
        active_bg = self.get_active_pack_folder()
        active_ui = self._get_mainui_theme()
        if active_ui:
            return bool(folder and active_ui == folder and active_bg == bg_f)
        return bool(active_bg and bg_f and active_bg == bg_f)

    def activate_theme(self, item):
        inst = self.installed.get(item["id"])
        if not inst:
            self.start_install(item)
            return
        theme_folder = inst.get("folder_name") or item.get("folder_name") or item["id"]
        bg_folder = inst.get("backgrounds_folder") or theme_folder
        ic_folder = inst.get("icons_folder") or theme_folder
        bg_n = self._set_emus_backgrounds(bg_folder) if os.path.isdir(os.path.join(BACKGROUNDS_DIR, bg_folder)) else 0
        ic_n = self._set_emus_icons(ic_folder) if os.path.isdir(os.path.join(ICONS_DIR, ic_folder, "Emus")) else 0
        ui_ok = self._set_mainui_theme(theme_folder)
        self._set_best_backgrounds(theme_folder)
        try:
            os.sync()
        except Exception:
            pass
        ui_txt = "Tema da UI aplicado via systemval!" if ui_ok else "Se necessario, confirme em Configuracoes -> Temas."
        self.done_msg = (
            f"Tema '{item.get('name', theme_folder)}' ATIVADO!\n\n"
            f"Fundos: {bg_n} sistemas  •  Icones: {ic_n} sistemas.\n"
            f"{ui_txt}\n"
            "Saia do app para ver o novo tema completo."
        )
        self.state = "DONE"
        self.status_msg = f"Ativo: {item.get('name', theme_folder)}"
        print(f"[ACTIVATE] {theme_folder} (ui={ui_ok}, bg={bg_n}, icons={ic_n})", flush=True)

    def deactivate_theme(self, item):
        inst = self.installed.get(item["id"])
        if not inst:
            self.state = "LIST"
            return
        bg_folder = inst.get("backgrounds_folder") or ""
        ic_folder = inst.get("icons_folder") or ""
        # Restore clean Default/system packs (fallback to saved previous if Default missing)
        target_bg = "Default" if os.path.isdir(os.path.join(BACKGROUNDS_DIR, "Default")) else (inst.get("previous_backgrounds") or "Default")
        target_ic = "Default" if os.path.isdir(os.path.join(ICONS_DIR, "Default", "Emus")) else (inst.get("previous_icons") or "Default")
        if target_bg == bg_folder:
            target_bg = "Default"
        if target_ic == ic_folder:
            target_ic = "Default"
        bg_n = self._set_emus_backgrounds(target_bg) if os.path.isdir(os.path.join(BACKGROUNDS_DIR, target_bg)) else 0
        ic_n = self._set_emus_icons(target_ic) if os.path.isdir(os.path.join(ICONS_DIR, target_ic, "Emus")) else 0
        self._restore_best_backgrounds()
        self._set_mainui_theme(DEFAULT_UI_THEME)
        try:
            os.sync()
        except Exception:
            pass
        self.done_msg = (
            f"Tema '{item.get('name', item['id'])}' DESATIVADO!\n\n"
            f"O tema continua salvo no cartao para reativar depois.\n"
            f"Sistema restaurado para {DEFAULT_UI_THEME} ({bg_n} fundos / {ic_n} icones).\n"
            "Agora voce pode usar qualquer tema nativo sem conflitos!"
        )
        self.state = "DONE"
        self.status_msg = f"Desativado: {item.get('name', item['id'])}"
        print(f"[DEACTIVATE] {item['id']} -> {DEFAULT_UI_THEME} (bg={target_bg}:{bg_n}, ic={target_ic}:{ic_n})", flush=True)

    def remove_theme(self, item):
        inst = self.installed.get(item["id"])
        if not inst:
            self.state = "LIST"
            return
        bg_folder = inst.get("backgrounds_folder", "")
        prev_bg = inst.get("previous_backgrounds") or "Default"
        if bg_folder:
            if not os.path.isdir(os.path.join(BACKGROUNDS_DIR, prev_bg)) or prev_bg == bg_folder:
                prev_bg = "Default"
            if os.path.isdir(os.path.join(BACKGROUNDS_DIR, prev_bg)):
                self._set_emus_backgrounds(prev_bg)
            bg_path = os.path.join(BACKGROUNDS_DIR, bg_folder)
            if os.path.isdir(bg_path) and os.path.dirname(bg_path) == BACKGROUNDS_DIR:
                shutil.rmtree(bg_path, ignore_errors=True)
            st_sh = os.path.join(SYSTEMTOOLS_BG_DIR, f"{bg_folder}.sh")
            if os.path.isfile(st_sh):
                try:
                    os.remove(st_sh)
                except Exception:
                    pass
        ic_folder = inst.get("icons_folder", "")
        prev_ic = inst.get("previous_icons") or "Default"
        if ic_folder:
            if not os.path.isdir(os.path.join(ICONS_DIR, prev_ic, "Emus")) or prev_ic == ic_folder:
                prev_ic = "Default"
            if os.path.isdir(os.path.join(ICONS_DIR, prev_ic, "Emus")):
                self._set_emus_icons(prev_ic)
            ic_path = os.path.join(ICONS_DIR, ic_folder)
            if os.path.isdir(ic_path) and os.path.dirname(ic_path) == ICONS_DIR:
                shutil.rmtree(ic_path, ignore_errors=True)
        tpath = inst.get("path", "")
        if tpath and os.path.isdir(tpath) and os.path.dirname(tpath) == THEMES_DIR:
            # If removing the currently active MainUI theme, switch back to previous or Default
            if self._get_mainui_theme() == inst.get("folder_name"):
                fallback = prev_bg if os.path.isdir(os.path.join(THEMES_DIR, prev_bg)) else DEFAULT_UI_THEME
                self._set_mainui_theme(fallback)
                self._set_best_backgrounds(fallback) if os.path.isdir(os.path.join(THEMES_DIR, fallback, "skin", "bg.png")) else self._restore_best_backgrounds()
            shutil.rmtree(tpath, ignore_errors=True)
        self.installed = read_installed_themes()
        self.apply_filter()
        self.done_msg = (
            f"Tema '{item.get('name', item['id'])}' removido!\n\n"
            f"Fundos e icones de Jogos restaurados ({prev_bg} / {prev_ic})."
        )
        self.state = "DONE"
        self.status_msg = "Tema removido e Jogos restaurados."

    # --- Rendering helpers ---
    def draw_rect(self, x, y, w, h, color, fill=True):
        if fill:
            self.renderer.fill((int(x), int(y), int(w), int(h)), color)
        else:
            self.renderer.draw_rect((int(x), int(y), int(w), int(h)), color)

    def draw_text(self, text, x, y, font, color=C_TEXT, max_w=None, align="left"):
        text = str(text or "")
        if not text:
            return
        key = (text, id(font), color, max_w)
        tex, tw, th = self.text_cache.get(key, (None, 0, 0))
        if tex is None:
            disp = text
            surf = font.render_text(disp)
            if max_w and surf.w > max_w:
                while len(disp) > 3 and surf.w > max_w:
                    disp = disp[:-2]
                    sdl2.SDL_FreeSurface(surf)
                    surf = font.render_text(disp + "…")
            tex = sdl2.ext.Texture(self.renderer, surf)
            tw, th = surf.w, surf.h
            sdl2.SDL_FreeSurface(surf)
            sdl2.SDL_SetTextureColorMod(tex.tx, color[0], color[1], color[2])
            sdl2.SDL_SetTextureAlphaMod(tex.tx, color[3])
            if len(self.text_cache) > 512:
                self.text_cache.clear()
            self.text_cache[key] = (tex, tw, th)
        dx = int(x)
        if align == "center":
            dx = int(x - tw // 2)
        elif align == "right":
            dx = int(x - tw)
        self.renderer.copy(tex, dstrect=(dx, int(y), tw, th))

    def draw_text_wrapped(self, text, x, y, font, color=C_TEXT, max_w=520, max_lines=3, line_h=24):
        words = str(text or "").split()
        lines = []
        cur = ""
        for word in words:
            test = (cur + " " + word).strip()
            surf = font.render_text(test)
            w_px = surf.w
            sdl2.SDL_FreeSurface(surf)
            if w_px <= max_w or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = word
                if len(lines) >= max_lines - 1:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        for i, ln in enumerate(lines):
            self.draw_text(ln, x, y + i * line_h, font, color, max_w=max_w)

    def _get_preview_texture(self, item):
        tid = item["id"]
        if tid in self.preview_cache:
            return self.preview_cache[tid]

        # 1) Local bundled preview
        local_rel = item.get("local_preview")
        candidates = []
        if local_rel:
            candidates.append(os.path.join(APP_DIR, local_rel))
        candidates.append(os.path.join(PREVIEW_CACHE_DIR, f"{tid}.png"))
        candidates.append(os.path.join(PREVIEW_CACHE_DIR, f"{tid}.jpg"))

        for path in candidates:
            if path and os.path.isfile(path):
                try:
                    surf = sdlimage.IMG_Load(path.encode("utf-8"))
                    if surf:
                        tex = sdl2.ext.Texture(self.renderer, surf)
                        sdl2.SDL_FreeSurface(surf)
                        self.preview_cache[tid] = tex
                        return tex
                except Exception:
                    pass

        # 2) Background download if preview_url is present
        purl = str(item.get("preview_url") or "").strip()
        if purl and tid not in self.preview_pending:
            self.preview_pending.add(tid)

            def dl():
                try:
                    ext = ".jpg" if purl.lower().endswith((".jpg", ".jpeg")) else ".png"
                    dst = os.path.join(PREVIEW_CACHE_DIR, f"{tid}{ext}")
                    req = urllib.request.Request(purl, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(req, timeout=15, context=SSL_CTX) as resp:
                        data = resp.read()
                    with open(dst, "wb") as f:
                        f.write(data)
                except Exception as exc:
                    print(f"[PREVIEW] Falha {tid}: {exc}", flush=True)
                finally:
                    self.preview_pending.discard(tid)

            threading.Thread(target=dl, daemon=True).start()

        return None

    # --- Screens ---
    def render_topbar(self):
        self.draw_rect(0, 0, W, 74, C_TOPBAR)
        self.draw_rect(0, 73, W, 2, C_ACCENT)

        # Logo badge
        self.draw_rect(22, 14, 46, 46, C_CRIMSON)
        self.draw_rect(22, 14, 46, 46, C_ACCENT, fill=False)
        self.draw_text("TT", 45, 25, self.font_md, C_TEXT, align="center")

        self.draw_text("Temas Trimui", 82, 12, self.font_lg, C_TEXT)
        gb = free_sd_gb()
        self.draw_text(
            f"SD livre: {gb:.1f} GB  •  v{APP_VERSION}",
            82,
            43,
            self.font_sm,
            C_GREEN if gb > 1 else C_YELLOW,
        )

        # Nav pills
        nav_labels = ["Catalogo", "Baixados", "Atualizar", "Creditos"]
        bx = 730
        for i, lbl in enumerate(nav_labels):
            bw = 124
            active = (
                (i == 0 and self.tab == "CATALOG")
                or (i == 1 and self.tab == "INSTALLED")
            )
            focused = self.focus_area == "NAV" and self.nav_idx == i
            bg = C_CRIMSON if focused else (C_CARD_SEL if active else C_BADGE)
            border = C_ACCENT if focused else (C_ACCENT_BLUE if active else C_BORDER)
            self.draw_rect(bx, 18, bw, 38, bg)
            self.draw_rect(bx, 18, bw, 38, border, fill=False)
            self.draw_text(lbl, bx + bw // 2, 27, self.font_sm, C_TEXT, align="center")
            bx += bw + 12

        # Status bar under topbar
        self.draw_rect(0, 75, W, 36, (14, 17, 25, 255))
        self.draw_text(self.status_msg, 28, 84, self.font_sm, C_ACCENT, max_w=720)
        self.draw_text(
            "Desenvolvido por Rhuan Felipe  •  ig: @rhuanfelipee",
            W - 28,
            84,
            self.font_sm,
            C_MUTED,
            align="right",
        )

    def render_list(self):
        if not self.themes:
            self.draw_text(
                "Nenhum tema baixado ainda." if self.tab == "INSTALLED" else "Nenhum tema encontrado.",
                W // 2,
                300,
                self.font_lg,
                C_TEXT,
                align="center",
            )
            self.draw_text(
                "Volte para 'Catalogo' e instale o tema Assassin's Creed!",
                W // 2,
                345,
                self.font_md,
                C_MUTED,
                align="center",
            )
            self.render_footer("[A] Selecionar   [B] Sair")
            return

        card_w, card_h = 386, 258
        gap_x, gap_y = 24, 22
        start_x = (W - (self.grid_cols * card_w + (self.grid_cols - 1) * gap_x)) // 2
        start_y = 132

        for slot in range(self.visible_cards):
            item_i = self.scroll + slot
            if item_i >= len(self.themes):
                break
            item = self.themes[item_i]
            row = slot // self.grid_cols
            col = slot % self.grid_cols
            cx = start_x + col * (card_w + gap_x)
            cy = start_y + row * (card_h + gap_y)
            selected = self.focus_area == "GRID" and item_i == self.idx

            self.draw_rect(cx, cy, card_w, card_h, C_CARD_SEL if selected else C_CARD)
            self.draw_rect(cx, cy, card_w, card_h, C_ACCENT if selected else C_BORDER, fill=False)
            if selected:
                self.draw_rect(cx + 1, cy + 1, card_w - 2, card_h - 2, C_ACCENT, fill=False)

            # Preview area (16:9)
            px, py, pw, ph = cx + 10, cy + 10, card_w - 20, 168
            self.draw_rect(px, py, pw, ph, (16, 18, 24, 255))
            tex = self._get_preview_texture(item)
            if tex:
                self.renderer.copy(tex, dstrect=(px, py, pw, ph))
            else:
                self.draw_text("SEM PREVIEW", px + pw // 2, py + ph // 2 - 10, self.font_sm, C_MUTED, align="center")

            # Status pill overlay
            st = self.get_theme_status(item)
            if st == "UPDATE":
                pill_bg, pill_txt = C_YELLOW, "ATUALIZAR"
                pill_fg = (12, 15, 22, 255)
            elif st == "INSTALLED" and self.is_theme_active(item):
                pill_bg, pill_txt = C_GREEN, "ATIVO"
                pill_fg = (12, 15, 22, 255)
            elif st == "INSTALLED":
                pill_bg, pill_txt = C_GREEN_DARK, "BAIXADO"
                pill_fg = C_GREEN
            elif st == "LOCAL":
                pill_bg, pill_txt = C_CRIMSON, "BAIXAR"
                pill_fg = C_TEXT
            else:
                pill_bg, pill_txt = C_ACCENT_BLUE, "NOVO"
                pill_fg = C_TEXT
            self.draw_rect(px + pw - 106, py + 8, 98, 26, pill_bg)
            self.draw_text(pill_txt, px + pw - 57, py + 12, self.font_sm, pill_fg, align="center")

            # Text info
            self.draw_text(item.get("name", item["id"]), cx + 14, cy + 188, self.font_md, C_TEXT, max_w=card_w - 28)
            ver = item.get("version", "1.0.0")
            sz = item.get("size_mb", 0)
            author = item.get("author", "Rhuan Felipe")
            self.draw_text(
                f"v{ver}  •  {sz:.2f} MB  •  {author}",
                cx + 14,
                cy + 220,
                self.font_sm,
                C_MUTED,
                max_w=card_w - 28,
            )

        self.render_footer("Cima: Menu   •   [A] Abrir tema   •   [X] Atualizar catalogo   •   [SELECT] Creditos   •   [B] Sair")

    def render_detail(self):
        if not self.themes:
            self.state = "LIST"
            return
        item = self.themes[self.idx]
        st = self.get_theme_status(item)
        inst = self.installed.get(item["id"])

        # Dim background
        self.draw_rect(60, 128, W - 120, 520, C_PANEL)
        self.draw_rect(60, 128, W - 120, 520, C_ACCENT, fill=False)

        # Preview left
        px, py, pw, ph = 94, 162, 512, 288
        self.draw_rect(px, py, pw, ph, (10, 12, 16, 255))
        tex = self._get_preview_texture(item)
        if tex:
            self.renderer.copy(tex, dstrect=(px, py, pw, ph))
        self.draw_rect(px, py, pw, ph, C_BORDER, fill=False)

        # Details right
        rx = 640
        self.draw_text(item.get("name", item["id"]), rx, 162, self.font_xl, C_TEXT, max_w=540)
        self.draw_text(f"Autor: {item.get('author', 'Rhuan Felipe')}", rx, 206, self.font_md, C_ACCENT)
        src_label = "Embutido no app (offline)" if item.get("_source") == "local" and not item.get("download_url") else "Repositorio GitHub"
        self.draw_text(
            f"Versao: v{item.get('version', '1.0.0')}   •   Tamanho: {item.get('size_mb', 0):.2f} MB",
            rx,
            240,
            self.font_sm,
            C_MUTED,
        )
        self.draw_text(f"Origem: {src_label}", rx, 266, self.font_sm, C_MUTED)
        if inst:
            self.draw_text(
                f"Instalado: v{inst.get('version', '?')} em Themes/{inst.get('folder_name', '')}",
                rx,
                292,
                self.font_sm,
                C_GREEN,
                max_w=540,
            )

        self.draw_text_wrapped(
            item.get("description", "Tema personalizado para Trimui Smart Pro."),
            rx,
            334,
            self.font_md,
            C_TEXT,
            max_w=540,
            max_lines=4,
            line_h=26,
        )

        notes = item.get("notes")
        if notes:
            self.draw_text_wrapped(
                f"Novidades: {notes}",
                rx,
                448,
                self.font_sm,
                C_YELLOW,
                max_w=540,
                max_lines=2,
                line_h=22,
            )

        # Action buttons at bottom of modal
        by = 540
        if st == "UPDATE":
            self.draw_rect(94, by, 320, 56, C_YELLOW)
            self.draw_text("[A] Atualizar agora", 254, by + 17, self.font_md, (12, 15, 22, 255), align="center")
            self.draw_rect(438, by, 260, 56, C_BADGE)
            self.draw_text("[B] Agora nao", 568, by + 17, self.font_md, C_TEXT, align="center")
        elif st == "INSTALLED":
            is_active = self.is_theme_active(item)
            a_bg = C_CRIMSON if is_active else C_GREEN
            a_fg = C_TEXT if is_active else (12, 15, 22, 255)
            a_border = C_YELLOW if is_active else C_GREEN
            a_lbl = "[A] Desativar tema" if is_active else "[A] Ativar tema"
            self.draw_rect(94, by, 260, 56, a_bg)
            self.draw_rect(94, by, 260, 56, a_border, fill=False)
            self.draw_text(a_lbl, 224, by + 17, self.font_md, a_fg, align="center")
            self.draw_rect(374, by, 220, 56, C_BADGE)
            self.draw_rect(374, by, 220, 56, C_ACCENT, fill=False)
            self.draw_text("[X] Reinstalar", 484, by + 17, self.font_md, C_ACCENT, align="center")
            self.draw_rect(614, by, 210, 56, C_CRIMSON)
            self.draw_text("[Y] Remover", 719, by + 17, self.font_md, C_TEXT, align="center")
            self.draw_rect(844, by, 180, 56, C_BADGE)
            self.draw_text("[B] Voltar", 934, by + 17, self.font_md, C_TEXT, align="center")
        else:
            self.draw_rect(94, by, 340, 56, C_CRIMSON)
            self.draw_rect(94, by, 340, 56, C_ACCENT, fill=False)
            self.draw_text("[A] Baixar tema", 264, by + 17, self.font_md, C_TEXT, align="center")
            self.draw_rect(458, by, 220, 56, C_BADGE)
            self.draw_text("[B] Voltar", 568, by + 17, self.font_md, C_TEXT, align="center")

        self.render_footer("Apos baixar, o tema aparece em Configuracoes -> Temas para voce escolher.")

    def render_progress(self):
        self.draw_rect(220, 210, W - 440, 280, C_PANEL)
        self.draw_rect(220, 210, W - 440, 280, C_ACCENT, fill=False)
        self.draw_text("Instalando tema", W // 2, 245, self.font_xl, C_ACCENT, align="center")
        self.draw_text(self.progress_title, W // 2, 292, self.font_lg, C_TEXT, align="center", max_w=760)
        self.draw_text(self.progress_step, W // 2, 336, self.font_md, C_MUTED, align="center", max_w=760)

        bar_x, bar_y, bar_w, bar_h = 280, 392, W - 560, 28
        self.draw_rect(bar_x, bar_y, bar_w, bar_h, (32, 38, 52, 255))
        fill_w = int(bar_w * max(0.0, min(1.0, self.progress_pct)))
        if fill_w > 0:
            self.draw_rect(bar_x, bar_y, fill_w, bar_h, C_CRIMSON)
        self.draw_rect(bar_x, bar_y, bar_w, bar_h, C_ACCENT, fill=False)
        self.draw_text(f"{int(self.progress_pct * 100)}%", W // 2, 434, self.font_md, C_TEXT, align="center")

    def render_message_modal(self, title, body, title_color, footer_hint):
        self.draw_rect(200, 195, W - 400, 320, C_PANEL)
        self.draw_rect(200, 195, W - 400, 320, title_color, fill=False)
        self.draw_text(title, W // 2, 232, self.font_xl, title_color, align="center")
        y = 294
        for line in str(body or "").split("\n"):
            if line.strip():
                self.draw_text(line.strip(), W // 2, y, self.font_md, C_TEXT, align="center", max_w=780)
            y += 30
        self.render_footer(footer_hint)

    def render_credits(self):
        self.draw_rect(180, 155, W - 360, 420, C_PANEL)
        self.draw_rect(180, 155, W - 360, 420, C_ACCENT, fill=False)
        self.draw_text("Creditos", W // 2, 190, self.font_xl, C_ACCENT, align="center")
        self.draw_text("Temas Trimui", W // 2, 245, self.font_lg, C_TEXT, align="center")
        self.draw_text(
            "Desenvolvido por Rhuan Felipe",
            W // 2,
            290,
            self.font_lg,
            C_GREEN,
            align="center",
        )
        self.draw_text("Instagram: @rhuanfelipee", W // 2, 330, self.font_md, C_ACCENT, align="center")
        self.draw_text(
            "Mesma base de creditos e padrao visual do app Baixar Port.",
            W // 2,
            378,
            self.font_md,
            C_MUTED,
            align="center",
        )
        self.draw_text(
            "Tema inicial de teste: Assassin's Creed - Irmandade",
            W // 2,
            414,
            self.font_md,
            C_TEXT,
            align="center",
        )
        self.draw_text(
            f"Versao do app: {APP_VERSION}",
            W // 2,
            462,
            self.font_sm,
            C_MUTED,
            align="center",
        )
        self.draw_text(
            "Pressione [A] ou [B] para voltar",
            W // 2,
            518,
            self.font_sm,
            C_YELLOW,
            align="center",
        )

    def render_footer(self, text):
        self.draw_rect(0, H - 46, W, 46, C_TOPBAR)
        self.draw_rect(0, H - 46, W, 1, C_BORDER)
        self.draw_text(text, W // 2, H - 31, self.font_sm, C_MUTED, align="center", max_w=W - 40)

    def render(self):
        self.renderer.clear(C_BG)
        self.render_topbar()
        if self.state == "LIST":
            self.render_list()
        elif self.state == "DETAIL":
            self.render_detail()
        elif self.state == "PROGRESS":
            self.render_progress()
        elif self.state == "DONE":
            self.render_message_modal("Concluido", self.done_msg, C_GREEN, "[A] ou [B] Continuar")
        elif self.state == "ERROR":
            self.render_message_modal("Erro", self.error_msg, C_RED, "[A] ou [B] Voltar")
        elif self.state == "CREDITS":
            self.render_credits()
        elif self.state == "CONFIRM_REMOVE":
            item = self.themes[self.idx] if self.themes else {"name": "?"}
            self.render_message_modal(
                "Remover tema?",
                f"Deseja apagar '{item.get('name')}' de /mnt/SDCARD/Themes?",
                C_YELLOW,
                "[A] Sim, remover   •   [B] Cancelar",
            )
        self.renderer.present()

    # --- Input ---
    def handle_action(self, act):
        print(f"[INPUT] state={self.state} focus={self.focus_area} act={act} idx={self.idx}", flush=True)
        if self.state == "PROGRESS":
            return

        if self.state in ("DONE", "ERROR", "CREDITS"):
            if act in ("A", "B", "START", "SELECT"):
                self.state = "LIST"
            return

        if self.state == "CONFIRM_REMOVE":
            if act == "A" and self.themes:
                self.remove_theme(self.themes[self.idx])
            elif act == "B":
                self.state = "DETAIL"
            return

        if self.state == "DETAIL":
            if act == "B":
                self.state = "LIST"
            elif act == "A" and self.themes:
                cur = self.themes[self.idx]
                if self.get_theme_status(cur) == "INSTALLED":
                    if self.is_theme_active(cur):
                        self.deactivate_theme(cur)
                    else:
                        self.activate_theme(cur)
                else:
                    self.start_install(cur)
            elif act == "X" and self.themes and self.get_theme_status(self.themes[self.idx]) == "INSTALLED":
                self.start_install(self.themes[self.idx])
            elif act == "Y" and self.themes and self.themes[self.idx]["id"] in self.installed:
                self.state = "CONFIRM_REMOVE"
            return

        # LIST state
        if act == "SELECT":
            self.state = "CREDITS"
            return
        if act == "X":
            self.reload_catalog(fetch_remote=bool(self.remote_url))
            return

        if self.focus_area == "NAV":
            if act == "LEFT":
                self.nav_idx = max(0, self.nav_idx - 1)
            elif act == "RIGHT":
                self.nav_idx = min(3, self.nav_idx + 1)
            elif act == "DOWN":
                if self.themes:
                    self.focus_area = "GRID"
            elif act == "B":
                self.running = False
            elif act == "A":
                if self.nav_idx == 0:
                    self.tab = "CATALOG"
                    self.apply_filter()
                    self.focus_area = "GRID"
                elif self.nav_idx == 1:
                    self.tab = "INSTALLED"
                    self.apply_filter()
                    self.focus_area = "GRID"
                elif self.nav_idx == 2:
                    self.reload_catalog(fetch_remote=bool(self.remote_url))
                elif self.nav_idx == 3:
                    self.state = "CREDITS"
            return

        # GRID focus
        if act == "B":
            self.running = False
        elif act == "LEFT":
            if self.idx > 0:
                self.idx -= 1
                self._clamp_scroll()
        elif act == "RIGHT":
            if self.idx + 1 < len(self.themes):
                self.idx += 1
                self._clamp_scroll()
        elif act == "UP":
            if self.idx >= self.grid_cols:
                self.idx -= self.grid_cols
                self._clamp_scroll()
            else:
                self.focus_area = "NAV"
        elif act == "DOWN":
            if self.idx + self.grid_cols < len(self.themes):
                self.idx += self.grid_cols
                self._clamp_scroll()
        elif act == "L1":
            self.idx = max(0, self.idx - self.visible_cards)
            self._clamp_scroll()
        elif act == "R1":
            if self.themes:
                self.idx = min(len(self.themes) - 1, self.idx + self.visible_cards)
                self._clamp_scroll()
        elif act == "A" and self.themes:
            self.state = "DETAIL"

    def run(self):
        print(f"[INIT] Temas Trimui v{APP_VERSION} themes_dir={THEMES_DIR} themes={len(self.all_themes)}", flush=True)
        try:
            while self.running:
                for ev in sdl2.ext.get_events():
                    if ev.type == sdl2.SDL_QUIT:
                        self.running = False
                for act in self.evdev.poll():
                    self.handle_action(act)
                self.render()
                sdl2.SDL_Delay(33)
        finally:
            self.evdev.close()
            # Release SDL2 textures before exiting to prevent GC segfault on Trimui
            try:
                self.text_cache.clear()
                self.preview_cache.clear()
            except Exception:
                pass
            print("[EXIT] Saindo limpo.", flush=True)
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)


if __name__ == "__main__":
    app = TemasTrimuiApp()
    app.run()
