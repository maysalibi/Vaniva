from __future__ import annotations

import json
import os
import queue
import subprocess
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
import tkinter as tk
try:
    from windows_agent.notifier import notify_windows
except Exception:
    from notifier import notify_windows  # type: ignore
from tkinter import font as tkfont
from tkinter import messagebox

import httpx

# Optional voice deps
try:
    import speech_recognition as sr
except Exception:
    sr = None
try:
    import pyttsx3
except Exception:
    pyttsx3 = None

APP_NAME = "Vaniva"
DEFAULT_HOST = os.getenv("VANIVA_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.getenv("VANIVA_PORT", "8000"))
BASE_URL = f"http://{DEFAULT_HOST}:{DEFAULT_PORT}"

THEMES = {
    "light": {
        "name": "light",
        "canvas": "#FFF8EE",
        "surface": "#FFFFFF",
        "surface_alt": "#FBF7F3",
        "sidebar": "#F7F1EC",
        "sidebar_hover": "#F1E8EE",
        "sidebar_active": "#EDE1EF",
        "pink": "#F6DCE5",
        "pink_soft": "#FBF1F4",
        "lavender": "#E6DFF5",
        "lavender_soft": "#F3F0F9",
        "lavender_deep": "#D8C9EA",
        "accent": "#BFA8DA",
        "text": "#2F2A33",
        "muted": "#6B6470",
        "subtle": "#8A8490",
        "border": "#EAE1E8",
        "border_strong": "#D8C9EA",
        "user_bubble": "#EDE2F2",
        "user_bubble_fg": "#2F2A33",
        "assistant_bubble": "#FFFFFF",
        "assistant_bubble_fg": "#2F2A33",
        "input_bg": "#FFFFFF",
        "danger": "#B85C5C",
        "danger_bg": "#FBECEC",
        "success": "#5E8D6B",
        "success_bg": "#EDF6EF",
        "toast_bg": "#2F2A33",
        "toast_fg": "#FFF8EE",
        "focus": "#D8C9EA",
        "selected": "#F2ECF8",
        "chip_bg": "#F3EEF8",
        "entry_border": "#DDD1E3",
    },
    "dark": {
        "name": "dark",
        "canvas": "#1E1B22",
        "surface": "#2A2630",
        "surface_alt": "#25222A",
        "sidebar": "#232027",
        "sidebar_hover": "#332D38",
        "sidebar_active": "#3A3242",
        "pink": "#6B5563",
        "pink_soft": "#3A2F37",
        "lavender": "#4A4058",
        "lavender_soft": "#342E3C",
        "lavender_deep": "#8E7AA8",
        "accent": "#B9A3D6",
        "text": "#F5F1F6",
        "muted": "#CFC7D4",
        "subtle": "#A79EB0",
        "border": "#3E3744",
        "border_strong": "#8E7AA8",
        "user_bubble": "#4A4058",
        "user_bubble_fg": "#F5F1F6",
        "assistant_bubble": "#2F2A35",
        "assistant_bubble_fg": "#F5F1F6",
        "input_bg": "#2A2630",
        "danger": "#E39A9A",
        "danger_bg": "#3A2A2D",
        "success": "#9BC7A8",
        "success_bg": "#26332A",
        "toast_bg": "#F6DCE5",
        "toast_fg": "#2F2A33",
        "focus": "#8E7AA8",
        "selected": "#3A3242",
        "chip_bg": "#3A3242",
        "entry_border": "#5A4F66",
    },
}

FONT = "Segoe UI"


def load_local_token() -> str | None:
    try:
        r = httpx.get(f"{BASE_URL}/api/meta", timeout=2.0)
        if r.status_code == 200:
            return r.json().get("local_auth_token")
    except Exception:
        pass
    data_dir = Path(os.getenv("VANIVA_DATA_DIR", Path.cwd() / "data"))
    token_path = data_dir / "local_auth.token"
    if token_path.exists():
        return token_path.read_text(encoding="utf-8").strip()
    return None


class VanivaAPI:
    def __init__(self):
        self.token = load_local_token()

    def headers(self):
        h = {"Content-Type": "application/json"}
        if self.token:
            h["X-Vaniva-Token"] = self.token
        return h

    def refresh_token(self):
        self.token = load_local_token()

    def chat(self, message: str, conversation_id: str | None = None) -> dict:
        self.refresh_token()
        r = httpx.post(f"{BASE_URL}/api/chat", headers=self.headers(), json={"message": message, "conversation_id": conversation_id}, timeout=60.0)
        r.raise_for_status()
        return r.json()

    def list_notes(self, q: str | None = None):
        self.refresh_token()
        params = {"q": q} if q else {}
        r = httpx.get(f"{BASE_URL}/api/notes", headers=self.headers(), params=params, timeout=20.0)
        r.raise_for_status()
        return r.json()

    def create_note(self, title: str, content: str = ""):
        self.refresh_token()
        r = httpx.post(f"{BASE_URL}/api/notes", headers=self.headers(), json={"title": title, "content": content, "tags": []}, timeout=20.0)
        r.raise_for_status()
        return r.json()

    def delete_note(self, note_id: str):
        self.refresh_token()
        r = httpx.delete(f"{BASE_URL}/api/notes/{note_id}", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def list_reminders(self):
        self.refresh_token()
        r = httpx.get(f"{BASE_URL}/api/reminders", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def create_reminder(self, title: str, due_at_iso: str):
        self.refresh_token()
        r = httpx.post(f"{BASE_URL}/api/reminders", headers=self.headers(), json={"title": title, "due_at": due_at_iso, "timezone": str(datetime.now().astimezone().tzinfo)}, timeout=20.0)
        r.raise_for_status()
        return r.json()

    def cancel_reminder(self, reminder_id: str):
        self.refresh_token()
        r = httpx.post(f"{BASE_URL}/api/reminders/{reminder_id}/cancel", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def due_reminders(self):
        self.refresh_token()
        r = httpx.get(f"{BASE_URL}/api/reminders/due", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def complete_reminder(self, reminder_id: str):
        self.refresh_token()
        r = httpx.post(f"{BASE_URL}/api/reminders/{reminder_id}/complete", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def health(self):
        r = httpx.get(f"{BASE_URL}/api/health", timeout=2.0)
        r.raise_for_status()
        return r.json()


class LocalActions:
    """Real local Windows actions. No arbitrary shell from AI."""

    def __init__(self):
        self.allowed_roots = self._default_allowed_roots()

    def _default_allowed_roots(self):
        home = Path.home()
        candidates = [home / "Desktop", home / "Documents", home / "Downloads", home / "OneDrive"]
        return [p for p in candidates if p.exists()]

    def open_target(self, target: str) -> tuple[bool, str]:
        t = target.strip().strip('"')
        if not t:
            return False, "Aucune cible spécifiée."
        if t.lower().startswith(("http://", "https://")):
            webbrowser.open(t)
            return True, f"URL ouverte : {t}"
        aliases = {
            "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "google chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "microsoft edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "explorer": "explorer.exe",
            "file explorer": "explorer.exe",
            "settings": "ms-settings:",
            "vscode": os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
            "visual studio code": os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
            "spotify": os.path.expandvars(r"%AppData%\Spotify\Spotify.exe"),
            "whatsapp": "whatsapp:",
        }
        key = t.lower()
        p = Path(t)
        if p.exists():
            try:
                os.startfile(str(p))  # type: ignore[attr-defined]
                return True, f"Ouvert : {p.name}"
            except Exception as e:
                return False, f"Impossible d'ouvrir {p}: {e}"
        if key in aliases:
            target_path = aliases[key]
            try:
                if target_path.endswith(":") or target_path.startswith("ms-"):
                    os.startfile(target_path)  # type: ignore[attr-defined]
                elif Path(target_path).exists():
                    os.startfile(target_path)  # type: ignore[attr-defined]
                else:
                    subprocess.Popen([target_path], shell=False)
                return True, f"Application lancée : {t}"
            except Exception as e:
                return False, f"Impossible de lancer {t}: {e}"
        try:
            os.startfile(t)  # type: ignore[attr-defined]
            return True, f"Lancé : {t}"
        except Exception:
            pass
        for root in [Path(os.environ.get("ProgramFiles", "C:/Program Files")), Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")), Path.home() / "AppData/Local/Programs"]:
            if not root.exists():
                continue
            try:
                for match in root.rglob("*.exe"):
                    name = match.stem.lower()
                    if name == key or key in name:
                        os.startfile(str(match))  # type: ignore[attr-defined]
                        return True, f"Application lancée : {match.name}"
            except Exception:
                continue
        return False, f"Impossible de trouver « {t} ». Essaie un chemin complet ou vérifie que l'app est installée."

    def find_files(self, query: str, limit: int = 25) -> list[str]:
        q = query.lower().strip()
        results: list[str] = []
        for root in self.allowed_roots:
            try:
                for p in root.rglob("*"):
                    if q in p.name.lower():
                        results.append(str(p))
                        if len(results) >= limit:
                            return results
            except Exception:
                continue
        return results

    def open_file(self, path: str) -> tuple[bool, str]:
        p = Path(path)
        if not p.exists():
            return False, f"Fichier introuvable : {path}"
        allowed = False
        for root in self.allowed_roots:
            try:
                p.resolve().relative_to(root.resolve())
                allowed = True
                break
            except Exception:
                continue
        if not allowed:
            return False, "Accès refusé : ce fichier est hors des dossiers autorisés."
        try:
            os.startfile(str(p))  # type: ignore[attr-defined]
            return True, f"Fichier ouvert : {p.name}"
        except Exception as e:
            return False, f"Impossible d'ouvrir le fichier : {e}"


class VoiceIO:
    def __init__(self):
        self.recognizer = sr.Recognizer() if sr else None
        self.tts_engine = None
        self._mic_available = False
        if sr is not None:
            try:
                import pyaudio  # noqa: F401
                self._mic_available = True
            except Exception:
                # SpeechRecognition can work with other backends, but PyAudio is the common one.
                self._mic_available = False
        if pyttsx3:
            try:
                self.tts_engine = pyttsx3.init()
            except Exception:
                self.tts_engine = None

    @property
    def can_listen(self):
        return sr is not None and self._mic_available

    @property
    def can_speak(self):
        return self.tts_engine is not None

    def listen_once(self, language: str = "fr-FR") -> tuple[bool, str]:
        if not self.recognizer:
            return False, "Speech recognition not installed."
        if not self._mic_available:
            return False, "PyAudio/microphone backend not available."
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.4)
                audio = self.recognizer.listen(source, timeout=8, phrase_time_limit=12)
            text = self.recognizer.recognize_google(audio, language=language)
            return True, text
        except Exception as e:
            return False, str(e)

    def speak(self, text: str):
        if not self.tts_engine:
            return

        def _run():
            try:
                self.tts_engine.stop()
            except Exception:
                pass
            self.tts_engine.say(text)
            try:
                self.tts_engine.runAndWait()
            except Exception:
                pass

        threading.Thread(target=_run, daemon=True).start()



class ToastManager:
    def __init__(self, root: tk.Tk, get_theme):
        self.root = root
        self.get_theme = get_theme
        self.toast = None

    def show(self, message: str, kind: str = "info", duration: int = 2600):
        t = self.get_theme()
        if self.toast is not None:
            try:
                self.toast.destroy()
            except Exception:
                pass
        bg = t["toast_bg"]
        fg = t["toast_fg"]
        if kind == "error":
            bg = t["danger"]
            fg = "#FFFFFF"
        elif kind == "success":
            bg = t["success"]
            fg = "#FFFFFF"
        self.toast = tk.Frame(self.root, bg=bg, padx=14, pady=10, highlightthickness=0)
        label = tk.Label(self.toast, text=message, bg=bg, fg=fg, font=(FONT, 10), wraplength=420, justify="left")
        label.pack()
        self.toast.place(relx=0.5, rely=0.92, anchor="center")
        self.toast.lift()
        self.root.after(duration, self._hide)

    def _hide(self):
        if self.toast is not None:
            try:
                self.toast.destroy()
            except Exception:
                pass
            self.toast = None


class VanivaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Vaniva")
        self.geometry("1180x760")
        self.minsize(980, 640)
        self.theme_name = "light"
        self.t = THEMES[self.theme_name]
        self.configure(bg=self.t["canvas"])

        self.api = VanivaAPI()
        self.actions = LocalActions()
        self.voice = VoiceIO()
        self.conversation_id = None
        self.ui_queue: queue.Queue = queue.Queue()
        self.connected = False
        self.busy = False
        self.typing = False
        self.typing_phase = 0
        self.messages: list[dict] = []
        self.note_items: list[dict] = []
        self.reminder_items: list[dict] = []
        self.file_items: list[str] = []
        self.toast = ToastManager(self, lambda: self.t)
        self._fonts()
        self._build_ui()
        self._poll_queue()
        self._startup_check()
        self._animate_typing()
        self._schedule_health_poll()
        self._schedule_reminder_poll()

    def _fonts(self):
        # Use Segoe UI (available on Windows) for a modern, clean look.
        self.font_brand = (FONT, 20, "bold")
        self.font_brand_sub = (FONT, 9)
        self.font_nav = (FONT, 10)
        self.font_nav_active = (FONT, 10, "bold")
        self.font_title = (FONT, 22, "bold")
        self.font_subtitle = (FONT, 10)
        self.font_body = (FONT, 10)
        self.font_body_bold = (FONT, 10, "bold")
        self.font_small = (FONT, 9)
        self.font_small_bold = (FONT, 9, "bold")
        self.font_msg = (FONT, 10)
        self.font_msg_meta = (FONT, 8)
        self.font_button = (FONT, 10)
        self.font_button_bold = (FONT, 10, "bold")
        self.font_entry = (FONT, 11)
        self.font_mono = ("Consolas", 9)

    def apply_theme(self):
        self.t = THEMES[self.theme_name]
        self.configure(bg=self.t["canvas"])
        # Rebuild UI to apply theme consistently (simple and reliable).
        for child in self.winfo_children():
            child.destroy()
        self.toast = ToastManager(self, lambda: self.t)
        self._build_ui()
        # Restore state
        self._render_messages()
        self._set_status(self.connected)
        if hasattr(self, "_pending_status_text"):
            self.status_var.set(self._pending_status_text)
        # Refresh current screen data
        if self.current_screen == "notes":
            self.refresh_notes()
        elif self.current_screen == "reminders":
            self.refresh_reminders()
        elif self.current_screen == "settings":
            self.refresh_settings()

    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.apply_theme()
        self.toast.show("Thème sombre activé." if self.theme_name == "dark" else "Thème clair activé.")

    # ---------- UI BUILD ----------
    def _build_ui(self):
        t = self.t
        self.root_frame = tk.Frame(self, bg=t["canvas"])
        self.root_frame.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.root_frame, bg=t["sidebar"], width=250)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self._build_sidebar()

        self.main = tk.Frame(self.root_frame, bg=t["canvas"])
        self.main.pack(side="left", fill="both", expand=True)

        self.screens = {}
        self.current_screen = "assistant"
        self.reminders_screen_name = "reminders"
        self._build_assistant_screen()
        self._build_notes_screen()
        self._build_reminders_screen()
        self._build_tools_screen()
        self._build_settings_screen()
        self.show_screen(self.current_screen, refresh=False)

    def _build_sidebar(self):
        t = self.t
        # Brand
        brand_wrap = tk.Frame(self.sidebar, bg=t["sidebar"])
        brand_wrap.pack(fill="x", padx=22, pady=(28, 18))

        logo_row = tk.Frame(brand_wrap, bg=t["sidebar"])
        logo_row.pack(anchor="w")
        # Simple mark
        mark = tk.Canvas(logo_row, width=28, height=28, bg=t["sidebar"], highlightthickness=0, bd=0)
        mark.create_oval(4, 4, 24, 24, outline=t["lavender_deep"], width=2)
        mark.create_oval(10, 10, 18, 18, fill=t["pink"], outline="")
        mark.pack(side="left", padx=(0, 10))
        name = tk.Label(logo_row, text="Vaniva", bg=t["sidebar"], fg=t["text"], font=self.font_brand)
        name.pack(side="left")

        tk.Label(brand_wrap, text="Personal AI assistant", bg=t["sidebar"], fg=t["muted"], font=self.font_brand_sub).pack(anchor="w", pady=(6, 0))

        # Nav
        nav = tk.Frame(self.sidebar, bg=t["sidebar"])
        nav.pack(fill="x", padx=12, pady=(10, 0))
        self.nav_buttons = {}
        nav_items = [
            ("assistant", "Assistant", "◎"),
            ("notes", "Notes", "▢"),
            ("reminders", "Reminders", "◷"),
            ("tools", "Files & Apps", "⌂"),
            ("settings", "Settings", "⚙"),
        ]
        for key, label, icon in nav_items:
            self._make_nav_button(nav, key, label, icon)

        # Bottom area
        bottom = tk.Frame(self.sidebar, bg=t["sidebar"])
        bottom.pack(side="bottom", fill="x", padx=16, pady=18)

        # Theme toggle
        self.theme_btn = self._make_button(bottom, "Switch to dark mode" if self.theme_name == "light" else "Switch to light mode", self.toggle_theme, kind="ghost", fill=True)
        self.theme_btn.pack(fill="x", pady=(0, 14))

        sep = tk.Frame(bottom, bg=t["border"], height=1)
        sep.pack(fill="x", pady=(0, 12))

        tk.Label(bottom, text="CONNECTION", bg=t["sidebar"], fg=t["subtle"], font=(FONT, 8, "bold")).pack(anchor="w")
        status_row = tk.Frame(bottom, bg=t["sidebar"])
        status_row.pack(fill="x", pady=(8, 0))
        self.status_dot = tk.Canvas(status_row, width=10, height=10, bg=t["sidebar"], highlightthickness=0, bd=0)
        self.status_dot.pack(side="left", padx=(0, 8))
        self._draw_status_dot(False)
        self.status_var = tk.StringVar(value="Checking backend...")
        self.status_label = tk.Label(status_row, textvariable=self.status_var, bg=t["sidebar"], fg=t["muted"], font=self.font_small, wraplength=170, justify="left")
        self.status_label.pack(side="left", anchor="w")

        tk.Label(bottom, text=BASE_URL, bg=t["sidebar"], fg=t["subtle"], font=(FONT, 8), wraplength=190, justify="left").pack(anchor="w", pady=(8, 0))

    def _draw_status_dot(self, ok: bool):
        self.status_dot.delete("all")
        color = self.t["success"] if ok else "#D8A0A0"
        self.status_dot.create_oval(1, 1, 9, 9, fill=color, outline="")

    def _make_nav_button(self, parent, key, label, icon):
        t = self.t
        row = tk.Frame(parent, bg=t["sidebar"], cursor="hand2")
        row.pack(fill="x", pady=2)
        indicator = tk.Frame(row, bg=t["sidebar"], width=3, height=36)
        indicator.pack(side="left", fill="y")
        indicator.pack_propagate(False)
        inner = tk.Frame(row, bg=t["sidebar"])
        inner.pack(side="left", fill="x", expand=True)
        lbl = tk.Label(inner, text=f"  {icon}    {label}", bg=t["sidebar"], fg=t["muted"], font=self.font_nav, anchor="w", padx=10, pady=10)
        lbl.pack(fill="x")

        def on_click(_=None, k=key):
            self.show_screen(k)

        def on_enter(_=None, k=key, r=row, i=inner, l=lbl, ind=indicator):
            if self.current_screen != k:
                r.configure(bg=t["sidebar_hover"])
                i.configure(bg=t["sidebar_hover"])
                l.configure(bg=t["sidebar_hover"], fg=t["text"])

        def on_leave(_=None, k=key, r=row, i=inner, l=lbl, ind=indicator):
            self._style_nav_button(k)

        for w in (row, inner, lbl, indicator):
            w.bind("<Button-1>", on_click)
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
        self.nav_buttons[key] = {"row": row, "inner": inner, "label": lbl, "indicator": indicator, "text": label, "icon": icon}

    def _style_nav_button(self, key):
        t = self.t
        b = self.nav_buttons[key]
        active = self.current_screen == key
        bg = t["sidebar_active"] if active else t["sidebar"]
        fg = t["text"] if active else t["muted"]
        ind = t["lavender_deep"] if active else t["sidebar"]
        font = self.font_nav_active if active else self.font_nav
        b["row"].configure(bg=bg)
        b["inner"].configure(bg=bg)
        b["label"].configure(bg=bg, fg=fg, font=font)
        b["indicator"].configure(bg=ind)

    def _refresh_nav_styles(self):
        for k in self.nav_buttons:
            self._style_nav_button(k)

    def _make_button(self, parent, text, command, kind="primary", fill=False, width=None):
        t = self.t
        styles = {
            "primary": {"bg": t["lavender_deep"], "fg": t["text"], "hover": t["accent"], "active": t["accent"]},
            "secondary": {"bg": t["pink"], "fg": t["text"], "hover": "#F0CFDB", "active": "#F0CFDB"},
            "ghost": {"bg": t["surface"], "fg": t["text"], "hover": t["lavender_soft"], "active": t["lavender_soft"]},
            "danger": {"bg": t["danger_bg"], "fg": t["danger"], "hover": "#F5DCDC", "active": "#F5DCDC"},
        }
        s = styles.get(kind, styles["primary"])
        btn = tk.Button(parent, text=text, command=command, bg=s["bg"], fg=s["fg"], activebackground=s["active"], activeforeground=s["fg"], bd=0, padx=14, pady=9, font=self.font_button, cursor="hand2", relief="flat", highlightthickness=1, highlightbackground=t["border"], highlightcolor=t["focus"])
        if width:
            btn.configure(width=width)

        def on_enter(_):
            btn.configure(bg=s["hover"])
        def on_leave(_):
            btn.configure(bg=s["bg"])
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def _card(self, parent, padx=0, pady=0):
        t = self.t
        outer = tk.Frame(parent, bg=t["canvas"])
        if padx or pady:
            outer.pack(fill="x", padx=padx, pady=pady)
        inner = tk.Frame(outer, bg=t["surface"], highlightbackground=t["border"], highlightthickness=1, bd=0)
        inner.pack(fill="both", expand=True)
        return outer, inner

    def _section_header(self, parent, title, subtitle):
        t = self.t
        wrap = tk.Frame(parent, bg=t["canvas"])
        wrap.pack(fill="x", padx=32, pady=(28, 10))
        top = tk.Frame(wrap, bg=t["canvas"])
        top.pack(fill="x")
        tk.Label(top, text=title, bg=t["canvas"], fg=t["text"], font=self.font_title).pack(side="left")
        self.header_right = tk.Frame(top, bg=t["canvas"])
        self.header_right.pack(side="right")
        tk.Label(wrap, text=subtitle, bg=t["canvas"], fg=t["muted"], font=self.font_subtitle, wraplength=760, justify="left").pack(anchor="w", pady=(6, 0))
        return wrap


    # ---------- ASSISTANT SCREEN ----------
    def _build_assistant_screen(self):
        t = self.t
        f = tk.Frame(self.main, bg=t["canvas"])
        self.screens["assistant"] = f

        header = self._section_header(f, "Assistant", "Pose une question, dicte un message, ou demande une action. Vaniva exécute uniquement les actions locales prises en charge.")
        # status chip
        self.chat_status_chip = tk.Label(self.header_right, text="Prête", bg=t["lavender_soft"], fg=t["muted"], font=self.font_small, padx=12, pady=6)
        self.chat_status_chip.pack(side="right")

        # Chat area
        chat_outer = tk.Frame(f, bg=t["canvas"])
        chat_outer.pack(fill="both", expand=True, padx=32, pady=(8, 0))
        chat_card = tk.Frame(chat_outer, bg=t["surface"], highlightbackground=t["border"], highlightthickness=1)
        chat_card.pack(fill="both", expand=True)

        # Messages canvas (scrollable)
        msg_wrap = tk.Frame(chat_card, bg=t["surface"])
        msg_wrap.pack(fill="both", expand=True)
        self.chat_canvas = tk.Canvas(msg_wrap, bg=t["surface"], highlightthickness=0, bd=0)
        self.chat_scroll = tk.Scrollbar(msg_wrap, orient="vertical", command=self.chat_canvas.yview)
        self.chat_canvas.configure(yscrollcommand=self.chat_scroll.set)
        self.chat_scroll.pack(side="right", fill="y")
        self.chat_canvas.pack(side="left", fill="both", expand=True)
        self.messages_frame = tk.Frame(self.chat_canvas, bg=t["surface"])
        self.messages_window = self.chat_canvas.create_window((0, 0), window=self.messages_frame, anchor="nw")
        self.messages_frame.bind("<Configure>", lambda e: self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all")))
        self.chat_canvas.bind("<Configure>", self._on_chat_canvas_configure)
        self.chat_canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.messages_frame.bind("<MouseWheel>", self._on_mousewheel)

        # Typing indicator
        self.typing_frame = tk.Frame(chat_card, bg=t["surface"])
        self.typing_label = tk.Label(self.typing_frame, text="Vaniva est en train d'écrire", bg=t["surface"], fg=t["subtle"], font=self.font_small)
        self.typing_label.pack(side="left", padx=18, pady=(0, 10))
        self.typing_dots = tk.Label(self.typing_frame, text="", bg=t["surface"], fg=t["accent"], font=self.font_small_bold, width=4, anchor="w")
        self.typing_dots.pack(side="left", pady=(0, 10))

        # Composer
        composer_outer = tk.Frame(f, bg=t["canvas"])
        composer_outer.pack(fill="x", padx=32, pady=(14, 24))
        composer = tk.Frame(composer_outer, bg=t["surface"], highlightbackground=t["border_strong"], highlightthickness=1)
        composer.pack(fill="x")

        top_row = tk.Frame(composer, bg=t["surface"])
        top_row.pack(fill="x", padx=12, pady=(10, 0))
        tk.Label(top_row, text="Message", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(side="left")
        tk.Label(top_row, text="Entrée pour envoyer • Maj+Entrée pour une nouvelle ligne", bg=t["surface"], fg=t["subtle"], font=(FONT, 8)).pack(side="right")

        input_row = tk.Frame(composer, bg=t["surface"])
        input_row.pack(fill="x", padx=12, pady=10)
        self.entry = tk.Text(input_row, height=3, wrap="word", font=self.font_entry, bg=t["input_bg"], fg=t["text"], bd=0, highlightthickness=0, insertbackground=t["text"], padx=4, pady=6)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self._on_entry_return)
        self.entry.bind("<Shift-Return>", lambda e: None)
        self.entry.bind("<Control-Return>", self._on_entry_return)
        self.entry.bind("<FocusIn>", lambda e: composer.configure(highlightbackground=self.t["accent"]))
        self.entry.bind("<FocusOut>", lambda e: composer.configure(highlightbackground=self.t["border_strong"]))

        btns = tk.Frame(input_row, bg=t["surface"])
        btns.pack(side="right", padx=(10, 0))
        self.mic_btn = self._make_button(btns, "Parler", self.listen_voice, kind="secondary")
        self.mic_btn.pack(side="left", padx=(0, 8))
        self.send_btn = self._make_button(btns, "Envoyer", self.send_message, kind="primary")
        self.send_btn.pack(side="left")

        self.composer_hint = tk.Label(composer, text="Astuce : « Ouvre notepad », « Trouve CV », « Crée une note… », « Rappelle-moi demain à 9h… »", bg=t["surface"], fg=t["subtle"], font=(FONT, 8), anchor="w")
        self.composer_hint.pack(fill="x", padx=14, pady=(0, 10))

        # Empty state / initial message
        if not self.messages:
            self.messages.append({
                "role": "assistant",
                "text": "Bonjour, je suis Vaniva.\nJe peux t'aider avec tes notes, rappels, fichiers, applications locales et tes questions du quotidien.",
                "time": datetime.now().strftime("%H:%M"),
            })
        self._render_messages()

    def _on_chat_canvas_configure(self, event):
        self.chat_canvas.itemconfigure(self.messages_window, width=event.width)

    def _on_mousewheel(self, event):
        # Only scroll chat when visible
        if getattr(self, "current_screen", None) != "assistant":
            return
        try:
            self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass
        return "break"

    def _on_entry_return(self, event):
        if event.state & 0x0001:  # Shift
            return None
        self.send_message()
        return "break"

    def _scroll_chat_bottom(self):
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)

    def _render_messages(self):
        t = self.t
        for w in self.messages_frame.winfo_children():
            w.destroy()
        if not self.messages:
            empty = tk.Frame(self.messages_frame, bg=t["surface"])
            empty.pack(fill="both", expand=True, pady=80)
            tk.Label(empty, text="Commence une conversation", bg=t["surface"], fg=t["text"], font=(FONT, 16, "bold")).pack()
            tk.Label(empty, text="Demande l'heure, la météo, crée une note, ou ouvre une application.", bg=t["surface"], fg=t["muted"], font=self.font_body).pack(pady=(8, 0))
            return
        for m in self.messages:
            self._render_message(m)
        self._scroll_chat_bottom()

    def _render_message(self, m: dict):
        t = self.t
        role = m.get("role", "assistant")
        is_user = role == "user"
        row = tk.Frame(self.messages_frame, bg=t["surface"])
        row.pack(fill="x", padx=18, pady=8)

        side = "right" if is_user else "left"
        anchor = "e" if is_user else "w"
        bubble_bg = t["user_bubble"] if is_user else t["assistant_bubble"]
        bubble_fg = t["user_bubble_fg"] if is_user else t["assistant_bubble_fg"]
        border = t["border_strong"] if is_user else t["border"]

        # Avatar/label
        meta_row = tk.Frame(row, bg=t["surface"])
        meta_row.pack(fill="x")
        if is_user:
            tk.Label(meta_row, text="Vous", bg=t["surface"], fg=t["subtle"], font=self.font_msg_meta).pack(side="right", padx=4)
        else:
            badge = tk.Label(meta_row, text="V", bg=t["lavender"], fg=t["text"], font=(FONT, 8, "bold"), padx=6, pady=2)
            badge.pack(side="left", padx=(2, 8))
            tk.Label(meta_row, text="Vaniva", bg=t["surface"], fg=t["subtle"], font=self.font_msg_meta).pack(side="left")

        bubble_wrap = tk.Frame(row, bg=t["surface"])
        bubble_wrap.pack(fill="x")
        bubble = tk.Frame(bubble_wrap, bg=bubble_bg, highlightbackground=border, highlightthickness=1, padx=14, pady=10)
        if is_user:
            bubble.pack(side="right", anchor="e", padx=(120, 0))
        else:
            bubble.pack(side="left", anchor="w", padx=(0, 120))

        msg_label = tk.Label(bubble, text=m.get("text", ""), bg=bubble_bg, fg=bubble_fg, font=self.font_msg, justify="left", wraplength=560, anchor="w")
        msg_label.pack(anchor="w")

        time_text = m.get("time", "")
        if m.get("status") == "error":
            time_text = f"{time_text} • erreur".strip(" •")
        tk.Label(bubble, text=time_text, bg=bubble_bg, fg=t["subtle"], font=self.font_msg_meta).pack(anchor="e" if is_user else "w", pady=(6, 0))

    def _append_message(self, role: str, text: str, status: str = "ok"):
        self.messages.append({"role": role, "text": text, "time": datetime.now().strftime("%H:%M"), "status": status})
        self._render_messages()

    def _set_typing(self, on: bool):
        self.typing = on
        if on:
            self.typing_frame.pack(fill="x", anchor="w")
            self.chat_status_chip.configure(text="En cours…", bg=self.t["pink_soft"], fg=self.t["muted"])
        else:
            self.typing_frame.pack_forget()
            self.chat_status_chip.configure(text="Prête" if self.connected else "Hors ligne", bg=self.t["lavender_soft"], fg=self.t["muted"])

    def _animate_typing(self):
        if getattr(self, "typing", False) and hasattr(self, "typing_dots"):
            self.typing_phase = (self.typing_phase + 1) % 4
            self.typing_dots.configure(text="." * self.typing_phase)
        self.after(350, self._animate_typing)


    # ---------- NOTES ----------
    def _build_notes_screen(self):
        t = self.t
        f = tk.Frame(self.main, bg=t["canvas"])
        self.screens["notes"] = f
        self._section_header(f, "Notes", "Capturez vos idées et informations importantes. Les notes sont enregistrées localement dans Vaniva.")

        # Create card
        outer, card = self._card(f, padx=32, pady=8)
        outer.pack(fill="x", padx=32, pady=(8, 10))
        top = tk.Frame(card, bg=t["surface"])
        top.pack(fill="x", padx=18, pady=(16, 6))
        tk.Label(top, text="Nouvelle note", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(side="left")
        tk.Label(top, text="Titre requis", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(side="right")

        form = tk.Frame(card, bg=t["surface"])
        form.pack(fill="x", padx=18, pady=(0, 16))
        tk.Label(form, text="Titre", bg=t["surface"], fg=t["muted"], font=self.font_small).pack(anchor="w")
        self.note_title = tk.Entry(form, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.note_title.pack(fill="x", ipady=8, pady=(4, 10))
        tk.Label(form, text="Contenu", bg=t["surface"], fg=t["muted"], font=self.font_small).pack(anchor="w")
        self.note_content = tk.Text(form, height=4, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"], wrap="word", padx=8, pady=8)
        self.note_content.pack(fill="x", pady=(4, 10))
        actions = tk.Frame(form, bg=t["surface"])
        actions.pack(fill="x")
        self._make_button(actions, "Enregistrer la note", self.create_note, kind="primary").pack(side="left")
        self._make_button(actions, "Effacer", self._clear_note_form, kind="ghost").pack(side="left", padx=8)

        # List
        list_outer, list_card = self._card(f, padx=32, pady=0)
        list_outer.pack(fill="both", expand=True, padx=32, pady=(6, 24))
        head = tk.Frame(list_card, bg=t["surface"])
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Vos notes", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(side="left")
        self._make_button(head, "Rafraîchir", self.refresh_notes, kind="ghost").pack(side="right")
        self.notes_count_label = tk.Label(head, text="", bg=t["surface"], fg=t["subtle"], font=self.font_small)
        self.notes_count_label.pack(side="right", padx=12)

        self.notes_container = tk.Frame(list_card, bg=t["surface"])
        self.notes_container.pack(fill="both", expand=True, padx=18, pady=(0, 16))

    def _clear_note_form(self):
        self.note_title.delete(0, "end")
        self.note_content.delete("1.0", "end")

    def _render_notes(self):
        t = self.t
        for w in self.notes_container.winfo_children():
            w.destroy()
        if not self.note_items:
            tk.Label(self.notes_container, text="Aucune note pour le moment.", bg=t["surface"], fg=t["muted"], font=self.font_body).pack(anchor="w", pady=10)
            tk.Label(self.notes_container, text="Crée une note ici ou demande à Vaniva dans l'Assistant.", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(anchor="w")
            return
        for n in self.note_items:
            row = tk.Frame(self.notes_container, bg=t["surface_alt"], highlightbackground=t["border"], highlightthickness=1, padx=12, pady=10)
            row.pack(fill="x", pady=5)
            top = tk.Frame(row, bg=t["surface_alt"])
            top.pack(fill="x")
            tk.Label(top, text=n.get("title", "Sans titre"), bg=t["surface_alt"], fg=t["text"], font=self.font_body_bold).pack(side="left")
            tk.Button(top, text="Supprimer", command=lambda nid=n.get("id"): self.delete_note(nid), bg=t["surface_alt"], fg=t["danger"], bd=0, font=self.font_small, cursor="hand2", activebackground=t["surface_alt"], activeforeground=t["danger"]).pack(side="right")
            content = (n.get("content") or "").strip()
            if content:
                preview = content if len(content) <= 140 else content[:140] + "…"
                tk.Label(row, text=preview, bg=t["surface_alt"], fg=t["muted"], font=self.font_small, wraplength=760, justify="left").pack(anchor="w", pady=(6, 0))
            meta = (n.get("updated_at") or "")[:19].replace("T", " ")
            if meta:
                tk.Label(row, text=f"Mis à jour : {meta}", bg=t["surface_alt"], fg=t["subtle"], font=(FONT, 8)).pack(anchor="w", pady=(6, 0))

    # ---------- REMINDERS ----------
    def _build_reminders_screen(self):
        t = self.t
        f = tk.Frame(self.main, bg=t["canvas"])
        self.screens["reminders"] = f
        self._section_header(f, "Reminders", "Planifie des rappels. Ils sont enregistrés localement. Les notifications système automatiques seront ajoutées dans la phase native.")

        outer, card = self._card(f, padx=32, pady=8)
        outer.pack(fill="x", padx=32, pady=(8, 10))
        tk.Label(card, text="Nouveau rappel", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(anchor="w", padx=18, pady=(16, 8))
        form = tk.Frame(card, bg=t["surface"])
        form.pack(fill="x", padx=18, pady=(0, 16))
        tk.Label(form, text="Titre", bg=t["surface"], fg=t["muted"], font=self.font_small).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Date et heure (YYYY-MM-DD HH:MM)", bg=t["surface"], fg=t["muted"], font=self.font_small).grid(row=0, column=1, sticky="w")
        self.rem_title = tk.Entry(form, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.rem_title.grid(row=1, column=0, sticky="ew", padx=(0, 10), ipady=8, pady=(4, 10))
        self.rem_when = tk.Entry(form, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.rem_when.grid(row=1, column=1, sticky="ew", ipady=8, pady=(4, 10))
        self.rem_when.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
        form.columnconfigure(0, weight=3)
        form.columnconfigure(1, weight=2)
        self._make_button(form, "Créer le rappel", self.create_reminder, kind="primary").grid(row=2, column=0, sticky="w")

        list_outer, list_card = self._card(f)
        list_outer.pack(fill="both", expand=True, padx=32, pady=(6, 24))
        head = tk.Frame(list_card, bg=t["surface"])
        head.pack(fill="x", padx=18, pady=(16, 8))
        tk.Label(head, text="Vos rappels", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(side="left")
        self._make_button(head, "Rafraîchir", self.refresh_reminders, kind="ghost").pack(side="right")
        self.reminders_count_label = tk.Label(head, text="", bg=t["surface"], fg=t["subtle"], font=self.font_small)
        self.reminders_count_label.pack(side="right", padx=12)
        self.reminders_container = tk.Frame(list_card, bg=t["surface"])
        self.reminders_container.pack(fill="both", expand=True, padx=18, pady=(0, 16))

    def _render_reminders(self):
        t = self.t
        for w in self.reminders_container.winfo_children():
            w.destroy()
        if not self.reminder_items:
            tk.Label(self.reminders_container, text="Aucun rappel pour le moment.", bg=t["surface"], fg=t["muted"], font=self.font_body).pack(anchor="w", pady=10)
            tk.Label(self.reminders_container, text="Ajoute un rappel avec un titre et une date/heure.", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(anchor="w")
            return
        for r in self.reminder_items:
            row = tk.Frame(self.reminders_container, bg=t["surface_alt"], highlightbackground=t["border"], highlightthickness=1, padx=12, pady=10)
            row.pack(fill="x", pady=5)
            top = tk.Frame(row, bg=t["surface_alt"])
            top.pack(fill="x")
            tk.Label(top, text=r.get("title", "Rappel"), bg=t["surface_alt"], fg=t["text"], font=self.font_body_bold).pack(side="left")
            status = r.get("status", "scheduled")
            status_bg = t["lavender_soft"] if status == "scheduled" else t["surface"]
            status_fg = t["muted"] if status == "scheduled" else t["subtle"]
            tk.Label(top, text=status, bg=status_bg, fg=status_fg, font=(FONT, 8), padx=8, pady=2).pack(side="left", padx=10)
            if status != "cancelled":
                btns = tk.Frame(top, bg=t["surface_alt"]) 
                btns.pack(side="right")
                if status == "scheduled":
                    tk.Button(btns, text="Terminé", command=lambda rid=r.get("id"): self.complete_reminder(rid), bg=t["surface_alt"], fg=t["success"], bd=0, font=self.font_small, cursor="hand2", activebackground=t["surface_alt"]).pack(side="left", padx=(0,8))
                tk.Button(btns, text="Annuler", command=lambda rid=r.get("id"): self.cancel_reminder(rid), bg=t["surface_alt"], fg=t["danger"], bd=0, font=self.font_small, cursor="hand2", activebackground=t["surface_alt"]).pack(side="left")
            when = str(r.get("due_at", ""))[:19].replace("T", " ")
            tk.Label(row, text=f"Échéance : {when}", bg=t["surface_alt"], fg=t["muted"], font=self.font_small).pack(anchor="w", pady=(6, 0))


    # ---------- FILES & APPS ----------
    def _build_tools_screen(self):
        t = self.t
        f = tk.Frame(self.main, bg=t["canvas"])
        self.screens["tools"] = f
        self._section_header(f, "Files & Apps", "Actions locales réelles sur Windows. La recherche de fichiers est limitée aux dossiers autorisés pour des raisons de sécurité.")

        outer, card = self._card(f)
        outer.pack(fill="x", padx=32, pady=(8, 10))
        tk.Label(card, text="Ouvrir une application, un lien ou un chemin", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(anchor="w", padx=18, pady=(16, 6))
        tk.Label(card, text="Exemples : notepad, calculator, https://google.com, C:\\Users\\...", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(anchor="w", padx=18)
        row = tk.Frame(card, bg=t["surface"])
        row.pack(fill="x", padx=18, pady=(10, 16))
        self.open_target_entry = tk.Entry(row, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.open_target_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.open_target_entry.bind("<Return>", lambda e: self.do_open_target())
        self._make_button(row, "Ouvrir", self.do_open_target, kind="primary").pack(side="left", padx=(10, 0))

        outer2, card2 = self._card(f)
        outer2.pack(fill="both", expand=True, padx=32, pady=(6, 24))
        top = tk.Frame(card2, bg=t["surface"])
        top.pack(fill="x", padx=18, pady=(16, 6))
        tk.Label(top, text="Rechercher un fichier", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(side="left")
        tk.Label(top, text="Dossiers autorisés : Desktop, Documents, Downloads, OneDrive", bg=t["surface"], fg=t["subtle"], font=self.font_small).pack(side="right")
        row2 = tk.Frame(card2, bg=t["surface"])
        row2.pack(fill="x", padx=18, pady=(8, 10))
        self.find_entry = tk.Entry(row2, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.find_entry.pack(side="left", fill="x", expand=True, ipady=8)
        self.find_entry.bind("<Return>", lambda e: self.do_find_files())
        self._make_button(row2, "Rechercher", self.do_find_files, kind="secondary").pack(side="left", padx=(10, 8))
        self._make_button(row2, "Ouvrir la sélection", self.open_selected_file, kind="ghost").pack(side="left")

        self.files_status = tk.Label(card2, text="Aucune recherche lancée.", bg=t["surface"], fg=t["subtle"], font=self.font_small)
        self.files_status.pack(anchor="w", padx=18, pady=(0, 8))

        list_wrap = tk.Frame(card2, bg=t["surface"])
        list_wrap.pack(fill="both", expand=True, padx=18, pady=(0, 16))
        self.files_list = tk.Listbox(list_wrap, bd=0, font=(FONT, 9), bg=t["surface_alt"], fg=t["text"], selectbackground=t["lavender"], selectforeground=t["text"], highlightthickness=1, highlightbackground=t["border"], activestyle="none")
        files_scroll = tk.Scrollbar(list_wrap, orient="vertical", command=self.files_list.yview)
        self.files_list.configure(yscrollcommand=files_scroll.set)
        files_scroll.pack(side="right", fill="y")
        self.files_list.pack(side="left", fill="both", expand=True)
        self.files_list.bind("<Double-Button-1>", lambda e: self.open_selected_file())

    # ---------- SETTINGS ----------
    def _build_settings_screen(self):
        t = self.t
        f = tk.Frame(self.main, bg=t["canvas"])
        self.screens["settings"] = f
        self._section_header(f, "Settings", "État local de Vaniva, configuration et informations utiles. Les secrets ne sont jamais affichés.")

        outer, card = self._card(f)
        outer.pack(fill="both", expand=True, padx=32, pady=(8, 24))

        # Quick info cards
        info_row = tk.Frame(card, bg=t["surface"])
        info_row.pack(fill="x", padx=18, pady=(18, 10))
        self.info_cards = {}
        for key, title in [("backend", "Backend"), ("voice", "Voix"), ("mode", "Mode IA")]:
            box = tk.Frame(info_row, bg=t["surface_alt"], highlightbackground=t["border"], highlightthickness=1, padx=14, pady=12)
            box.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Label(box, text=title, bg=t["surface_alt"], fg=t["subtle"], font=self.font_small).pack(anchor="w")
            val = tk.Label(box, text="—", bg=t["surface_alt"], fg=t["text"], font=self.font_body_bold, wraplength=220, justify="left")
            val.pack(anchor="w", pady=(6, 0))
            self.info_cards[key] = val

        actions = tk.Frame(card, bg=t["surface"])
        actions.pack(fill="x", padx=18, pady=(0, 10))
        self._make_button(actions, "Vérifier la connexion", self._startup_check, kind="secondary").pack(side="left")
        self._make_button(actions, "Ouvrir la doc API", lambda: webbrowser.open(f"{BASE_URL}/docs"), kind="ghost").pack(side="left", padx=8)
        self._make_button(actions, "Copier l'URL backend", self._copy_backend_url, kind="ghost").pack(side="left")
        self._make_button(actions, "Ouvrir le dossier", self._open_project_folder, kind="ghost").pack(side="left", padx=8)

        # AI config
        tk.Label(card, text="Configuration IA (clé API)", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(anchor="w", padx=18, pady=(10, 4))
        self.api_key_status_label = tk.Label(card, text="", bg=t["surface"], fg=t["subtle"], font=self.font_small, wraplength=820, justify="left")
        self.api_key_status_label.pack(anchor="w", padx=18, pady=(0, 8))
        form = tk.Frame(card, bg=t["surface"])
        form.pack(fill="x", padx=18, pady=(0, 6))
        tk.Label(form, text="VANIVA_AI_API_KEY", bg=t["surface"], fg=t["muted"], font=self.font_small).grid(row=0, column=0, sticky="w")
        tk.Label(form, text="Modèle", bg=t["surface"], fg=t["muted"], font=self.font_small).grid(row=0, column=1, sticky="w")
        self.api_key_entry = tk.Entry(form, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"], show="•")
        self.api_key_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10), ipady=8, pady=(4, 8))
        self.model_entry = tk.Entry(form, font=self.font_body, bg=t["input_bg"], fg=t["text"], relief="flat", highlightthickness=1, highlightbackground=t["entry_border"], highlightcolor=t["focus"], insertbackground=t["text"])
        self.model_entry.grid(row=1, column=1, sticky="ew", ipady=8, pady=(4, 8))
        form.columnconfigure(0, weight=3)
        form.columnconfigure(1, weight=1)
        btn_row = tk.Frame(card, bg=t["surface"])
        btn_row.pack(fill="x", padx=18, pady=(0, 10))
        self._make_button(btn_row, "Enregistrer la clé API", self._save_api_settings, kind="primary").pack(side="left")
        self._make_button(btn_row, "Afficher/Masquer", self._toggle_api_key_visibility, kind="ghost").pack(side="left", padx=8)
        self._make_button(btn_row, "Ouvrir .env", self._open_env_file, kind="ghost").pack(side="left")
        self._make_button(btn_row, "Supprimer la clé", self._clear_api_key, kind="danger").pack(side="left", padx=8)

        tk.Label(card, text="Détails de configuration", bg=t["surface"], fg=t["text"], font=self.font_body_bold).pack(anchor="w", padx=18, pady=(10, 6))
        self.settings_text = tk.Text(card, wrap="word", bd=0, padx=14, pady=14, bg=t["surface_alt"], fg=t["text"], font=self.font_mono, highlightthickness=1, highlightbackground=t["border"], height=12)
        self.settings_text.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        self._load_env_settings()
        self.refresh_settings()

    def _copy_backend_url(self):
        self.clipboard_clear()
        self.clipboard_append(BASE_URL)
        self.toast.show("URL backend copiée.")

    def _project_root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    def _open_project_folder(self):
        try:
            os.startfile(str(self._project_root()))  # type: ignore[attr-defined]
        except Exception:
            self.toast.show("Impossible d'ouvrir le dossier du projet.", "error")

    def _open_env_file(self):
        env = self._project_root() / ".env"
        if not env.exists():
            env.write_text((self._project_root() / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")
        try:
            os.startfile(str(env))  # type: ignore[attr-defined]
        except Exception:
            self.toast.show("Impossible d'ouvrir .env.", "error")

    def _load_env_settings(self):
        env = self._project_root() / ".env"
        key = ""
        model = os.getenv("VANIVA_AI_MODEL", "gpt-4o-mini")
        if env.exists():
            for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
                if line.startswith("VANIVA_AI_API_KEY="):
                    key = line.split("=", 1)[1].strip()
                if line.startswith("VANIVA_AI_MODEL="):
                    model = line.split("=", 1)[1].strip() or model
        self.model_entry.delete(0, "end")
        self.model_entry.insert(0, model)
        # Don't prefill the actual key into the visible UI; show placeholder status only.
        self._env_key_present = bool(key)
        self.api_key_entry.delete(0, "end")
        if key:
            self.api_key_entry.insert(0, "")

    def _toggle_api_key_visibility(self):
        self.api_key_entry.configure(show="" if self.api_key_entry.cget("show") == "•" else "•")

    def _save_api_settings(self):
        env = self._project_root() / ".env"
        example = self._project_root() / ".env.example"
        if not env.exists() and example.exists():
            env.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
        lines = env.read_text(encoding="utf-8", errors="ignore").splitlines() if env.exists() else []
        new_key = self.api_key_entry.get().strip()
        new_model = self.model_entry.get().strip() or "gpt-4o-mini"
        def upsert(lines_list, name, value):
            found = False
            out = []
            for line in lines_list:
                if line.startswith(name + "="):
                    out.append(f"{name}={value}")
                    found = True
                else:
                    out.append(line)
            if not found:
                out.append(f"{name}={value}")
            return out
        if new_key:
            lines = upsert(lines, "VANIVA_AI_API_KEY", new_key)
            self._env_key_present = True
        lines = upsert(lines, "VANIVA_AI_MODEL", new_model)
        env.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
        if new_key:
            self.api_key_entry.delete(0, "end")
        self.toast.show("Configuration enregistrée dans .env. Redémarre le backend pour appliquer la clé.", "success", 4500)
        self.refresh_settings()

    def _clear_api_key(self):
        env = self._project_root() / ".env"
        if not env.exists():
            return
        lines = env.read_text(encoding="utf-8", errors="ignore").splitlines()
        out = []
        found = False
        for line in lines:
            if line.startswith("VANIVA_AI_API_KEY="):
                out.append("VANIVA_AI_API_KEY=")
                found = True
            else:
                out.append(line)
        if not found:
            out.append("VANIVA_AI_API_KEY=")
        env.write_text("\n".join(out).strip() + "\n", encoding="utf-8")
        self.api_key_entry.delete(0, "end")
        self._env_key_present = False
        self.toast.show("Clé API supprimée de .env. Redémarre le backend.", "success")
        self.refresh_settings()

    # ---------- NAV / STATE ----------
    def show_screen(self, name, refresh=True):
        self.current_screen = name
        for f in self.screens.values():
            f.pack_forget()
        self.screens[name].pack(fill="both", expand=True)
        self._refresh_nav_styles()
        if not refresh:
            return
        if name == "notes":
            self.refresh_notes()
        elif name == "reminders":
            self.refresh_reminders()
        elif name == "settings":
            self.refresh_settings()

    def _startup_check(self):
        def run():
            try:
                self.api.health()
                self.ui_queue.put(("status", (True, f"Connecté à {DEFAULT_HOST}:{DEFAULT_PORT}")))
            except Exception:
                self.ui_queue.put(("status", (False, "Backend non disponible. Lance run_backend.bat.")))
        threading.Thread(target=run, daemon=True).start()

    def _schedule_health_poll(self):
        self._startup_check()
        self.after(15000, self._schedule_health_poll)

    def _schedule_reminder_poll(self):
        self._check_due_reminders()
        self.after(30000, self._schedule_reminder_poll)

    def _check_due_reminders(self):
        def run():
            try:
                due = self.api.due_reminders()
                for r in due:
                    self.ui_queue.put(("reminder_due", r))
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

    def _set_status(self, ok: bool, text: str | None = None):
        self.connected = ok
        if text:
            self.status_var.set(text)
            self._pending_status_text = text
        self._draw_status_dot(ok)
        if hasattr(self, "chat_status_chip"):
            if not getattr(self, "typing", False):
                self.chat_status_chip.configure(text="Prête" if ok else "Hors ligne")

    # ---------- ACTIONS ----------
    def send_message(self):
        msg = self.entry.get("1.0", "end").strip()
        if not msg or self.busy:
            return
        self.entry.delete("1.0", "end")
        self._append_message("user", msg)
        self.busy = True
        self._set_typing(True)
        self.send_btn.configure(state="disabled")
        threading.Thread(target=self._chat_worker, args=(msg,), daemon=True).start()

    def _chat_worker(self, msg: str):
        try:
            res = self.api.chat(msg, conversation_id=self.conversation_id)
            self.conversation_id = res.get("conversation_id")
            reply = res.get("reply", "")
            actions = res.get("actions", [])
            local_notes = []
            for a in actions:
                if not a.get("ok"):
                    continue
                if a.get("action") == "open_target":
                    target = (a.get("data") or {}).get("target")
                    if target:
                        ok, m = self.actions.open_target(target)
                        local_notes.append(("✓ " if ok else "⚠ ") + m)
                elif a.get("action") == "find_file":
                    query = (a.get("data") or {}).get("query")
                    if query:
                        found = self.actions.find_files(query)
                        if found:
                            local_notes.append(f"✓ {len(found)} fichier(s) trouvé(s). Ouvre l'onglet Files & Apps pour les voir.")
                            self.ui_queue.put(("files", found))
                        else:
                            local_notes.append("⚠ Aucun fichier trouvé dans les dossiers autorisés.")
            if local_notes:
                reply = (reply + "\n\n" + "\n".join(local_notes)).strip()
            self.ui_queue.put(("chat", reply))
            # refresh data screens if relevant
            if any(a.get("action") in ("create_note", "create_reminder") for a in actions):
                self.ui_queue.put(("refresh_data", None))
        except Exception as e:
            msg = str(e)
            if "ConnectError" in msg or "Connection" in msg or "10061" in msg:
                friendly = "Je n'arrive pas à joindre le backend local. Lance run_backend.bat puis réessaie."
            else:
                friendly = "Une erreur est survenue lors du traitement de ta demande. Vérifie la connexion backend."
            self.ui_queue.put(("chat_error", friendly))
        finally:
            self.ui_queue.put(("busy_done", None))

    def listen_voice(self):
        if not self.voice.can_listen:
            self.toast.show("Reconnaissance vocale indisponible. Installe SpeechRecognition et PyAudio.", "error")
            return
        if self.busy:
            return
        self.busy = True
        self.send_btn.configure(state="disabled")
        self.mic_btn.configure(text="Écoute...")
        self.chat_status_chip.configure(text="Écoute…", bg=self.t["pink_soft"], fg=self.t["muted"])
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self):
        ok, text = self.voice.listen_once(language="fr-FR")
        if ok:
            self.ui_queue.put(("heard", text))
        else:
            err = str(text)
            if "UnknownValueError" in err or "not understood" in err.lower():
                friendly = "Je n'ai pas compris. Réessaie en parlant distinctement."
            elif "timeout" in err.lower() or "WaitTimeoutError" in err:
                friendly = "Aucune voix détectée. Réessaie quand tu es prêt."
            else:
                friendly = "Le micro n'a pas pu être utilisé. Vérifie les permissions Windows."
            self.ui_queue.put(("chat_error", friendly))
            self.ui_queue.put(("busy_done", None))

    def create_note(self):
        title = self.note_title.get().strip()
        content = self.note_content.get("1.0", "end").strip()
        if not title:
            self.toast.show("Le titre de la note est requis.", "error")
            return
        try:
            self.api.create_note(title, content)
            self._clear_note_form()
            self.refresh_notes()
            self.toast.show(f"Note « {title} » enregistrée.", "success")
        except Exception:
            self.toast.show("Impossible d'enregistrer la note. Vérifie le backend.", "error")

    def delete_note(self, note_id: str | None):
        if not note_id:
            return
        if not messagebox.askyesno("Supprimer la note", "Supprimer cette note ?"):
            return
        try:
            self.api.delete_note(note_id)
            self.refresh_notes()
            self.toast.show("Note supprimée.", "success")
        except Exception:
            self.toast.show("Suppression impossible.", "error")

    def refresh_notes(self):
        try:
            self.note_items = self.api.list_notes()
            self._render_notes()
            n = len(self.note_items)
            self.notes_count_label.configure(text=f"{n} note{'s' if n != 1 else ''}")
        except Exception:
            self.note_items = []
            self._render_notes()
            self.notes_count_label.configure(text="Indisponible")

    def create_reminder(self):
        title = self.rem_title.get().strip()
        when = self.rem_when.get().strip()
        if not title or not when:
            self.toast.show("Titre et date/heure requis.", "error")
            return
        try:
            dt = datetime.strptime(when, "%Y-%m-%d %H:%M")
            self.api.create_reminder(title, dt.isoformat())
            self.rem_title.delete(0, "end")
            self.rem_when.delete(0, "end")
            self.rem_when.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M"))
            self.refresh_reminders()
            self.toast.show(f"Rappel « {title} » créé.", "success")
        except ValueError:
            self.toast.show("Format invalide. Utilise YYYY-MM-DD HH:MM.", "error")
        except Exception:
            self.toast.show("Impossible de créer le rappel. Vérifie le backend.", "error")

    def cancel_reminder(self, reminder_id: str | None):
        if not reminder_id:
            return
        try:
            self.api.cancel_reminder(reminder_id)
            self.refresh_reminders()
            self.toast.show("Rappel annulé.", "success")
        except Exception:
            self.toast.show("Impossible d'annuler le rappel.", "error")

    def complete_reminder(self, reminder_id: str | None):
        if not reminder_id:
            return
        try:
            self.api.complete_reminder(reminder_id)
            self.refresh_reminders()
            self.toast.show("Rappel marqué comme terminé.", "success")
        except Exception:
            self.toast.show("Impossible de mettre à jour le rappel.", "error")

    def refresh_reminders(self):
        try:
            self.reminder_items = self.api.list_reminders()
            self._render_reminders()
            n = len(self.reminder_items)
            self.reminders_count_label.configure(text=f"{n} rappel{'s' if n != 1 else ''}")
        except Exception:
            self.reminder_items = []
            self._render_reminders()
            self.reminders_count_label.configure(text="Indisponible")

    def do_open_target(self):
        target = self.open_target_entry.get().strip()
        if not target:
            self.toast.show("Indique une application, un lien ou un chemin.", "error")
            return
        ok, msg = self.actions.open_target(target)
        self.toast.show(msg, "success" if ok else "error")

    def do_find_files(self):
        q = self.find_entry.get().strip()
        if not q:
            self.toast.show("Entre un nom de fichier à chercher.", "error")
            return
        self.files_status.configure(text="Recherche en cours…")
        self.files_list.delete(0, "end")
        def run():
            results = self.actions.find_files(q)
            self.ui_queue.put(("files", results))
        threading.Thread(target=run, daemon=True).start()

    def open_selected_file(self):
        sel = self.files_list.curselection()
        if not sel:
            self.toast.show("Sélectionne un fichier dans la liste.", "error")
            return
        path = self.files_list.get(sel[0])
        if path.startswith("Aucun") or path.startswith("Recherche"):
            return
        ok, msg = self.actions.open_file(path)
        self.toast.show(msg, "success" if ok else "error")

    def refresh_settings(self):
        # Info cards
        self.info_cards["backend"].configure(text="Connecté" if self.connected else "Non connecté")
        voice = []
        voice.append("micro OK" if self.voice.can_listen else "micro indisponible")
        voice.append("TTS OK" if self.voice.can_speak else "TTS indisponible")
        self.info_cards["voice"].configure(text=" • ".join(voice))
        # detect AI mode by meta
        ai_mode = "Local (règles) / API si configurée"
        ai_configured = False
        try:
            meta = httpx.get(f"{BASE_URL}/api/meta", timeout=1.5).json()
            ai_configured = bool(meta.get("ai_configured"))
            ai_mode = "IA configurée" if ai_configured else "Mode local (règles)"
        except Exception:
            pass
        self.info_cards["mode"].configure(text=ai_mode)

        env_key_present = bool(getattr(self, "_env_key_present", False))
        if hasattr(self, 'api_key_status_label'):
            if env_key_present:
                self.api_key_status_label.configure(text="Une clé API est enregistrée dans .env (masquée). Pour la remplacer, colle une nouvelle clé puis Enregistrer. Redémarre le backend après changement.")
            else:
                self.api_key_status_label.configure(text="Aucune clé API enregistrée. Colle ta clé OpenAI-compatible puis Enregistrer. Sans clé, Vaniva reste en mode local (règles).")
        info = {
            "app": APP_NAME,
            "backend": BASE_URL,
            "connected": self.connected,
            "ai_configured_backend": ai_configured,
            "api_key_saved_in_env": env_key_present,
            "voice_listen_available": self.voice.can_listen,
            "voice_speak_available": self.voice.can_speak,
            "allowed_file_roots": [str(p) for p in self.actions.allowed_roots],
            "theme": self.theme_name,
            "data_dir": os.getenv("VANIVA_DATA_DIR", str(Path.cwd() / "data")),
            "notes": [
                "Les actions locales (ouvrir/rechercher fichiers) s'exécutent sur cet appareil.",
                "La recherche de fichiers est limitée aux dossiers autorisés.",
                "Le wake-word 'Hey Vaniva' n'est pas implémenté dans ce MVP.",
                "Les rappels sont persistés. Tant que l'app Vaniva est ouverte, les rappels dus déclenchent une notification locale.",
                "Le wake-word 'Hey Vaniva' n'est pas implémenté (pas de faux déclencheur).",
            ],
        }
        self.settings_text.configure(state="normal")
        self.settings_text.delete("1.0", "end")
        self.settings_text.insert("end", json.dumps(info, indent=2, ensure_ascii=False))
        self.settings_text.configure(state="disabled")

    # ---------- QUEUE / LOOP ----------
    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "chat":
                    self._set_typing(False)
                    self._append_message("assistant", payload)
                    if self.voice.can_speak and len(payload) < 500:
                        self.voice.speak(payload)
                elif kind == "chat_error":
                    self._set_typing(False)
                    self._append_message("assistant", payload, status="error")
                    self.toast.show("Problème de connexion ou de traitement.", "error")
                elif kind == "heard":
                    self.mic_btn.configure(text="Parler")
                    self._append_message("user", payload)
                    self._set_typing(True)
                    threading.Thread(target=self._chat_worker, args=(payload,), daemon=True).start()
                elif kind == "busy_done":
                    self.busy = False
                    self.send_btn.configure(state="normal")
                    self.mic_btn.configure(text="Parler")
                    if not self.typing:
                        pass
                elif kind == "files":
                    self.files_list.delete(0, "end")
                    if not payload:
                        self.files_list.insert("end", "Aucun fichier trouvé dans les dossiers autorisés.")
                        self.files_status.configure(text="Aucun résultat.")
                    else:
                        for p in payload:
                            self.files_list.insert("end", p)
                        self.files_status.configure(text=f"{len(payload)} résultat(s) trouvé(s). Double-clique pour ouvrir.")
                elif kind == "status":
                    ok, text = payload
                    self._set_status(ok, text)
                elif kind == "refresh_data":
                    try:
                        self.refresh_notes()
                        self.refresh_reminders()
                    except Exception:
                        pass
                elif kind == "reminder_due":
                    r = payload
                    title = r.get("title", "Rappel")
                    rid = r.get("id")
                    try:
                        if rid:
                            self.api.complete_reminder(rid)
                    except Exception:
                        pass
                    self.toast.show(f"Rappel : {title}", "success", 5000)
                    try:
                        notify_windows("Vaniva — Rappel", title)
                    except Exception:
                        pass
                    try:
                        # Keep in-app popup as fallback/confirmation
                        messagebox.showinfo("Vaniva — Rappel", f"Rappel : {title}")
                    except Exception:
                        pass
                    try:
                        self.refresh_reminders()
                    except Exception:
                        pass
        except queue.Empty:
            pass
        self.after(120, self._poll_queue)


if __name__ == "__main__":
    app = VanivaApp()
    app.mainloop()

