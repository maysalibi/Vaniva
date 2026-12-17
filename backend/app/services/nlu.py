
from __future__ import annotations
import re
from datetime import datetime, timedelta
import dateparser

# Minimal extraction helpers. The AI service handles conversation; these handle actionable fields.

def extract_note(text: str) -> dict:
    t = text.strip()
    # patterns: "note called X and write Y" / "note appelée X ..."
    m = re.search(
        r"note\s+(?:called|appel(?:ée|ee)|nomm(?:ée|ee)|intitul(?:ée|ee))\s+(.+)$",
        t, flags=re.I)
    if m:
        rest = m.group(1).strip()
        # split on "and write / et écris / :" 
        m2 = re.split(r"\s+(?:and write|et ecris|et écris|puis écris|puis ecris)\s*:?\s+|\s*:\s+", rest, maxsplit=1, flags=re.I)
        title = m2[0].strip(' "\'')
        content = m2[1].strip() if len(m2) > 1 else ""
        return {"title": title or "Nouvelle note", "content": content}
    # fallback: after "note" take remainder
    m2 = re.search(r"(?:create a note|crée une note|cree une note|nouvelle note|note)\s*(.*)$", t, flags=re.I)
    rest = (m2.group(1) if m2 else t).strip(" :,-")
    rest = re.sub(r"^(?:called|appel(?:ée|ee)|nomm(?:ée|ee)|intitul(?:ée|ee))\s+", "", rest, flags=re.I)
    if not rest:
        return {"title": "Nouvelle note", "content": ""}
    if ":" in rest:
        title, content = rest.split(":", 1)
        return {"title": title.strip() or "Nouvelle note", "content": content.strip()}
    if len(rest) <= 60:
        return {"title": rest, "content": ""}
    return {"title": "Nouvelle note", "content": rest}


def extract_reminder(text: str, settings=None) -> dict | None:
    t = text.strip()
    # remove leading phrase
    t2 = re.sub(r"^(rappelle[- ]moi de|rappelle moi de|remind me to|remind me)\s+", "", t, flags=re.I).strip()
    # try to split on "tomorrow at 9", "at 9", "à 9"
    # use dateparser to find date in string by trying whole string then trailing time phrases
    dt = dateparser.parse(t, settings={"PREFER_DATES_FROM": "future", "RETURN_AS_TIMEZONE_AWARE": False})
    if not dt:
        # try to extract "at ..."
        m = re.search(r"(.+?)\s+(?:at|à|demain|tomorrow|today|aujourd'hui|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b(.*)$", t2, flags=re.I)
        if m:
            dt = dateparser.parse((m.group(2) or t).strip(), settings={"PREFER_DATES_FROM": "future"})
        if not dt:
            dt = dateparser.parse(t2, settings={"PREFER_DATES_FROM": "future"})
    # title heuristic
    title = t2
    # remove common time fragments
    title = re.sub(r"\b(tomorrow|demain|today|aujourd'hui|tonight|ce soir)\b", "", title, flags=re.I)
    title = re.sub(r"\b(at|à)\s*\d{1,2}([:.]\d{2})?\s*(am|pm|h)?\b", "", title, flags=re.I)
    title = re.sub(r"\b\d{1,2}([:.]\d{2})\s*(am|pm|h)?\b", "", title, flags=re.I)
    title = re.sub(r"\s+", " ", title).strip(" ,.-") or "Rappel"
    if not dt:
        return None
    return {"title": title, "due_at": dt}


def extract_open_target(text: str) -> str | None:
    t = text.strip()
    m = re.search(r"\b(?:ouvre|open|launch|lance)\s+(.+)$", t, flags=re.I)
    if not m:
        return None
    target = m.group(1).strip().strip('"\'')
    # strip polite endings
    target = re.sub(r"\b(s'il te plaît|please|stp)\b", "", target, flags=re.I).strip()
    return target or None


def extract_search_query(text: str) -> str | None:
    t = text.strip()
    m = re.search(r"\b(?:trouve|find|cherche|search for|search)\s+(.+)$", t, flags=re.I)
    if not m:
        return None
    q = m.group(1).strip().strip('"\'')
    q = re.sub(r"^(me\s+|mon\s+|ma\s+|mes\s+|the\s+|my\s+)", "", q, flags=re.I).strip()
    return q or None
