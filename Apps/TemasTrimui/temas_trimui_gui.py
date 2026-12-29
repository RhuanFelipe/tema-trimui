#!/usr/bin/env python3
"""
Zordon Temas — Loja e gerenciador de temas para Trimui Smart Pro.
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

APP_VERSION = "1.1.5"
SD_ROOT = "/mnt/SDCARD"
APP_DIR = os.path.join(SD_ROOT, "Apps", "TemasTrimui")
UI_ASSETS_DIR = os.path.join(APP_DIR, "ui_assets")
PREFS_PATH = os.path.join(APP_DIR, "ui_prefs.json")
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
DOWNLOAD_COUNTS_PATH = os.path.join(APP_DIR, "download_counts.json")
SEEN_THEMES_PATH = os.path.join(APP_DIR, "seen_themes.json")
GITHUB_RELEASES_API = "https://api.github.com/repos/RhuanFelipe/tema-trimui/releases?per_page=10"
META_FILENAME = ".temas_trimui_meta.json"
ORIG_EMUS_PATH = os.path.join(APP_DIR, "orig_emus_defaults.json")

FONT_PATH = os.path.join(SD_ROOT, "System", "resources", "DejaVuSans.ttf")
if not os.path.isfile(FONT_PATH):
    FONT_PATH = os.path.join(
        SD_ROOT, "Apps", "PortMaster", "PortMaster", "pylibs", "resources", "DejaVuSans.ttf"
    )

USER_AGENT = "ZordonTemas/1.0 (Linux aarch64)"
W, H = 1280, 720
WHITE = (255, 255, 255, 255)

UI_THEMES = {
    "dark": {
        "bg": (10, 7, 24, 255),
        "topbar": (15, 11, 34, 232),
        "topbar_line": (64, 48, 122, 255),
        "pill_bg": (26, 22, 54, 235),
        "pill_border": (70, 58, 120, 255),
        "pill_focus_border": (216, 180, 254, 255),
        "card": (20, 17, 43, 255),
        "card_sel": (26, 21, 56, 255),
        "card_border": (54, 45, 96, 255),
        "card_divider": (50, 42, 90, 255),
        "btn_sec": (31, 27, 62, 255),
        "btn_sec_border": (78, 66, 132, 255),
        "btn_sec_focus": (216, 180, 254, 255),
        "btn_custom": (40, 30, 82, 255),
        "btn_custom_border": (139, 92, 246, 255),
        "modal": (18, 15, 40, 250),
        "modal_border": (139, 92, 246, 255),
        "modal_dim": (6, 4, 16, 175),
        "dropdown": (22, 18, 48, 250),
        "dropdown_item": (32, 27, 66, 255),
        "dropdown_item_active": (48, 36, 96, 255),
        "footer": (14, 11, 32, 238),
        "footer_border": (56, 46, 102, 255),
        "text": (248, 250, 252, 255),
        "muted": (166, 160, 198, 255),
        "accent": (168, 85, 247, 255),
        "accent_bright": (216, 180, 254, 255),
        "green": (34, 197, 94, 255),
        "yellow": (250, 204, 21, 255),
        "red": (248, 113, 113, 255),
        "crimson": (225, 29, 72, 255),
        "blue": (59, 130, 246, 255),
        "dot_inactive": (78, 70, 122, 255),
        "track": (36, 30, 72, 255),
    },
    "light": {
        "bg": (244, 243, 252, 255),
        "topbar": (252, 251, 255, 242),
        "topbar_line": (218, 211, 242, 255),
        "pill_bg": (241, 239, 250, 255),
        "pill_border": (208, 200, 236, 255),
        "pill_focus_border": (124, 58, 237, 255),
        "card": (255, 255, 255, 255),
        "card_sel": (250, 247, 255, 255),
        "card_border": (216, 209, 240, 255),
        "card_divider": (231, 226, 246, 255),
        "btn_sec": (241, 239, 250, 255),
        "btn_sec_border": (204, 196, 234, 255),
        "btn_sec_focus": (124, 58, 237, 255),
        "btn_custom": (238, 232, 254, 255),
        "btn_custom_border": (124, 58, 237, 255),
        "modal": (255, 255, 255, 252),
        "modal_border": (124, 58, 237, 255),
        "modal_dim": (20, 14, 46, 115),
        "dropdown": (255, 255, 255, 252),
        "dropdown_item": (244, 242, 252, 255),
        "dropdown_item_active": (234, 226, 254, 255),
        "footer": (250, 249, 254, 245),
        "footer_border": (218, 211, 242, 255),
        "text": (26, 22, 53, 255),
        "muted": (98, 92, 134, 255),
        "accent": (124, 58, 237, 255),
        "accent_bright": (109, 40, 217, 255),
        "green": (22, 163, 74, 255),
        "yellow": (217, 119, 6, 255),
        "red": (220, 38, 38, 255),
        "crimson": (225, 29, 72, 255),
        "blue": (37, 99, 235, 255),
        "dot_inactive": (203, 196, 232, 255),
        "track": (229, 224, 246, 255),
    },
}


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


def read_battery_pct():
    best = None
    for path in sorted(glob.glob("/sys/class/power_supply/*/capacity")):
        low = path.lower()
        if any(skip in low for skip in ("ac/", "usb/", "dc/")):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                val = int(f.read().strip())
            if 0 <= val <= 100:
                if "axp" in low or "bat" in low:
                    return val
                if best is None:
                    best = val
        except Exception:
            pass
    return best


def read_wifi_connected():
    for pat in ("/sys/class/net/wlan*/operstate", "/sys/class/net/wl*/operstate"):
        for path in glob.glob(pat):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    if f.read().strip().lower() == "up":
                        return True
            except Exception:
                pass
    for pat in ("/sys/class/net/wlan*/carrier", "/sys/class/net/wl*/carrier"):
        for path in glob.glob(pat):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    if f.read().strip() == "1":
                        return True
            except Exception:
                pass
    return False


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
    """Return dict theme_id -> metadata for themes installed via Zordon Temas."""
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


def fetch_release_download_counts(timeout=10):
    """Fetch total download counts per theme id from GitHub Releases assets."""
    counts = {}
    req = urllib.request.Request(GITHUB_RELEASES_API, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        releases = json.loads(resp.read().decode("utf-8"))
    if isinstance(releases, list):
        for rel in releases:
            for asset in rel.get("assets", []) or []:
                name = str(asset.get("name") or "")
                if name.endswith(".zip"):
                    tid = name[:-4]
                    counts[tid] = counts.get(tid, 0) + int(asset.get("download_count") or 0)
    return counts


def fetch_remote_catalog(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("themes"), list):
        raise ValueError("catalog.json remoto invalido")
    return data


def merge_catalogs(local_data, remote_data):
    """Merge local bundled catalog + remote GitHub catalog (remote order first so newest stays #1)."""
    by_id = {}
    remote_order = []
    if isinstance(remote_data, dict):
        for item in remote_data.get("themes", []):
            if isinstance(item, dict) and item.get("id"):
                remote_order.append(item["id"])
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
                    if not entry.get("download_url") and prev.get("local_zip"):
                        entry["local_zip"] = prev["local_zip"]
                    if not entry.get("preview_url") and prev.get("local_preview"):
                        entry["local_preview"] = prev["local_preview"]
                    by_id[tid] = entry
    ordered = []
    seen = set()
    for tid in remote_order:
        if tid in by_id and tid not in seen:
            ordered.append(by_id[tid])
            seen.add(tid)
    for tid, entry in by_id.items():
        if tid not in seen:
            ordered.append(entry)
            seen.add(tid)
    for idx, entry in enumerate(ordered):
        entry["_is_newest"] = (idx == 0)
    return ordered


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
            "Zordon Temas",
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

        self.font_xl = self._load_font("Poppins-Bold.ttf", 28)
        self.font_title = self._load_font("Poppins-Bold.ttf", 23)
        self.font_lg = self._load_font("Poppins-SemiBold.ttf", 20)
        self.font_md = self._load_font("Poppins-SemiBold.ttf", 15)
        self.font_reg = self._load_font("Poppins-Regular.ttf", 14)
        self.font_sm = self._load_font("Poppins-Medium.ttf", 13)
        self.font_xs = self._load_font("Poppins-Regular.ttf", 11)

        self.text_cache = {}
        self.preview_cache = {}
        self.asset_cache = {}
        self._rrect_insets_cache = {}
        self.preview_pending = set()
        self.evdev = EvdevInput()

        prefs = load_json_file(PREFS_PATH, {}) or {}
        mode = str(prefs.get("appearance") or "light").lower()
        self.appearance = mode if mode in UI_THEMES else "light"
        self.appearance_cursor = 0 if self.appearance == "dark" else 1

        self.all_themes = []
        self.themes = []
        self.installed = {}
        self.idx = 0
        self.scroll = 0
        self.grid_cols = 3
        self.grid_rows = 1
        self.visible_cards = self.grid_cols * self.grid_rows

        self.focus_area = "GRID"  # GRID or NAV
        self.card_btn = None  # None, "VIEW", or "PRIMARY"
        self.nav_idx = 0  # 0: Catalogo, 1: Baixados, 2: Atualizar, 3: Creditos, 4: Aparencia
        self.tab = "CATALOG"  # CATALOG or INSTALLED
        self.state = "LIST"  # LIST, APPEARANCE_MENU, DETAIL, PROGRESS, DONE, ERROR, CREDITS, CONFIRM_REMOVE

        self.sd_free_gb = 0.0
        self.battery_pct = None
        self.wifi_ok = False
        self.clock_str = time.strftime("%H:%M")
        self._last_sys_poll = 0.0
        self._refresh_sys_info()

        self.remote_url = load_remote_catalog_url()
        self.status_msg = "Pronto"
        self.status_until = 0.0
        self.progress_title = ""
        self.progress_step = ""
        self.progress_pct = 0.0
        self.done_msg = ""
        self.error_msg = ""
        self.update_notice_msg = ""
        self.new_theme_item = None
        self.update_notice_item = None
        self.new_theme_notice_msg = ""
        self.pending_app_update = None
        self._startup_update_checked = False
        seen_data = load_json_file(SEEN_THEMES_PATH, {}) or {}
        self.seen_theme_ids = set(seen_data.get("seen_ids", []) if isinstance(seen_data, dict) else [])
        self.download_counts = load_json_file(DOWNLOAD_COUNTS_PATH, {}) or {}
        if not isinstance(self.download_counts, dict):
            self.download_counts = {}
        self.lock = threading.Lock()
        self.running = True
        self.busy = False

        os.makedirs(PREVIEW_CACHE_DIR, exist_ok=True)
        os.makedirs(THEMES_DIR, exist_ok=True)
        self.reload_catalog(fetch_remote=bool(self.remote_url))

    def _load_font(self, name, size):
        cand = os.path.join(UI_ASSETS_DIR, "fonts", name)
        path = cand if os.path.isfile(cand) else FONT_PATH
        return sdl2.ext.FontTTF(path, size, WHITE)

    @property
    def pal(self):
        return UI_THEMES[self.appearance]

    def _set_status(self, msg, duration=5.0):
        self.status_msg = str(msg or "")
        self.status_until = time.time() + duration

    def _refresh_sys_info(self):
        now = time.time()
        if now - self._last_sys_poll < 3.0:
            return
        self._last_sys_poll = now
        self.sd_free_gb = free_sd_gb()
        self.battery_pct = read_battery_pct()
        self.wifi_ok = read_wifi_connected()
        self.clock_str = time.strftime("%H:%M")

    def _save_appearance(self, mode):
        self.appearance = mode if mode in UI_THEMES else "light"
        self.appearance_cursor = 0 if self.appearance == "dark" else 1
        try:
            save_json_file(PREFS_PATH, {"appearance": self.appearance})
        except Exception as exc:
            print(f"[PREFS] Erro ao salvar: {exc}", flush=True)

    # --- Catalog & Theme Operations ---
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
        self.card_btn = None
        self._clamp_scroll()

    def _clamp_scroll(self):
        if not self.themes:
            self.scroll = 0
            return
        page = self.idx // self.visible_cards
        self.scroll = page * self.visible_cards

    def _mark_new_themes_seen(self):
        for t in self.all_themes:
            if t.get("id"):
                self.seen_theme_ids.add(t["id"])
        save_json_file(SEEN_THEMES_PATH, {"seen_ids": sorted(self.seen_theme_ids)})

    def _check_startup_updates(self):
        if self._startup_update_checked:
            return
        self._startup_update_checked = True

        # 0. Check for app self-update first
        if self.pending_app_update and self.state == "LIST":
            self.state = "APP_UPDATE_NOTICE"
            return

        # 1. Check for brand-new unseen themes first (shown only ONCE per theme id)
        unseen_new = [
            t for t in self.all_themes
            if t.get("id") and t["id"] not in self.seen_theme_ids and t["id"] not in self.installed
        ]
        if unseen_new:
            newest = unseen_new[0]
            self.new_theme_item = newest
            name = newest.get("name", newest["id"])
            ver = newest.get("version", "1.0.0")
            sz = newest.get("size_mb", 0)
            desc = str(newest.get("description") or "Novo tema disponível no catálogo!").strip()
            if len(desc) > 130:
                desc = desc[:127].rstrip() + "..."
            self.new_theme_notice_msg = (
                f"{name} (v{ver} • {sz:.2f} MB)\n\n"
                f"{desc}\n\n"
                "Pressione [A] para ver Detalhes ou [B] para fechar."
            )
            if self.state == "LIST":
                self.state = "NEW_THEME_NOTICE"
            return

        # 2. Only notify theme update on startup if the CURRENTLY ACTIVE theme has an update
        updatable = [
            t
            for t in self.all_themes
            if self.get_theme_status(t) == "UPDATE" and self.is_theme_active(t)
        ]
        if not updatable:
            return
        self.update_notice_item = updatable[0]
        t_name = self.update_notice_item.get("name", self.update_notice_item["id"])
        self.update_notice_msg = (
            f"O tema '{t_name}'\n"
            "tem uma atualização disponível!\n\n"
            "Pressione [A] para ver Detalhes ou [B] para fechar."
        )
        if self.state == "LIST":
            self.state = "UPDATE_NOTICE"

    def reload_catalog(self, fetch_remote=False):
        self.installed = read_installed_themes()
        local_data = load_json_file(LOCAL_CATALOG_PATH, {"themes": []})
        cache_data = load_json_file(CACHE_CATALOG_PATH, {"themes": []})
        self.all_themes = merge_catalogs(local_data, cache_data)
        self.apply_filter()
        if not fetch_remote:
            if not self.remote_url:
                self._set_status("Modo offline (catalogo local carregado)", 4.0)
            else:
                self._set_status(f"{len(self.all_themes)} tema(s) disponiveis", 4.0)
            self._check_startup_updates()
            return

        if self.busy:
            return
        self.busy = True
        self._set_status("Atualizando catalogo do GitHub...", 8.0)

        def worker():
            try:
                remote_data = fetch_remote_catalog(self.remote_url)
                save_json_file(CACHE_CATALOG_PATH, remote_data)
                rel_counts = None
                try:
                    rel_counts = fetch_release_download_counts()
                except Exception:
                    rel_counts = None
                with self.lock:
                    self.installed = read_installed_themes()
                    self.all_themes = merge_catalogs(local_data, remote_data)
                    r_app_ver = str(remote_data.get("latest_app_version") or "").strip()
                    r_app_url = str(remote_data.get("app_download_url") or "").strip()
                    r_app_sha = str(remote_data.get("app_sha256") or "").strip().lower()
                    if r_app_url and parse_version(r_app_ver) > parse_version(APP_VERSION):
                        self.pending_app_update = {"version": r_app_ver, "url": r_app_url, "sha256": r_app_sha}
                        if self.state == "LIST":
                            self.state = "APP_UPDATE_NOTICE"
                    for t in self.all_themes:
                        tid = t["id"]
                        cat_dl = int(t.get("downloads") or 0)
                        if rel_counts is not None:
                            self.download_counts[tid] = cat_dl + int(rel_counts.get(tid, 0))
                        else:
                            loc_dl = int(self.download_counts.get(tid, 0))
                            self.download_counts[tid] = max(cat_dl, loc_dl)
                    save_json_file(DOWNLOAD_COUNTS_PATH, self.download_counts)
                    self.apply_filter()
                    self._set_status(f"Catalogo atualizado: {len(self.all_themes)} tema(s)", 4.5)
                    self._check_startup_updates()
            except Exception as exc:
                with self.lock:
                    self._set_status(f"Offline/erro GitHub: {str(exc)[:48]}", 5.0)
                    self._check_startup_updates()
            finally:
                self.busy = False

        threading.Thread(target=worker, daemon=True).start()

    def start_app_update(self):
        if self.busy or not self.pending_app_update:
            return
        self.busy = True
        info = dict(self.pending_app_update)
        self.state = "PROGRESS"
        self.progress_title = f"Zordon Temas v{info['version']}"
        self.progress_step = "Baixando atualização do aplicativo..."
        self.progress_pct = 0.15

        def worker():
            try:
                os.makedirs(TMP_DIR, exist_ok=True)
                zip_path = os.path.join(TMP_DIR, "app_update.zip")
                req = urllib.request.Request(info["url"], headers={"User-Agent": USER_AGENT})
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
                                    self.progress_pct = 0.15 + 0.55 * (done / total)
                if info.get("sha256"):
                    with self.lock:
                        self.progress_step = "Verificando integridade (SHA-256)..."
                        self.progress_pct = 0.75
                    if sha256_file(zip_path) != info["sha256"]:
                        raise ValueError("Pacote do app corrompido (SHA-256 divergente).")
                with self.lock:
                    self.progress_step = "Aplicando novos arquivos do app..."
                    self.progress_pct = 0.88
                with zipfile.ZipFile(zip_path, "r") as zf:
                    for member in zf.namelist():
                        if member.endswith("/") or ".." in member:
                            continue
                        rel = member.lstrip("/")
                        if rel.startswith("Apps/TemasTrimui/"):
                            rel = rel[len("Apps/TemasTrimui/"):]
                        if not rel:
                            continue
                        dst = os.path.join(APP_DIR, rel)
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        with zf.open(member) as src_f, open(dst, "wb") as dst_f:
                            shutil.copyfileobj(src_f, dst_f)
                with self.lock:
                    self.pending_app_update = None
                    self.done_msg = (
                        f"Zordon Temas atualizado para v{info['version']}!\n\n"
                        "Feche e abra o aplicativo novamente para usar a nova versão."
                    )
                    self.state = "DONE"
            except Exception as exc:
                with self.lock:
                    self.error_msg = f"Falha ao atualizar app:\n{str(exc)[:110]}"
                    self.state = "ERROR"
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
                expected_sha = str(item.get("sha256") or "").strip().lower()
                use_local_first = bool(
                    local_zip and os.path.isfile(local_zip) and (
                        not dl_url or not expected_sha or sha256_file(local_zip) == expected_sha
                    )
                )
                if use_local_first:
                    zip_path = local_zip
                    with self.lock:
                        self.progress_step = "Usando tema embutido no app..."
                        self.progress_pct = 0.35
                elif dl_url:
                    zip_path = os.path.join(TMP_DIR, f"{item['id']}.zip")
                    try:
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
                    except Exception as dl_err:
                        if local_zip and os.path.isfile(local_zip):
                            print(f"[FALLBACK] Download falhou ({dl_err}); usando local: {local_zip}", flush=True)
                            zip_path = local_zip
                            with self.lock:
                                self.progress_step = "Usando tema embutido no app..."
                                self.progress_pct = 0.35
                        else:
                            raise
                elif local_zip and os.path.isfile(local_zip):
                    zip_path = local_zip
                    with self.lock:
                        self.progress_step = "Usando tema embutido no app..."
                        self.progress_pct = 0.35
                else:
                    raise FileNotFoundError("Pacote do tema nao encontrado.")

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

                entries = [e for e in os.listdir(tmp_extract) if not e.startswith("__MACOSX")]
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
                    self._set_status("Tema e backgrounds baixados!", 5.0)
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

    def _record_orig_emus_defaults(self, entries):
        if not entries:
            return
        orig_map = load_json_file(ORIG_EMUS_PATH, {})
        if not isinstance(orig_map, dict):
            orig_map = {}
        changed = False
        for name, cfg in entries:
            if not isinstance(cfg, dict):
                continue
            rec = orig_map.get(name)
            if not isinstance(rec, dict):
                rec = {}
            entry_changed = False
            if "icon" not in rec:
                ic = cfg.get("icon")
                if ic is None:
                    rec["icon"] = None
                    entry_changed = True
                elif isinstance(ic, str) and ic.strip():
                    if "/Icons/" not in ic or "/Icons/Default/" in ic:
                        rec["icon"] = ic
                        entry_changed = True
            if "background" not in rec:
                bg = cfg.get("background")
                if bg is None:
                    rec["background"] = None
                    entry_changed = True
                elif isinstance(bg, str) and bg.strip():
                    if "/Backgrounds/" not in bg or "/Backgrounds/Default/" in bg:
                        rec["background"] = bg
                        entry_changed = True
            if entry_changed:
                orig_map[name] = rec
                changed = True
        if changed:
            save_json_file(ORIG_EMUS_PATH, orig_map)

    def _is_valid_emu_asset(self, name, val):
        if not isinstance(val, str) or not val.strip():
            return False
        path = val if val.startswith("/") else os.path.join(EMUS_DIR, name, val)
        return os.path.isfile(path)

    def _find_default_emu_icon(self, name, orig_map=None, default_pngs=None):
        if isinstance(orig_map, dict) and name in orig_map and isinstance(orig_map[name], dict) and "icon" in orig_map[name]:
            orig_ic = orig_map[name]["icon"]
            if orig_ic is None:
                return None
            if self._is_valid_emu_asset(name, orig_ic):
                return orig_ic
        if default_pngs is None:
            default_ic_dir = os.path.join(ICONS_DIR, "Default", "Emus")
            default_pngs = {}
            if os.path.isdir(default_ic_dir):
                for fn in os.listdir(default_ic_dir):
                    if fn.lower().endswith(".png"):
                        default_pngs[fn.lower()] = fn
        real_fn = default_pngs.get(f"{name}.png".lower())
        if real_fn:
            return f"/mnt/SDCARD/Icons/Default/Emus/{real_fn}"
        emu_dir = os.path.join(EMUS_DIR, name)
        if os.path.isdir(emu_dir):
            local_files = {fn.lower(): fn for fn in os.listdir(emu_dir) if fn.lower().endswith(".png")}
            for cand_low in ("icon.png", f"ic-{name.lower()}.png", f"{name.lower()}.png"):
                if cand_low in local_files:
                    return f"/mnt/SDCARD/Emus/{name}/{local_files[cand_low]}"
        return None

    def _find_default_emu_bg(self, name, orig_map=None, default_pngs=None):
        if isinstance(orig_map, dict) and name in orig_map and isinstance(orig_map[name], dict) and "background" in orig_map[name]:
            orig_bg = orig_map[name]["background"]
            if orig_bg is None:
                return None
            if self._is_valid_emu_asset(name, orig_bg):
                return orig_bg
        if default_pngs is None:
            default_bg_dir = os.path.join(BACKGROUNDS_DIR, "Default")
            default_pngs = {}
            if os.path.isdir(default_bg_dir):
                for fn in os.listdir(default_bg_dir):
                    if fn.lower().endswith(".png"):
                        default_pngs[fn.lower()] = fn
        real_fn = default_pngs.get(f"{name}.png".lower())
        if real_fn:
            return f"/mnt/SDCARD/Backgrounds/Default/{real_fn}"
        emu_dir = os.path.join(EMUS_DIR, name)
        if os.path.isdir(emu_dir):
            local_files = {fn.lower(): fn for fn in os.listdir(emu_dir) if fn.lower().endswith(".png")}
            for cand_low in ("bg.png", "background.png"):
                if cand_low in local_files:
                    return f"/mnt/SDCARD/Emus/{name}/{local_files[cand_low]}"
        return None

    def _restore_default_emus_icons(self, only_if_prefix=None):
        if not os.path.isdir(EMUS_DIR):
            return 0
        orig_map = load_json_file(ORIG_EMUS_PATH, {})
        default_ic_dir = os.path.join(ICONS_DIR, "Default", "Emus")
        default_pngs = {}
        if os.path.isdir(default_ic_dir):
            for fn in os.listdir(default_ic_dir):
                if fn.lower().endswith(".png"):
                    default_pngs[fn.lower()] = fn
        count = 0
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            if not os.path.isfile(cfg_path):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if not isinstance(cfg, dict):
                    continue
                cur_ic = str(cfg.get("icon") or "")
                if only_if_prefix and not cur_ic.startswith(only_if_prefix):
                    continue
                default_ic = self._find_default_emu_icon(name, orig_map, default_pngs)
                if default_ic is not None:
                    if cfg.get("icon") != default_ic:
                        cfg["icon"] = default_ic
                        save_json_file(cfg_path, cfg)
                    count += 1
                elif (only_if_prefix and cur_ic.startswith(only_if_prefix)) or ("/Icons/" in cur_ic and "/Icons/Default/" not in cur_ic):
                    cfg.pop("icon", None)
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[ICONS RESTORE] WARN {name}: {exc}", flush=True)
        if not only_if_prefix:
            try:
                cm = load_json_file(CROSSMIX_CFG_PATH, {})
                if not isinstance(cm, dict):
                    cm = {}
                cm["ICONS"] = "Default"
                save_json_file(CROSSMIX_CFG_PATH, cm)
            except Exception:
                pass
        print(f"[ICONS RESTORE] Default -> {count} sistemas", flush=True)
        return count

    def _restore_default_emus_backgrounds(self, only_if_prefix=None):
        if not os.path.isdir(EMUS_DIR):
            return 0
        orig_map = load_json_file(ORIG_EMUS_PATH, {})
        default_bg_dir = os.path.join(BACKGROUNDS_DIR, "Default")
        default_pngs = {}
        if os.path.isdir(default_bg_dir):
            for fn in os.listdir(default_bg_dir):
                if fn.lower().endswith(".png"):
                    default_pngs[fn.lower()] = fn
        count = 0
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            if not os.path.isfile(cfg_path):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if not isinstance(cfg, dict):
                    continue
                cur_bg = str(cfg.get("background") or "")
                if only_if_prefix and not cur_bg.startswith(only_if_prefix):
                    continue
                default_bg = self._find_default_emu_bg(name, orig_map, default_pngs)
                if default_bg is not None:
                    if cfg.get("background") != default_bg:
                        cfg["background"] = default_bg
                        save_json_file(cfg_path, cfg)
                    count += 1
                elif (only_if_prefix and cur_bg.startswith(only_if_prefix)) or ("/Backgrounds/" in cur_bg and "/Backgrounds/Default/" not in cur_bg):
                    cfg.pop("background", None)
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[BG RESTORE] WARN {name}: {exc}", flush=True)
        if not only_if_prefix:
            try:
                cm = load_json_file(CROSSMIX_CFG_PATH, {})
                if not isinstance(cm, dict):
                    cm = {}
                cm["BACKGROUNDS"] = "Default"
                save_json_file(CROSSMIX_CFG_PATH, cm)
            except Exception:
                pass
        print(f"[BG RESTORE] Default -> {count} sistemas", flush=True)
        return count

    def _set_emus_backgrounds(self, bg_folder):
        if bg_folder == "Default":
            return self._restore_default_emus_backgrounds()
        bg_dir = os.path.join(BACKGROUNDS_DIR, bg_folder)
        if not os.path.isdir(bg_dir):
            return 0
        count = 0
        orig_entries = []
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            bg_png = os.path.join(bg_dir, f"{name}.png")
            if not os.path.isfile(cfg_path) or not os.path.isfile(bg_png):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if isinstance(cfg, dict):
                    orig_entries.append((name, dict(cfg)))
                    cfg["background"] = f"/mnt/SDCARD/Backgrounds/{bg_folder}/{name}.png"
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[BG APPLY] WARN {name}: {exc}", flush=True)
        self._record_orig_emus_defaults(orig_entries)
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
        if icons_folder == "Default":
            return self._restore_default_emus_icons()
        ic_dir = os.path.join(ICONS_DIR, icons_folder, "Emus")
        if not os.path.isdir(ic_dir):
            return 0
        count = 0
        orig_entries = []
        for name in sorted(os.listdir(EMUS_DIR)):
            cfg_path = os.path.join(EMUS_DIR, name, "config.json")
            ic_png = os.path.join(ic_dir, f"{name}.png")
            if not os.path.isfile(cfg_path) or not os.path.isfile(ic_png):
                continue
            try:
                cfg = load_json_file(cfg_path, {})
                if isinstance(cfg, dict):
                    orig_entries.append((name, dict(cfg)))
                    cfg["icon"] = f"/mnt/SDCARD/Icons/{icons_folder}/Emus/{name}.png"
                    save_json_file(cfg_path, cfg)
                    count += 1
            except Exception as exc:
                print(f"[ICONS APPLY] WARN {name}: {exc}", flush=True)
        self._record_orig_emus_defaults(orig_entries)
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
        self._set_status(f"Ativo: {item.get('name', theme_folder)}", 5.0)
        print(f"[ACTIVATE] {theme_folder} (ui={ui_ok}, bg={bg_n}, icons={ic_n})", flush=True)

    def deactivate_theme(self, item):
        inst = self.installed.get(item["id"])
        if not inst:
            self.state = "LIST"
            return
        bg_folder = inst.get("backgrounds_folder") or ""
        ic_folder = inst.get("icons_folder") or ""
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
        self._set_status(f"Desativado: {item.get('name', item['id'])}", 5.0)
        print(f"[DEACTIVATE] {item['id']} -> {DEFAULT_UI_THEME} (bg={target_bg}:{bg_n}, ic={target_ic}:{ic_n})", flush=True)

    def remove_theme(self, item):
        inst = self.installed.get(item["id"])
        if not inst:
            self.state = "LIST"
            return
        was_active = self.is_theme_active(item)
        cm_cur = load_json_file(CROSSMIX_CFG_PATH, {})
        if not isinstance(cm_cur, dict):
            cm_cur = {}
        bg_folder = inst.get("backgrounds_folder", "")
        if bg_folder:
            if was_active or cm_cur.get("BACKGROUNDS") == bg_folder:
                self._restore_default_emus_backgrounds()
            else:
                self._restore_default_emus_backgrounds(
                    only_if_prefix=f"/mnt/SDCARD/Backgrounds/{bg_folder}/"
                )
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
        if ic_folder:
            if was_active or cm_cur.get("ICONS") == ic_folder:
                self._restore_default_emus_icons()
            else:
                self._restore_default_emus_icons(
                    only_if_prefix=f"/mnt/SDCARD/Icons/{ic_folder}/"
                )
            ic_path = os.path.join(ICONS_DIR, ic_folder)
            if os.path.isdir(ic_path) and os.path.dirname(ic_path) == ICONS_DIR:
                shutil.rmtree(ic_path, ignore_errors=True)
        tpath = inst.get("path", "")
        if tpath and os.path.isdir(tpath) and os.path.dirname(tpath) == THEMES_DIR:
            if self._get_mainui_theme() == inst.get("folder_name"):
                self._set_mainui_theme(DEFAULT_UI_THEME)
                self._restore_best_backgrounds()
            shutil.rmtree(tpath, ignore_errors=True)
        self.installed = read_installed_themes()
        self.apply_filter()
        self.done_msg = (
            f"Tema '{item.get('name', item['id'])}' removido!\n\n"
            "Fundos e icones padrao do Trimui Smart Pro restaurados."
        )
        self.state = "DONE"
        self._set_status("Tema removido e padrao restaurado.", 5.0)

    # --- Rendering Helpers ---
    def _get_rrect_insets(self, r):
        insets = self._rrect_insets_cache.get(r)
        if insets is None:
            insets = []
            r_sq = (r - 0.5) ** 2
            for dy in range(r):
                dist_y = r - 0.5 - dy
                dx = int(r - (max(0.0, r_sq - dist_y * dist_y) ** 0.5) + 0.5)
                insets.append(dx)
            self._rrect_insets_cache[r] = insets
        return insets

    def _fill_rounded_raw(self, x, y, w, h, r, color):
        x, y, w, h = int(x), int(y), int(w), int(h)
        if w <= 0 or h <= 0:
            return
        r = max(0, min(int(r), w // 2, h // 2))
        if r <= 1:
            self.renderer.fill((x, y, w, h), color)
            return
        insets = self._get_rrect_insets(r)
        rects = []
        for dy, dx in enumerate(insets):
            rw = w - dx * 2
            if rw > 0:
                rects.append((x + dx, y + dy, rw, 1))
                rects.append((x + dx, y + h - 1 - dy, rw, 1))
        mid_h = h - r * 2
        if mid_h > 0:
            rects.append((x, y + r, w, mid_h))
        self.renderer.fill(rects, color)

    def draw_rounded_rect(self, x, y, w, h, r, color, border_color=None, border_thickness=1):
        if border_color is not None and border_thickness > 0:
            self._fill_rounded_raw(x, y, w, h, r, border_color)
            t = int(border_thickness)
            self._fill_rounded_raw(x + t, y + t, w - t * 2, h - t * 2, max(0, r - t), color)
        else:
            self._fill_rounded_raw(x, y, w, h, r, color)

    def draw_rect(self, x, y, w, h, color, fill=True):
        if fill:
            self.renderer.fill((int(x), int(y), int(w), int(h)), color)
        else:
            self.renderer.draw_rect((int(x), int(y), int(w), int(h)), color)

    def _get_asset_tex(self, filename):
        if filename in self.asset_cache:
            return self.asset_cache[filename]
        path = os.path.join(UI_ASSETS_DIR, filename)
        if not os.path.isfile(path):
            self.asset_cache[filename] = None
            return None
        try:
            surf = sdlimage.IMG_Load(path.encode("utf-8"))
            if not surf:
                self.asset_cache[filename] = None
                return None
            tex = sdl2.ext.Texture(self.renderer, surf)
            sdl2.SDL_FreeSurface(surf)
            sdl2.SDL_SetTextureBlendMode(tex.tx, sdl2.SDL_BLENDMODE_BLEND)
            self.asset_cache[filename] = tex
            return tex
        except Exception:
            self.asset_cache[filename] = None
            return None

    def draw_asset(self, filename, x, y, w=None, h=None, color=None):
        tex = self._get_asset_tex(filename)
        if not tex:
            return False
        tw, th = tex.size
        dw = int(w) if w is not None else tw
        dh = int(h) if h is not None else th
        if color is not None:
            sdl2.SDL_SetTextureColorMod(tex.tx, color[0], color[1], color[2])
            sdl2.SDL_SetTextureAlphaMod(tex.tx, color[3])
        else:
            sdl2.SDL_SetTextureColorMod(tex.tx, 255, 255, 255)
            sdl2.SDL_SetTextureAlphaMod(tex.tx, 255)
        self.renderer.copy(tex, dstrect=(int(x), int(y), dw, dh))
        return True

    def draw_icon(self, name, x, y, size=18, color=None):
        col = color if color is not None else self.pal["text"]
        return self.draw_asset(f"ic_{name}.png", x, y, size, size, color=col)

    def _measure_text(self, text, font):
        text = str(text or "")
        if not text:
            return 0, 0
        key = (id(font), text)
        tex = self.text_cache.get(key)
        if tex is None:
            if len(self.text_cache) > 512:
                self.text_cache.clear()
            surf = font.render_text(text)
            if not surf:
                return len(text) * 8, 16
            tex = sdl2.ext.Texture(self.renderer, surf)
            sdl2.SDL_FreeSurface(surf)
            sdl2.SDL_SetTextureBlendMode(tex.tx, sdl2.SDL_BLENDMODE_BLEND)
            self.text_cache[key] = tex
        return tex.size

    def draw_text(self, text, x, y, font, color=None, max_w=None, align="left"):
        text = str(text or "")
        if not text:
            return
        col = color if color is not None else self.pal["text"]
        disp = text
        if max_w:
            tw, _ = self._measure_text(disp, font)
            if tw > max_w:
                while len(disp) > 3:
                    disp = disp[:-1]
                    tw, _ = self._measure_text(disp + "…", font)
                    if tw <= max_w:
                        break
                disp = disp + "…"
        key = (id(font), disp)
        tex = self.text_cache.get(key)
        if tex is None:
            if len(self.text_cache) > 512:
                self.text_cache.clear()
            surf = font.render_text(disp)
            if not surf:
                return
            tex = sdl2.ext.Texture(self.renderer, surf)
            sdl2.SDL_FreeSurface(surf)
            sdl2.SDL_SetTextureBlendMode(tex.tx, sdl2.SDL_BLENDMODE_BLEND)
            self.text_cache[key] = tex
        sdl2.SDL_SetTextureColorMod(tex.tx, col[0], col[1], col[2])
        sdl2.SDL_SetTextureAlphaMod(tex.tx, col[3])
        tw, th = tex.size
        dx = int(x)
        if align == "center":
            dx = int(x - tw // 2)
        elif align == "right":
            dx = int(x - tw)
        self.renderer.copy(tex, dstrect=(dx, int(y), tw, th))

    def draw_text_wrapped(self, text, x, y, font, color=None, max_w=520, max_lines=3, line_h=24):
        col = color if color is not None else self.pal["text"]
        words = str(text or "").split()
        lines = []
        cur = ""
        for word in words:
            test = (cur + " " + word).strip()
            w_px, _ = self._measure_text(test, font)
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
            self.draw_text(ln, x, y + i * line_h, font, col, max_w=max_w)

    def _get_preview_texture(self, item):
        tid = item["id"]
        if tid in self.preview_cache:
            return self.preview_cache[tid]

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
        p = self.pal
        # Topbar backdrop & bottom separator
        self.draw_rect(0, 0, W, 90, p["topbar"])
        self.draw_rect(0, 90, W, 1, p["topbar_line"])

        # App Logo + Title + SD Free + Version
        if not self.draw_asset("logo_tt.png", 28, 20, 48, 48):
            self.draw_rounded_rect(28, 20, 48, 48, 12, p["crimson"])
            self.draw_text("ZT", 52, 32, self.font_md, WHITE, align="center")

        self.draw_text("Zordon Temas", 88, 17, self.font_title, p["text"])
        self._fill_rounded_raw(90, 56, 8, 8, 4, p["green"] if self.sd_free_gb > 1 else p["yellow"])
        self.draw_text(
            f"SD Livre: {self.sd_free_gb:.1f} GB  |  v{APP_VERSION}",
            105,
            51,
            self.font_sm,
            p["muted"],
        )

        # System status row (top-right above Gear)
        status_x_right = 1248
        self.draw_text(self.clock_str, status_x_right, 8, self.font_md, p["text"], align="right")
        clock_w, _ = self._measure_text(self.clock_str, self.font_md)
        bat_right = status_x_right - clock_w - 14
        # Battery icon (24x13)
        bat_x, bat_y = bat_right - 26, 12
        bat_col = p["green"] if (self.battery_pct is None or self.battery_pct > 20) else p["red"]
        self.draw_rounded_rect(bat_x, bat_y, 22, 13, 3, p["topbar"], border_color=p["muted"], border_thickness=1)
        self.draw_rect(bat_x + 22, bat_y + 4, 2, 5, p["muted"])
        fill_pct = (self.battery_pct / 100.0) if self.battery_pct is not None else 0.92
        fill_w = max(2, int(16 * fill_pct))
        self.draw_rect(bat_x + 3, bat_y + 3, fill_w, 7, bat_col)
        if self.battery_pct is not None:
            pct_str = f"{self.battery_pct}%"
            self.draw_text(pct_str, bat_x - 6, 9, self.font_sm, p["text"], align="right")
            pw_txt, _ = self._measure_text(pct_str, self.font_sm)
            wifi_x = bat_x - 6 - pw_txt - 24
        else:
            wifi_x = bat_x - 24
        wifi_col = p["text"] if self.wifi_ok else p["muted"]
        self.draw_icon("wifi", wifi_x, 9, 18, color=wifi_col)

        # Nav Pills
        nav_items = [
            ("Catálogo", "grid", 134),
            ("Baixados", "download", 136),
            ("Atualizar", "refresh", 134),
            ("Créditos", "info", 128),
        ]
        bx = 468
        by = 38
        bh = 38
        for i, (lbl, icon_nm, bw) in enumerate(nav_items):
            active = (i == 0 and self.tab == "CATALOG") or (i == 1 and self.tab == "INSTALLED")
            focused = self.focus_area == "NAV" and self.nav_idx == i
            if active:
                if focused:
                    self._fill_rounded_raw(bx - 2, by - 2, bw + 4, bh + 4, 13, p["pill_focus_border"])
                if not self.draw_asset("pill_nav_purple.png", bx, by, bw, bh):
                    self.draw_rounded_rect(bx, by, bw, bh, 11, p["accent"])
                # Glow indicator bar on topbar bottom line
                self.draw_rounded_rect(bx + (bw - 52) // 2, 88, 52, 4, 2, p["accent"])
                fg = WHITE
            else:
                bcol = p["pill_focus_border"] if focused else p["pill_border"]
                bth = 2 if focused else 1
                self.draw_rounded_rect(bx, by, bw, bh, 11, p["pill_bg"], border_color=bcol, border_thickness=bth)
                fg = p["text"]
            self.draw_icon(icon_nm, bx + 16, by + 10, 18, color=fg)
            self.draw_text(lbl, bx + 42, by + 8, self.font_sm, fg)
            bx += bw + 12

        # Gear button (Modo de Aparência)
        gx, gy, gw, gh = 1196, 38, 52, 38
        gear_focused = (self.focus_area == "NAV" and self.nav_idx == 4) or self.state == "APPEARANCE_MENU"
        g_border = p["accent"] if gear_focused else p["pill_border"]
        g_bg = p["btn_custom"] if self.state == "APPEARANCE_MENU" else p["pill_bg"]
        self.draw_rounded_rect(gx, gy, gw, gh, 11, g_bg, border_color=g_border, border_thickness=2 if gear_focused else 1)
        self.draw_icon("gear", gx + 16, gy + 9, 20, color=p["accent_bright"] if gear_focused else p["text"])

    def render_subheader(self):
        p = self.pal
        self.draw_icon("palette", 58, 108, 28, color=p["accent"])
        title = "Catálogo de Temas" if self.tab == "CATALOG" else "Temas Baixados"
        self.draw_text(title, 96, 103, self.font_title, p["text"])
        sub = "Escolha, baixe e personalize o visual do seu Trimui Smart Pro"
        if time.time() < self.status_until and self.status_msg:
            sub = self.status_msg
        self.draw_text(sub, 96, 137, self.font_sm, p["muted"], max_w=720)

        # Right author credit
        author_txt = "Desenvolvido por Rhuan Felipe"
        aw, _ = self._measure_text(author_txt, self.font_sm)
        self.draw_icon("user", 1220 - aw - 24, 116, 16, color=p["muted"])
        self.draw_text(author_txt, 1220, 115, self.font_sm, p["muted"], align="right")

    def render_list(self):
        p = self.pal
        self.render_subheader()

        if not self.themes:
            self.draw_rounded_rect(310, 240, 660, 210, 18, p["card"], border_color=p["card_border"], border_thickness=1)
            self.draw_icon("palette", W // 2 - 20, 272, 40, color=p["accent"])
            self.draw_text(
                "Nenhum tema baixado ainda." if self.tab == "INSTALLED" else "Nenhum tema encontrado.",
                W // 2,
                326,
                self.font_lg,
                p["text"],
                align="center",
            )
            self.draw_text(
                "Volte para 'Catálogo' e baixe seu tema favorito!",
                W // 2,
                366,
                self.font_reg,
                p["muted"],
                align="center",
            )
            self.render_footer_bar(
                [("pad_a", "A", "Selecionar"), ("pad_b", "B", "Sair")]
            )
            return

        # Left / Right circular arrows
        arrow_sprite = "arrow_circle_dark.png" if self.appearance == "dark" else "arrow_circle_light.png"
        has_prev = self.idx > 0
        has_next = self.idx + 1 < len(self.themes)
        self.draw_asset(arrow_sprite, 14, 344, 38, 38)
        self.draw_icon("chevron_left", 23, 353, 20, color=p["text"] if has_prev else p["muted"])
        self.draw_asset(arrow_sprite, 1228, 344, 38, 38)
        self.draw_icon("chevron_right", 1237, 353, 20, color=p["text"] if has_next else p["muted"])

        # 3-Card Carousel
        card_w, card_h = 368, 376
        gap_x = 24
        start_x = (W - (self.grid_cols * card_w + (self.grid_cols - 1) * gap_x)) // 2
        start_y = 176
        glow_sprite = "card_glow_dark.png" if self.appearance == "dark" else "card_glow_light.png"

        for slot in range(self.visible_cards):
            item_i = self.scroll + slot
            if item_i >= len(self.themes):
                break
            item = self.themes[item_i]
            cx = start_x + slot * (card_w + gap_x)
            cy = start_y
            selected = self.focus_area == "GRID" and item_i == self.idx

            # Card surface
            bg_c = p["card_sel"] if selected else p["card"]
            if selected:
                self.draw_rounded_rect(cx, cy, card_w, card_h, 18, bg_c)
                self.draw_asset(glow_sprite, cx - 14, cy - 14, card_w + 28, card_h + 28)
            else:
                self.draw_rounded_rect(cx, cy, card_w, card_h, 18, bg_c, border_color=p["card_border"], border_thickness=1)

            # Preview 16:9
            px, py, pw, ph = cx + 12, cy + 12, 344, 194
            self.draw_rect(px + 2, py + 2, pw - 4, ph - 4, (14, 12, 28, 255))
            tex = self._get_preview_texture(item)
            if tex:
                self.renderer.copy(tex, dstrect=(px, py, pw, ph))
            else:
                self.draw_text("SEM PREVIEW", px + pw // 2, py + ph // 2 - 10, self.font_sm, p["muted"], align="center")

            mask_name = f"preview_mask_{self.appearance}{'_sel' if selected else ''}.png"
            self.draw_asset(mask_name, px, py, pw, ph)

            # Newest theme highlight pill (top-left inside preview)
            if item.get("_is_newest"):
                self.draw_rounded_rect(px + 10, py + 10, 102, 28, 14, (255, 213, 74, 245))
                self.draw_icon("star", px + 18, py + 16, 15, color=(18, 12, 6, 255))
                self.draw_text("RECENTE", px + 38, py + 15, self.font_xs, (18, 12, 6, 255))

            # Status Badge Pill (top-right inside preview)
            st = self.get_theme_status(item)
            is_active = st == "INSTALLED" and self.is_theme_active(item)
            if st == "UPDATE":
                self.draw_asset("badge_atualizar.png", px + pw - 124, py + 10, 114, 28)
                self.draw_icon("refresh", px + pw - 115, py + 16, 15, color=(18, 12, 6, 255))
                self.draw_text("ATUALIZAR", px + pw - 95, py + 15, self.font_xs, (18, 12, 6, 255))
            elif is_active:
                self.draw_asset("badge_ativo.png", px + pw - 112, py + 10, 102, 28)
                self.draw_icon("check", px + pw - 100, py + 16, 15, color=WHITE)
                self.draw_text("ATIVO", px + pw - 78, py + 15, self.font_xs, WHITE)
            elif st == "INSTALLED":
                self.draw_asset("badge_baixado.png", px + pw - 118, py + 10, 108, 28)
                self.draw_icon("download", px + pw - 108, py + 16, 15, color=WHITE)
                self.draw_text("BAIXADO", px + pw - 88, py + 15, self.font_xs, WHITE)
            elif st == "LOCAL":
                self.draw_asset("badge_baixar.png", px + pw - 112, py + 10, 102, 28)
                self.draw_icon("download", px + pw - 101, py + 16, 15, color=WHITE)
                self.draw_text("BAIXAR", px + pw - 80, py + 15, self.font_xs, WHITE)
            else:
                self.draw_asset("badge_novo.png", px + pw - 104, py + 10, 94, 28)
                self.draw_icon("download", px + pw - 93, py + 16, 15, color=WHITE)
                self.draw_text("NOVO", px + pw - 72, py + 15, self.font_xs, WHITE)

            # Theme Title Row
            self.draw_icon("gamepad", cx + 15, cy + 221, 18, color=p["accent_bright"] if selected else p["muted"])
            self.draw_text(item.get("name", item["id"]), cx + 40, cy + 217, self.font_md, p["text"], max_w=314)

            # Metadata Row (version | size | downloads)
            ver = item.get("version", "1.0.0")
            sz = item.get("size_mb", 0)
            dl_count = max(int(item.get("downloads") or 0), int(self.download_counts.get(item["id"], 0)))
            my = cy + 253
            mx = cx + 15
            self.draw_icon("layers", mx, my + 2, 14, color=p["muted"])
            v_str = f"v{ver}"
            self.draw_text(v_str, mx + 19, my, self.font_xs, p["muted"])
            vw, _ = self._measure_text(v_str, self.font_xs)
            mx += 19 + vw + 10
            self.draw_text("|", mx, my, self.font_xs, p["card_divider"])
            mx += 12
            self.draw_icon("box", mx, my + 2, 14, color=p["muted"])
            s_str = f"{sz:.2f} MB"
            self.draw_text(s_str, mx + 19, my, self.font_xs, p["muted"])
            sw_txt, _ = self._measure_text(s_str, self.font_xs)
            mx += 19 + sw_txt + 10
            self.draw_text("|", mx, my, self.font_xs, p["card_divider"])
            mx += 12
            self.draw_icon("download", mx, my + 2, 14, color=p["muted"])
            dl_str = f"{dl_count} dl"
            self.draw_text(dl_str, mx + 19, my, self.font_xs, p["muted"], max_w=(cx + card_w - 14) - (mx + 19))

            # Divider line
            self.draw_rect(cx + 14, cy + 286, card_w - 28, 1, p["card_divider"])

            # Single centered action button: Detalhes
            by = cy + 306
            bw_btn = card_w - 28
            bh_btn = 42
            bx = cx + 14
            if selected:
                self._fill_rounded_raw(bx - 2, by - 2, bw_btn + 4, bh_btn + 4, 13, p["pill_focus_border"])
            if not self.draw_asset("btn_purple_164.png", bx, by, bw_btn, bh_btn):
                self.draw_rounded_rect(
                    bx, by, bw_btn, bh_btn, 11,
                    p["accent"] if selected else p["btn_sec"],
                    border_color=p["btn_sec_focus"] if selected else p["btn_sec_border"],
                    border_thickness=2 if selected else 1,
                )
            self.draw_icon("eye", bx + bw_btn // 2 - 52, by + 12, 18, color=WHITE if selected else p["text"])
            self.draw_text("Detalhes", bx + bw_btn // 2 + 12, by + 11, self.font_sm, WHITE if selected else p["text"], align="center")

        # Pagination dots
        total_items = len(self.themes)
        if total_items <= 10:
            dot_count = total_items
            active_dot = self.idx
        else:
            dot_count = (total_items + self.visible_cards - 1) // self.visible_cards
            active_dot = self.idx // self.visible_cards
        dot_y = 582
        dot_gap = 14
        dots_w = (dot_count - 1) * dot_gap + 22
        dx = (W - dots_w) // 2
        for di in range(dot_count):
            if di == active_dot:
                self._fill_rounded_raw(dx, dot_y, 20, 10, 5, p["accent"])
                dx += 20 + dot_gap
            else:
                self._fill_rounded_raw(dx, dot_y, 10, 10, 5, p["dot_inactive"])
                dx += 10 + dot_gap

        # Contextual footer bar
        a_hint = "Detalhes do tema"

        self.render_footer_bar(
            [
                ("pad_a", "A", a_hint),
                ("pad_x", "X", "Atualizar catálogo"),
                ("pad_sel", "≡", "(SELECT) Créditos"),
                ("pad_b", "B", "Sair"),
            ]
        )

    def render_appearance_dropdown(self):
        p = self.pal
        # Floating glass panel anchored under top-right gear button
        dx, dy, dw, dh = 964, 86, 286, 174
        self.draw_rounded_rect(dx, dy, dw, dh, 16, p["dropdown"], border_color=p["accent"], border_thickness=1)

        # Header
        self.draw_icon("sun", dx + 18, dy + 16, 18, color=p["accent_bright"])
        self.draw_text("Modo de Aparência", dx + 44, dy + 14, self.font_md, p["text"])
        self.draw_rect(dx + 14, dy + 46, dw - 28, 1, p["card_divider"])

        options = [
            ("dark", "Modo Dark", "moon"),
            ("light", "Modo Light", "sun"),
        ]
        oy = dy + 58
        for i, (mode_key, label, ic_name) in enumerate(options):
            is_cur = self.appearance == mode_key
            is_foc = self.appearance_cursor == i
            row_bg = p["dropdown_item_active"] if is_cur else p["dropdown_item"]
            row_bd = p["accent"] if is_foc else p["card_border"]
            self.draw_rounded_rect(dx + 14, oy, dw - 28, 46, 12, row_bg, border_color=row_bd, border_thickness=2 if is_foc else 1)
            self.draw_icon(ic_name, dx + 28, oy + 13, 20, color=p["accent_bright"] if is_cur else p["muted"])
            self.draw_text(label, dx + 58, oy + 12, self.font_sm, p["text"])
            # Radio / Checkmark circle on right
            cx = dx + dw - 44
            cy = oy + 12
            if is_cur:
                self._fill_rounded_raw(cx, cy, 22, 22, 11, p["accent"])
                self.draw_icon("check", cx + 4, cy + 4, 14, color=WHITE)
            else:
                self.draw_rounded_rect(cx, cy, 22, 22, 11, row_bg, border_color=p["muted"], border_thickness=1)
            oy += 54

        self.render_footer_bar(
            [
                ("pad_a", "A", "Aplicar aparência"),
                ("pad_b", "B", "Fechar"),
            ]
        )

    def render_detail(self):
        if not self.themes:
            self.state = "LIST"
            return
        p = self.pal
        item = self.themes[self.idx]
        st = self.get_theme_status(item)
        inst = self.installed.get(item["id"])
        is_active = st == "INSTALLED" and self.is_theme_active(item)

        self.draw_rect(0, 91, W, H - 91, p["modal_dim"])

        mx, my, mw, mh = 58, 116, W - 116, 506
        self.draw_rounded_rect(mx, my, mw, mh, 20, p["modal"], border_color=p["modal_border"], border_thickness=2)

        # Preview left
        px, py, pw, ph = 90, 150, 512, 288
        self.draw_rect(px + 2, py + 2, pw - 4, ph - 4, (12, 10, 24, 255))
        tex = self._get_preview_texture(item)
        if tex:
            self.renderer.copy(tex, dstrect=(px, py, pw, ph))
        self.draw_asset(f"detail_mask_{self.appearance}.png", px, py, pw, ph)

        # Status badge in detail preview
        if is_active:
            self.draw_asset("badge_ativo.png", px + pw - 114, py + 12, 102, 28)
            self.draw_icon("check", px + pw - 102, py + 18, 15, color=WHITE)
            self.draw_text("ATIVO", px + pw - 80, py + 17, self.font_xs, WHITE)
        elif st == "INSTALLED":
            self.draw_asset("badge_baixado.png", px + pw - 120, py + 12, 108, 28)
            self.draw_icon("download", px + pw - 110, py + 18, 15, color=WHITE)
            self.draw_text("BAIXADO", px + pw - 90, py + 17, self.font_xs, WHITE)

        # Details right
        rx = 634
        self.draw_text(item.get("name", item["id"]), rx, 148, self.font_xl, p["text"], max_w=554)
        self.draw_icon("user", rx, 195, 16, color=p["accent"])
        self.draw_text(f"Autor: {item.get('author', 'Rhuan Felipe')}", rx + 24, 192, self.font_md, p["accent_bright"])

        src_label = (
            "Embutido no app (offline)"
            if item.get("_source") == "local" and not item.get("download_url")
            else "Repositório GitHub"
        )
        dl_count = max(int(item.get("downloads") or 0), int(self.download_counts.get(item["id"], 0)))
        self.draw_icon("layers", rx, 232, 15, color=p["muted"])
        self.draw_text(
            f"Versão: v{item.get('version', '1.0.0')}   •   Tamanho: {item.get('size_mb', 0):.2f} MB   •   Downloads: {dl_count}",
            rx + 22,
            230,
            self.font_sm,
            p["muted"],
        )
        self.draw_icon("box", rx, 258, 15, color=p["muted"])
        self.draw_text(f"Origem: {src_label}", rx + 22, 256, self.font_sm, p["muted"])

        if inst:
            self.draw_icon("check", rx, 286, 15, color=p["green"])
            self.draw_text(
                f"Instalado: v{inst.get('version', '?')} em Themes/{inst.get('folder_name', '')}",
                rx + 22,
                284,
                self.font_sm,
                p["green"],
                max_w=530,
            )

        self.draw_rect(rx, 316, 550, 1, p["card_divider"])
        self.draw_text_wrapped(
            item.get("description", "Tema personalizado para Trimui Smart Pro."),
            rx,
            330,
            self.font_reg,
            p["text"],
            max_w=550,
            max_lines=4,
            line_h=24,
        )

        notes = item.get("notes")
        if notes:
            self.draw_text_wrapped(
                f"Novidades: {notes}",
                rx,
                438,
                self.font_sm,
                p["yellow"],
                max_w=550,
                max_lines=2,
                line_h=20,
            )

        # Action buttons
        by = 532
        bh = 52
        if st == "UPDATE":
            self.draw_rounded_rect(90, by, 300, bh, 12, p["yellow"])
            self.draw_text("[A] Atualizar agora", 240, by + 15, self.font_md, (18, 12, 6, 255), align="center")
            self.draw_rounded_rect(410, by, 240, bh, 12, p["btn_sec"], border_color=p["btn_sec_border"], border_thickness=1)
            self.draw_text("[B] Agora não", 530, by + 15, self.font_md, p["text"], align="center")
        elif st == "INSTALLED":
            a_bg = p["crimson"] if is_active else p["green"]
            a_lbl = "[A] Desativar tema" if is_active else "[A] Ativar tema"
            self.draw_rounded_rect(90, by, 260, bh, 12, a_bg)
            self.draw_text(a_lbl, 220, by + 15, self.font_md, WHITE, align="center")

            self.draw_rounded_rect(370, by, 220, bh, 12, p["btn_custom"], border_color=p["accent"], border_thickness=1)
            self.draw_text("[X] Reinstalar", 480, by + 15, self.font_md, p["accent_bright"], align="center")

            self.draw_rounded_rect(610, by, 210, bh, 12, p["crimson"])
            self.draw_text("[Y] Remover", 715, by + 15, self.font_md, WHITE, align="center")

            self.draw_rounded_rect(840, by, 180, bh, 12, p["btn_sec"], border_color=p["btn_sec_border"], border_thickness=1)
            self.draw_text("[B] Voltar", 930, by + 15, self.font_md, p["text"], align="center")
        else:
            self.draw_rounded_rect(90, by, 320, bh, 12, p["accent"])
            self.draw_text("[A] Baixar e aplicar tema", 250, by + 15, self.font_md, WHITE, align="center")
            self.draw_rounded_rect(430, by, 220, bh, 12, p["btn_sec"], border_color=p["btn_sec_border"], border_thickness=1)
            self.draw_text("[B] Voltar", 540, by + 15, self.font_md, p["text"], align="center")

        self.render_footer_bar(
            [
                ("pad_a", "A", "Confirmar ação"),
                ("pad_b", "B", "Voltar ao catálogo"),
            ]
        )

    def render_progress(self):
        p = self.pal
        self.draw_rect(0, 91, W, H - 91, p["modal_dim"])
        self.draw_rounded_rect(220, 204, W - 440, 290, 20, p["modal"], border_color=p["accent"], border_thickness=2)
        self.draw_text("Instalando tema", W // 2, 238, self.font_xl, p["accent_bright"], align="center")
        self.draw_text(self.progress_title, W // 2, 286, self.font_lg, p["text"], align="center", max_w=760)
        self.draw_text(self.progress_step, W // 2, 330, self.font_reg, p["muted"], align="center", max_w=760)

        bar_x, bar_y, bar_w, bar_h = 280, 384, W - 560, 28
        self.draw_rounded_rect(bar_x, bar_y, bar_w, bar_h, 14, p["track"], border_color=p["card_border"], border_thickness=1)
        fill_w = int((bar_w - 4) * max(0.0, min(1.0, self.progress_pct)))
        if fill_w > 6:
            self._fill_rounded_raw(bar_x + 2, bar_y + 2, fill_w, bar_h - 4, 12, p["accent"])
        self.draw_text(f"{int(self.progress_pct * 100)}%", W // 2, 428, self.font_md, p["text"], align="center")

    def render_theme_notice_modal(self, item, badge_text, body_text=None):
        p = self.pal
        if not item:
            return
        self.draw_rect(0, 91, W, H - 91, p["modal_dim"])
        mx, my, mw, mh = 120, 124, W - 240, 488
        self.draw_rounded_rect(mx, my, mw, mh, 22, p["modal"], border_color=p["accent_bright"], border_thickness=3)

        # Header badge + title
        self.draw_rounded_rect(W // 2 - 155, my + 18, 310, 34, 17, (255, 213, 74, 245))
        self.draw_icon("star", W // 2 - 137, my + 26, 18, color=(18, 12, 6, 255))
        self.draw_text(badge_text, W // 2 + 10, my + 24, self.font_md, (18, 12, 6, 255), align="center")

        # Official cover preview (left 16:9)
        px, py, pw, ph = mx + 36, my + 78, 448, 252
        self.draw_rect(px - 2, py - 2, pw + 4, ph + 4, p["accent_bright"])
        self.draw_rect(px, py, pw, ph, (14, 12, 28, 255))
        tex = self._get_preview_texture(item)
        if tex:
            self.renderer.copy(tex, dstrect=(px, py, pw, ph))
        else:
            self.draw_text("CARREGANDO CAPA...", px + pw // 2, py + ph // 2 - 10, self.font_sm, p["muted"], align="center")
        self.draw_asset(f"detail_mask_{self.appearance}.png", px, py, pw, ph)

        # Theme info (right)
        rx = px + pw + 32
        rw = (mx + mw - 36) - rx
        self.draw_text(item.get("name", item["id"]), rx, py, self.font_lg, p["text"], max_w=rw)
        ver = item.get("version", "1.0.0")
        sz = item.get("size_mb", 0)
        self.draw_text(f"Versão: v{ver}   •   Tamanho: {sz:.2f} MB", rx, py + 42, self.font_sm, p["accent_bright"], max_w=rw)
        self.draw_rect(rx, py + 74, rw, 1, p["card_divider"])
        self.draw_text_wrapped(
            body_text or item.get("description", "Novo tema disponível para download!"),
            rx,
            py + 90,
            self.font_reg,
            p["text"],
            max_w=rw,
            max_lines=5,
        )

        # Bottom action buttons inside modal
        by = my + mh - 76
        self.draw_rounded_rect(W // 2 - 250, by, 236, 48, 12, p["accent"])
        self.draw_text("[A] Ver detalhes", W // 2 - 132, by + 13, self.font_md, WHITE, align="center")
        self.draw_rounded_rect(W // 2 + 14, by, 236, 48, 12, p["btn_sec"], border_color=p["btn_sec_border"], border_thickness=1)
        self.draw_text("[B] Fechar", W // 2 + 132, by + 13, self.font_md, p["text"], align="center")

        self.render_footer_bar([("pad_a", "A", "Ver detalhes"), ("pad_b", "B", "Fechar aviso")])

    def render_message_modal(self, title, body, title_color, hints):
        p = self.pal
        self.draw_rect(0, 91, W, H - 91, p["modal_dim"])
        self.draw_rounded_rect(200, 190, W - 400, 330, 20, p["modal"], border_color=title_color, border_thickness=2)
        self.draw_text(title, W // 2, 226, self.font_xl, title_color, align="center")
        y = 288
        for line in str(body or "").split("\n"):
            if line.strip():
                self.draw_text(line.strip(), W // 2, y, self.font_reg, p["text"], align="center", max_w=780)
            y += 29
        self.render_footer_bar(hints)

    def render_credits(self):
        p = self.pal
        self.draw_rect(0, 91, W, H - 91, p["modal_dim"])
        self.draw_rounded_rect(190, 148, W - 380, 440, 20, p["modal"], border_color=p["accent"], border_thickness=2)
        self.draw_text("Créditos", W // 2, 182, self.font_xl, p["accent_bright"], align="center")
        self.draw_text("Zordon Temas", W // 2, 236, self.font_lg, p["text"], align="center")
        self.draw_text("Desenvolvido por Rhuan Felipe", W // 2, 282, self.font_lg, p["green"], align="center")
        self.draw_text("Instagram: @rhuanfelipee", W // 2, 322, self.font_md, p["accent_bright"], align="center")
        self.draw_text(
            "Loja e gerenciador de temas para Trimui Smart Pro (CrossMix / Stock OS).",
            W // 2,
            372,
            self.font_reg,
            p["muted"],
            align="center",
        )
        self.draw_text(
            "Baseado na arquitetura visual e de entrada do app Baixar Port.",
            W // 2,
            406,
            self.font_reg,
            p["muted"],
            align="center",
        )
        self.draw_text(
            f"Versão do app: {APP_VERSION}",
            W // 2,
            456,
            self.font_sm,
            p["muted"],
            align="center",
        )
        self.draw_text("Pressione [A] ou [B] para voltar", W // 2, 522, self.font_sm, p["yellow"], align="center")
        self.render_footer_bar([("pad_a", "A", "Voltar"), ("pad_b", "B", "Fechar")])

    def render_footer_bar(self, items):
        p = self.pal
        fx, fy, fw, fh = 28, 642, W - 56, 54
        self.draw_rounded_rect(fx, fy, fw, fh, 16, p["footer"], border_color=p["footer_border"], border_thickness=1)

        # Compute total width to center items cleanly
        entries = []
        total_w = 0
        gap = 34
        for badge_png, key_txt, lbl in items:
            lw, _ = self._measure_text(lbl, self.font_sm)
            ew = 26 + 10 + lw
            entries.append((badge_png, key_txt, lbl, ew))
            total_w += ew
        total_w += gap * max(0, len(entries) - 1)

        cx = (W - total_w) // 2
        cy = fy + (fh - 26) // 2
        for badge_png, key_txt, lbl, ew in entries:
            if not self.draw_asset(f"{badge_png}.png", cx, cy, 26, 26):
                self._fill_rounded_raw(cx, cy, 26, 26, 13, p["accent"])
            if badge_png == "pad_sel":
                self.draw_icon("menu", cx + 5, cy + 5, 16, color=WHITE)
            else:
                self.draw_text(key_txt, cx + 13, cy + 3, self.font_sm, WHITE, align="center")
            self.draw_text(lbl, cx + 36, cy + 3, self.font_sm, p["text"])
            cx += ew + gap

    def render(self):
        self._refresh_sys_info()
        p = self.pal
        self.renderer.clear(p["bg"])
        self.draw_asset(f"bg_{self.appearance}.png", 0, 0, W, H)

        self.render_topbar()
        if self.state in ("LIST", "APPEARANCE_MENU"):
            self.render_list()
            if self.state == "APPEARANCE_MENU":
                self.render_appearance_dropdown()
        elif self.state == "DETAIL":
            self.render_detail()
        elif self.state == "PROGRESS":
            self.render_progress()
        elif self.state == "DONE":
            self.render_message_modal(
                "Concluído",
                self.done_msg,
                p["green"],
                [("pad_a", "A", "Continuar"), ("pad_b", "B", "Voltar")],
            )
        elif self.state == "ERROR":
            self.render_message_modal(
                "Erro",
                self.error_msg,
                p["red"],
                [("pad_a", "A", "Voltar"), ("pad_b", "B", "Fechar")],
            )
        elif self.state == "CREDITS":
            self.render_credits()
        elif self.state == "APP_UPDATE_NOTICE":
            ver = self.pending_app_update.get("version", "?") if self.pending_app_update else "?"
            self.render_message_modal(
                "Atualização obrigatória",
                f"Nova versão do Zordon Temas disponível: v{ver}\nSua versão atual: v{APP_VERSION}\n\nAtualize o sistema para poder continuar.",
                p["yellow"],
                [("pad_a", "A", "Atualizar agora"), ("pad_b", "B", "Sair")],
            )
        elif self.state == "NEW_THEME_NOTICE":
            self.render_theme_notice_modal(self.new_theme_item, "NOVO TEMA DISPONÍVEL!")
        elif self.state == "UPDATE_NOTICE":
            if self.update_notice_item:
                self.render_theme_notice_modal(
                    self.update_notice_item,
                    "ATUALIZAÇÃO DISPONÍVEL!",
                    self.update_notice_item.get("notes") or self.update_notice_msg,
                )
            else:
                self.render_message_modal(
                    "Atualização disponível",
                    self.update_notice_msg,
                    p["yellow"],
                    [("pad_a", "A", "Fechar"), ("pad_b", "B", "Fechar")],
                )
        elif self.state == "CONFIRM_REMOVE":
            item = self.themes[self.idx] if self.themes else {"name": "?"}
            self.render_message_modal(
                "Remover tema?",
                f"Deseja apagar '{item.get('name')}' de /mnt/SDCARD/Themes?",
                p["yellow"],
                [("pad_a", "A", "Sim, remover"), ("pad_b", "B", "Cancelar")],
            )
        self.renderer.present()

    # --- Input ---
    def _trigger_card_primary(self, item):
        st = self.get_theme_status(item)
        if st == "INSTALLED":
            if self.is_theme_active(item):
                self.state = "DETAIL"
            else:
                self.activate_theme(item)
        else:
            self.start_install(item)

    def handle_action(self, act):
        print(f"[INPUT] state={self.state} focus={self.focus_area} act={act} idx={self.idx}", flush=True)
        if self.state == "PROGRESS":
            return

        if self.state == "APPEARANCE_MENU":
            if act in ("UP", "DOWN"):
                self.appearance_cursor = 1 - self.appearance_cursor
            elif act == "A":
                new_mode = "dark" if self.appearance_cursor == 0 else "light"
                self._save_appearance(new_mode)
            elif act in ("B", "START"):
                self.state = "LIST"
            return

        if self.state == "APP_UPDATE_NOTICE":
            if act == "A":
                self.start_app_update()
            elif act == "B":
                self.running = False
            return

        if self.state == "NEW_THEME_NOTICE":
            if act == "A":
                self._mark_new_themes_seen()
                if self.new_theme_item and self.themes:
                    for i, t in enumerate(self.themes):
                        if t.get("id") == self.new_theme_item.get("id"):
                            self.idx = i
                            self._clamp_scroll()
                            break
                    self.state = "DETAIL"
                else:
                    self.state = "LIST"
            elif act in ("B", "START", "SELECT"):
                self._mark_new_themes_seen()
                self.state = "LIST"
            return

        if self.state == "UPDATE_NOTICE":
            if act == "A" and self.update_notice_item and self.themes:
                for i, t in enumerate(self.themes):
                    if t.get("id") == self.update_notice_item.get("id"):
                        self.idx = i
                        self._clamp_scroll()
                        break
                self.state = "DETAIL"
            elif act in ("A", "B", "START", "SELECT"):
                self.state = "LIST"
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
        if act == "START":
            self.appearance_cursor = 0 if self.appearance == "dark" else 1
            self.state = "APPEARANCE_MENU"
            return
        if act == "X":
            self.reload_catalog(fetch_remote=bool(self.remote_url))
            return

        if self.focus_area == "NAV":
            if act == "LEFT":
                self.nav_idx = max(0, self.nav_idx - 1)
            elif act == "RIGHT":
                self.nav_idx = min(4, self.nav_idx + 1)
            elif act == "DOWN":
                if self.themes:
                    self.focus_area = "GRID"
                    self.card_btn = None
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
                elif self.nav_idx == 4:
                    self.appearance_cursor = 0 if self.appearance == "dark" else 1
                    self.state = "APPEARANCE_MENU"
            return

        # GRID focus
        if act == "B":
            self.running = False
        elif act in ("A", "Y") and self.themes:
            self.card_btn = None
            self.state = "DETAIL"
        elif act == "LEFT":
            if self.idx > 0:
                self.idx -= 1
                self._clamp_scroll()
        elif act == "RIGHT":
            if self.idx + 1 < len(self.themes):
                self.idx += 1
                self._clamp_scroll()
        elif act == "UP":
            self.focus_area = "NAV"
        elif act == "L1":
            self.idx = max(0, self.idx - self.visible_cards)
            self._clamp_scroll()
        elif act == "R1":
            if self.themes:
                self.idx = min(len(self.themes) - 1, self.idx + self.visible_cards)
                self._clamp_scroll()

    def run(self):
        print(f"[INIT] Zordon Temas v{APP_VERSION} themes_dir={THEMES_DIR} themes={len(self.all_themes)}", flush=True)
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
            try:
                self.text_cache.clear()
                self.preview_cache.clear()
                self.asset_cache.clear()
            except Exception:
                pass
            print("[EXIT] Saindo limpo.", flush=True)
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)


if __name__ == "__main__":
    app = TemasTrimuiApp()
    app.run()
