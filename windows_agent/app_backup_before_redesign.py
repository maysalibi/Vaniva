from __future__ import annotations
import os
import sys
import json
import threading
import queue
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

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

# Palette (design tokens)
TOKENS = {
    "cream": "#FFF8EE",
    "baby_pink": "#F6DCE5",
    "lavender": "#E6DFF5",
    "lavender_deep": "#D8C9EA",
    "text": "#2F2A33",
    "muted": "#6B6470",
    "white": "#FFFFFF",
    "danger": "#B85C5C",
    "success": "#5E8D6B",
}


def load_local_token() -> str | None:
    # token created by backend in data dir; also exposed by /api/meta on localhost for bootstrap.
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
        r = httpx.post(
            f"{BASE_URL}/api/chat",
            headers=self.headers(),
            json={"message": message, "conversation_id": conversation_id},
            timeout=60.0,
        )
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
        r = httpx.post(
            f"{BASE_URL}/api/notes",
            headers=self.headers(),
            json={"title": title, "content": content, "tags": []},
            timeout=20.0,
        )
        r.raise_for_status()
        return r.json()

    def list_reminders(self):
        self.refresh_token()
        r = httpx.get(f"{BASE_URL}/api/reminders", headers=self.headers(), timeout=20.0)
        r.raise_for_status()
        return r.json()

    def create_reminder(self, title: str, due_at_iso: str):
        self.refresh_token()
        r = httpx.post(
            f"{BASE_URL}/api/reminders",
            headers=self.headers(),
            json={"title": title, "due_at": due_at_iso, "timezone": str(datetime.now().astimezone().tzinfo)},
            timeout=20.0,
        )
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
            return False, "No target specified."
        if t.lower().startswith(("http://", "https://")):
            webbrowser.open(t)
            return True, f"Opened URL: {t}"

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
                return True, f"Opened: {p}"
            except Exception as e:
                return False, f"Failed to open {p}: {e}"

        if key in aliases:
            target_path = aliases[key]
            try:
                if target_path.endswith(":") or target_path.startswith("ms-"):
                    os.startfile(target_path)  # type: ignore[attr-defined]
                elif Path(target_path).exists():
                    os.startfile(target_path)  # type: ignore[attr-defined]
                else:
                    subprocess.Popen([target_path], shell=False)
                return True, f"Launched: {t}"
            except Exception as e:
                return False, f"Failed to launch {t}: {e}"

        try:
            os.startfile(t)  # type: ignore[attr-defined]
            return True, f"Launched: {t}"
        except Exception:
            pass

        for root in [
            Path(os.environ.get("ProgramFiles", "C:/Program Files")),
            Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")),
            Path.home() / "AppData/Local/Programs",
        ]:
            if not root.exists():
                continue
            try:
                for match in root.rglob("*.exe"):
                    name = match.stem.lower()
                    if name == key or key in name:
                        os.startfile(str(match))  # type: ignore[attr-defined]
                        return True, f"Launched: {match.name}"
            except Exception:
                continue
        return False, f"Could not find or launch '{t}'. Try a full path or install the app."

    def find_files(self, query: str, limit: int = 20) -> list[str]:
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
            return False, f"File not found: {path}"
        allowed = False
        for root in self.allowed_roots:
            try:
                p.resolve().relative_to(root.resolve())
                allowed = True
                break
            except Exception:
                continue
        if not allowed:
            return False, "Access denied: file is outside allowed folders."
        try:
            os.startfile(str(p))  # type: ignore[attr-defined]
            return True, f"Opened: {p.name}"
        except Exception as e:
            return False, f"Failed to open file: {e}"


class VoiceIO:
    def __init__(self):
        self.recognizer = sr.Recognizer() if sr else None
        self.tts_engine = None
        if pyttsx3:
            try:
                self.tts_engine = pyttsx3.init()
            except Exception:
                self.tts_engine = None

    @property
    def can_listen(self):
        return sr is not None

    @property
    def can_speak(self):
        return self.tts_engine is not None

    def listen_once(self, language: str = "fr-FR") -> tuple[bool, str]:
        if not self.recognizer:
            return False, "Speech recognition not installed."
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


class VanivaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Vaniva")
        self.geometry("980x680")
        self.minsize(860, 560)
        self.configure(bg=TOKENS["cream"])

        self.api = VanivaAPI()
        self.actions = LocalActions()
        self.voice = VoiceIO()
        self.conversation_id = None
        self.ui_queue: queue.Queue = queue.Queue()

        self._build_style()
        self._build_ui()
        self._poll_queue()
        self._startup_check()

    def _build_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=TOKENS["cream"])
        style.configure("Sidebar.TFrame", background=TOKENS["lavender"])
        style.configure("Card.TFrame", background=TOKENS["white"])
        style.configure("TLabel", background=TOKENS["cream"], foreground=TOKENS["text"], font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Georgia", 22, "bold"), foreground=TOKENS["text"], background=TOKENS["cream"])
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground=TOKENS["muted"], background=TOKENS["cream"])

    def _build_ui(self):
        root = ttk.Frame(self, style="TFrame")
        root.pack(fill="both", expand=True)

        sidebar = ttk.Frame(root, style="Sidebar.TFrame", width=220)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Label(sidebar, text="Vaniva", bg=TOKENS["lavender"], fg=TOKENS["text"], font=("Georgia", 24, "bold"))
        brand.pack(anchor="w", padx=20, pady=(24, 4))
        tag = tk.Label(sidebar, text="Your personal AI assistant", bg=TOKENS["lavender"], fg=TOKENS["muted"], font=("Segoe UI", 9))
        tag.pack(anchor="w", padx=20, pady=(0, 20))

        nav_items = [
            ("Assistant", self.show_assistant),
            ("Notes", self.show_notes),
            ("Reminders", self.show_reminders),
            ("Files & Apps", self.show_tools),
            ("Settings", self.show_settings),
        ]
        for label, cmd in nav_items:
            b = tk.Button(
                sidebar,
                text=label,
                command=cmd,
                anchor="w",
                bg=TOKENS["lavender"],
                fg=TOKENS["text"],
                activebackground=TOKENS["baby_pink"],
                activeforeground=TOKENS["text"],
                bd=0,
                padx=16,
                pady=10,
                font=("Segoe UI", 10),
            )
            b.pack(fill="x", padx=10, pady=2)

        self.status_var = tk.StringVar(value="Checking backend...")
        status = tk.Label(sidebar, textvariable=self.status_var, bg=TOKENS["lavender"], fg=TOKENS["muted"], wraplength=180, justify="left", font=("Segoe UI", 9))
        status.pack(side="bottom", anchor="w", padx=20, pady=20)

        self.main = ttk.Frame(root, style="TFrame")
        self.main.pack(side="left", fill="both", expand=True)

        self.screens: dict[str, ttk.Frame] = {}
        self._build_assistant_screen()
        self._build_notes_screen()
        self._build_reminders_screen()
        self._build_tools_screen()
        self._build_settings_screen()
        self.show_assistant()

    def _clear_main(self):
        for w in self.main.winfo_children():
            w.pack_forget()

    def _build_assistant_screen(self):
        f = ttk.Frame(self.main, style="TFrame")
        self.screens["assistant"] = f
        header = ttk.Frame(f, style="TFrame")
        header.pack(fill="x", padx=24, pady=(24, 8))
        ttk.Label(header, text="Assistant", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Parle ou écris à Vaniva. Les actions locales (ouvrir, chercher) sont exécutées sur cet appareil.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(4, 0))

        chat_card = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        chat_card.pack(fill="both", expand=True, padx=24, pady=12)

        self.chat_log = tk.Text(chat_card, wrap="word", bg=TOKENS["white"], fg=TOKENS["text"], bd=0, padx=14, pady=14, font=("Segoe UI", 10))
        self.chat_log.pack(fill="both", expand=True)
        self.chat_log.insert("end", "Vaniva: Bonjour, je suis Vaniva. Comment puis-je t'aider ?\n\n")
        self.chat_log.configure(state="disabled")

        input_row = tk.Frame(f, bg=TOKENS["cream"])
        input_row.pack(fill="x", padx=24, pady=(0, 24))
        self.entry = tk.Entry(input_row, font=("Segoe UI", 11), bg=TOKENS["white"], fg=TOKENS["text"], relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self.entry.bind("<Return>", lambda e: self.send_message())

        tk.Button(input_row, text="Envoyer", command=self.send_message, bg=TOKENS["lavender_deep"], fg=TOKENS["text"], bd=0, padx=14, pady=8, font=("Segoe UI", 10, "bold")).pack(side="left")
        tk.Button(input_row, text="Parler", command=self.listen_voice, bg=TOKENS["baby_pink"], fg=TOKENS["text"], bd=0, padx=14, pady=8, font=("Segoe UI", 10)).pack(side="left", padx=(8, 0))

    def _build_notes_screen(self):
        f = ttk.Frame(self.main, style="TFrame")
        self.screens["notes"] = f
        header = ttk.Frame(f, style="TFrame")
        header.pack(fill="x", padx=24, pady=(24, 8))
        ttk.Label(header, text="Notes", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Notes locales persistées via le backend Vaniva.", style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))

        form = tk.Frame(f, bg=TOKENS["cream"])
        form.pack(fill="x", padx=24, pady=8)
        tk.Label(form, text="Titre", bg=TOKENS["cream"], fg=TOKENS["text"]).grid(row=0, column=0, sticky="w")
        self.note_title = tk.Entry(form, font=("Segoe UI", 10), bg=TOKENS["white"], fg=TOKENS["text"])
        self.note_title.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        tk.Label(form, text="Contenu", bg=TOKENS["cream"], fg=TOKENS["text"]).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.note_content = tk.Text(form, height=5, font=("Segoe UI", 10), bg=TOKENS["white"], fg=TOKENS["text"])
        self.note_content.grid(row=3, column=0, sticky="ew", padx=(0, 8))
        form.columnconfigure(0, weight=1)
        tk.Button(form, text="Enregistrer la note", command=self.create_note, bg=TOKENS["lavender_deep"], fg=TOKENS["text"], bd=0, padx=12, pady=8).grid(row=4, column=0, sticky="w", pady=8)

        list_card = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        list_card.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        top = tk.Frame(list_card, bg=TOKENS["white"])
        top.pack(fill="x", padx=10, pady=10)
        tk.Label(top, text="Notes enregistrées", bg=TOKENS["white"], fg=TOKENS["text"], font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Button(top, text="Rafraîchir", command=self.refresh_notes, bg=TOKENS["baby_pink"], fg=TOKENS["text"], bd=0, padx=10, pady=6).pack(side="right")
        self.notes_list = tk.Listbox(list_card, bd=0, font=("Segoe UI", 10), bg=TOKENS["white"], fg=TOKENS["text"], selectbackground=TOKENS["lavender"])
        self.notes_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_reminders_screen(self):
        f = ttk.Frame(self.main, style="TFrame")
        self.screens["reminders"] = f
        header = ttk.Frame(f, style="TFrame")
        header.pack(fill="x", padx=24, pady=(24, 8))
        ttk.Label(header, text="Reminders", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Rappels persistés localement (planification/notifications OS: en cours d'intégration native).", style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))

        form = tk.Frame(f, bg=TOKENS["cream"])
        form.pack(fill="x", padx=24, pady=8)
        tk.Label(form, text="Titre", bg=TOKENS["cream"], fg=TOKENS["text"]).grid(row=0, column=0, sticky="w")
        self.rem_title = tk.Entry(form, font=("Segoe UI", 10), bg=TOKENS["white"])
        self.rem_title.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        tk.Label(form, text="Quand (YYYY-MM-DD HH:MM)", bg=TOKENS["cream"], fg=TOKENS["text"]).grid(row=0, column=1, sticky="w")
        self.rem_when = tk.Entry(form, font=("Segoe UI", 10), bg=TOKENS["white"])
        self.rem_when.grid(row=1, column=1, sticky="ew")
        form.columnconfigure(0, weight=2)
        form.columnconfigure(1, weight=1)
        tk.Button(form, text="Créer rappel", command=self.create_reminder, bg=TOKENS["lavender_deep"], fg=TOKENS["text"], bd=0, padx=12, pady=8).grid(row=2, column=0, sticky="w", pady=8)

        list_card = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        list_card.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        top = tk.Frame(list_card, bg=TOKENS["white"])
        top.pack(fill="x", padx=10, pady=10)
        tk.Label(top, text="Rappels", bg=TOKENS["white"], fg=TOKENS["text"], font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Button(top, text="Rafraîchir", command=self.refresh_reminders, bg=TOKENS["baby_pink"], fg=TOKENS["text"], bd=0, padx=10, pady=6).pack(side="right")
        self.reminders_list = tk.Listbox(list_card, bd=0, font=("Segoe UI", 10), bg=TOKENS["white"], fg=TOKENS["text"], selectbackground=TOKENS["lavender"])
        self.reminders_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_tools_screen(self):
        f = ttk.Frame(self.main, style="TFrame")
        self.screens["tools"] = f
        header = ttk.Frame(f, style="TFrame")
        header.pack(fill="x", padx=24, pady=(24, 8))
        ttk.Label(header, text="Files & Apps", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Actions locales réelles sur Windows (dossiers autorisés: Desktop, Documents, Downloads, OneDrive).", style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))

        card = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        card.pack(fill="x", padx=24, pady=12)
        tk.Label(card, text="Ouvrir une app / URL / chemin", bg=TOKENS["white"], fg=TOKENS["text"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        row = tk.Frame(card, bg=TOKENS["white"])
        row.pack(fill="x", padx=12, pady=(0, 12))
        self.open_target_entry = tk.Entry(row, font=("Segoe UI", 10), bg=TOKENS["cream"])
        self.open_target_entry.pack(side="left", fill="x", expand=True, ipady=6)
        tk.Button(row, text="Ouvrir", command=self.do_open_target, bg=TOKENS["lavender_deep"], fg=TOKENS["text"], bd=0, padx=12, pady=8).pack(side="left", padx=8)

        card2 = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        card2.pack(fill="both", expand=True, padx=24, pady=(0, 24))
        tk.Label(card2, text="Rechercher un fichier (nom)", bg=TOKENS["white"], fg=TOKENS["text"], font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        row2 = tk.Frame(card2, bg=TOKENS["white"])
        row2.pack(fill="x", padx=12, pady=(0, 8))
        self.find_entry = tk.Entry(row2, font=("Segoe UI", 10), bg=TOKENS["cream"])
        self.find_entry.pack(side="left", fill="x", expand=True, ipady=6)
        tk.Button(row2, text="Chercher", command=self.do_find_files, bg=TOKENS["baby_pink"], fg=TOKENS["text"], bd=0, padx=12, pady=8).pack(side="left", padx=8)
        tk.Button(row2, text="Ouvrir sélection", command=self.open_selected_file, bg=TOKENS["lavender_deep"], fg=TOKENS["text"], bd=0, padx=12, pady=8).pack(side="left")
        self.files_list = tk.Listbox(card2, bd=0, font=("Segoe UI", 9), bg=TOKENS["white"], fg=TOKENS["text"], selectbackground=TOKENS["lavender"])
        self.files_list.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def _build_settings_screen(self):
        f = ttk.Frame(self.main, style="TFrame")
        self.screens["settings"] = f
        header = ttk.Frame(f, style="TFrame")
        header.pack(fill="x", padx=24, pady=(24, 8))
        ttk.Label(header, text="Settings", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Configuration locale et état des intégrations.", style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))
        card = tk.Frame(f, bg=TOKENS["white"], highlightbackground=TOKENS["lavender_deep"], highlightthickness=1)
        card.pack(fill="both", expand=True, padx=24, pady=12)
        self.settings_text = tk.Text(card, wrap="word", bd=0, padx=14, pady=14, bg=TOKENS["white"], fg=TOKENS["text"], font=("Consolas", 10))
        self.settings_text.pack(fill="both", expand=True)
        self.refresh_settings()

    def show_screen(self, name):
        self._clear_main()
        f = self.screens[name]
        f.pack(fill="both", expand=True)
        if name == "notes":
            self.refresh_notes()
        elif name == "reminders":
            self.refresh_reminders()
        elif name == "settings":
            self.refresh_settings()

    def show_assistant(self):
        self.show_screen("assistant")

    def show_notes(self):
        self.show_screen("notes")

    def show_reminders(self):
        self.show_screen("reminders")

    def show_tools(self):
        self.show_screen("tools")

    def show_settings(self):
        self.show_screen("settings")

    def _startup_check(self):
        def run():
            try:
                r = httpx.get(f"{BASE_URL}/api/health", timeout=2.0)
                if r.status_code == 200:
                    self.ui_queue.put(("status", f"Backend connected ({BASE_URL})"))
                else:
                    self.ui_queue.put(("status", f"Backend error: {r.status_code}"))
            except Exception:
                self.ui_queue.put(("status", "Backend not running. Start backend first."))

        threading.Thread(target=run, daemon=True).start()

    def append_chat(self, who: str, text: str):
        self.chat_log.configure(state="normal")
        self.chat_log.insert("end", f"{who}: {text}\n\n")
        self.chat_log.see("end")
        self.chat_log.configure(state="disabled")

    def send_message(self):
        msg = self.entry.get().strip()
        if not msg:
            return
        self.entry.delete(0, "end")
        self.append_chat("You", msg)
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
                        local_notes.append(("OK: " if ok else "WARN: ") + m)
                elif a.get("action") == "find_file":
                    query = (a.get("data") or {}).get("query")
                    if query:
                        found = self.actions.find_files(query)
                        if found:
                            local_notes.append(f"OK: {len(found)} fichier(s) trouvé(s). Ouvre l'onglet Files & Apps pour les voir.")
                            self.ui_queue.put(("files", found))
                        else:
                            local_notes.append("WARN: Aucun fichier trouvé dans les dossiers autorisés.")
            if local_notes:
                reply = reply + "\n\n" + "\n".join(local_notes)
            self.ui_queue.put(("chat", reply))
        except Exception as e:
            self.ui_queue.put(("chat", f"Erreur: {e}. Vérifie que le backend Vaniva est lancé."))

    def listen_voice(self):
        if not self.voice.can_listen:
            messagebox.showwarning("Microphone", "La reconnaissance vocale n'est pas disponible (installe SpeechRecognition + PyAudio).")
            return
        self.append_chat("Vaniva", "Je t'écoute...")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self):
        ok, text = self.voice.listen_once(language="fr-FR")
        if ok:
            self.ui_queue.put(("heard", text))
        else:
            self.ui_queue.put(("chat", f"Je n'ai pas pu comprendre l'audio ({text})."))

    def create_note(self):
        title = self.note_title.get().strip()
        content = self.note_content.get("1.0", "end").strip()
        if not title:
            messagebox.showwarning("Note", "Le titre est requis.")
            return
        try:
            self.api.create_note(title, content)
            self.note_title.delete(0, "end")
            self.note_content.delete("1.0", "end")
            self.refresh_notes()
            messagebox.showinfo("Note", f"Note '{title}' créée.")
        except Exception as e:
            messagebox.showerror("Note", str(e))

    def refresh_notes(self):
        self.notes_list.delete(0, "end")
        try:
            notes = self.api.list_notes()
            for n in notes:
                self.notes_list.insert("end", f"{n['title']}  —  {n.get('updated_at','')}")
        except Exception as e:
            self.notes_list.insert("end", f"Erreur: {e}")

    def create_reminder(self):
        title = self.rem_title.get().strip()
        when = self.rem_when.get().strip()
        if not title or not when:
            messagebox.showwarning("Rappel", "Titre et date/heure requis.")
            return
        try:
            dt = datetime.strptime(when, "%Y-%m-%d %H:%M")
            self.api.create_reminder(title, dt.isoformat())
            self.rem_title.delete(0, "end")
            self.rem_when.delete(0, "end")
            self.refresh_reminders()
            messagebox.showinfo("Rappel", f"Rappel '{title}' créé (stocké). La notification OS planifiée sera ajoutée dans la phase Windows native.")
        except ValueError:
            messagebox.showwarning("Rappel", "Format invalide. Utilise YYYY-MM-DD HH:MM")
        except Exception as e:
            messagebox.showerror("Rappel", str(e))

    def refresh_reminders(self):
        self.reminders_list.delete(0, "end")
        try:
            rems = self.api.list_reminders()
            for r in rems:
                self.reminders_list.insert("end", f"{r['title']}  —  {r.get('due_at','')}  [{r.get('status')}]")
        except Exception as e:
            self.reminders_list.insert("end", f"Erreur: {e}")

    def do_open_target(self):
        target = self.open_target_entry.get().strip()
        ok, msg = self.actions.open_target(target)
        if ok:
            messagebox.showinfo("Open", msg)
        else:
            messagebox.showerror("Open", msg)

    def do_find_files(self):
        q = self.find_entry.get().strip()
        if not q:
            return
        self.files_list.delete(0, "end")
        self.files_list.insert("end", "Recherche en cours...")

        def run():
            results = self.actions.find_files(q)
            self.ui_queue.put(("files", results))

        threading.Thread(target=run, daemon=True).start()

    def open_selected_file(self):
        sel = self.files_list.curselection()
        if not sel:
            return
        path = self.files_list.get(sel[0])
        if path.startswith("Recherche") or path.startswith("Aucun") or path.startswith("Erreur"):
            return
        ok, msg = self.actions.open_file(path)
        if not ok:
            messagebox.showerror("Fichier", msg)

    def refresh_settings(self):
        self.settings_text.configure(state="normal")
        self.settings_text.delete("1.0", "end")
        info = {
            "app": APP_NAME,
            "backend": BASE_URL,
            "token_loaded": bool(self.api.token),
            "voice_listen_available": self.voice.can_listen,
            "voice_speak_available": self.voice.can_speak,
            "allowed_file_roots": [str(p) for p in self.actions.allowed_roots],
            "notes": "Use VANIVA_AI_API_KEY in .env for full AI conversation. Without it, Vaniva uses rule-based local mode.",
            "wake_word": "Not implemented in this Python MVP shell. Planned for Tauri/Rust native shell.",
            "windows_native_shell": "Tauri scaffold planned in /windows (Phase 1/3). This Tkinter app is a runnable local MVP.",
        }
        self.settings_text.insert("end", json.dumps(info, indent=2, ensure_ascii=False))
        self.settings_text.configure(state="disabled")

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "chat":
                    self.append_chat("Vaniva", payload)
                    if self.voice.can_speak and len(payload) < 500:
                        self.voice.speak(payload)
                elif kind == "heard":
                    self.append_chat("You", payload)
                    threading.Thread(target=self._chat_worker, args=(payload,), daemon=True).start()
                elif kind == "files":
                    self.files_list.delete(0, "end")
                    if not payload:
                        self.files_list.insert("end", "Aucun fichier trouvé dans les dossiers autorisés.")
                    else:
                        for p in payload:
                            self.files_list.insert("end", p)
                elif kind == "status":
                    self.status_var.set(payload)
        except queue.Empty:
            pass
        self.after(150, self._poll_queue)


if __name__ == "__main__":
    app = VanivaApp()
    app.mainloop()
