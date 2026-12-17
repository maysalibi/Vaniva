
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.entities import Conversation, Message, Note
from app.services.ai import ai_service, SYSTEM_PROMPT
from app.services import notes as notes_svc
from app.services import reminders as reminders_svc
from app.services import memory as memory_svc
from app.services.weather import get_weather
from app.services.nlu import extract_note, extract_reminder, extract_open_target, extract_search_query

async def _get_or_create_conversation(db: AsyncSession, conversation_id: str | None, device_id: str | None) -> Conversation:
    if conversation_id:
        conv = await db.get(Conversation, conversation_id)
        if conv:
            return conv
    conv = Conversation(title="Conversation", device_id=device_id)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv

async def _history(db: AsyncSession, conversation_id: str, limit: int = 12) -> list[dict[str,str]]:
    res = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id).order_by(desc(Message.created_at)).limit(limit)
    )
    msgs = list(reversed(res.scalars().all()))
    return [{"role": m.role, "content": m.content} for m in msgs if m.role in ("user","assistant")]

def _now_local() -> datetime:
    return datetime.now().astimezone()

def _detect_language(text: str, fallback: str = "fr") -> str:
    tl = (text or "").lower()
    if any('\u0600' <= c <= '\u06FF' for c in tl):
        # rough: tunisian dialect often uses latin too; arabic script -> ar
        return "ar"
    # very rough heuristics
    en_markers = [" the ", " what", " when", " please", " open ", " find ", " remind me", "how are"]
    fr_markers = [" le ", " la ", " je ", " tu ", " ouvre", "quelle", "rappelle", "bonjour", "merci", "comment"]
    en_score = sum(1 for m in en_markers if m in f" {tl} ")
    fr_score = sum(1 for m in fr_markers if m in f" {tl} ")
    if en_score > fr_score:
        return "en"
    if fr_score > 0:
        return "fr"
    return fallback

async def handle_chat(db: AsyncSession, message: str, conversation_id: str | None = None, device_id: str | None = None, language: str | None = None) -> dict[str, Any]:
    conv = await _get_or_create_conversation(db, conversation_id, device_id)
    user_lang = language or _detect_language(message, settings.default_language)
    db.add(Message(conversation_id=conv.id, role="user", content=message, language=user_lang))
    await db.commit()

    intent = await ai_service.classify_intent(message)
    name = intent.get("intent", "chat")
    actions: list[dict[str, Any]] = []
    reply = ""
    requires_confirmation = False

    if name == "get_time":
        now = _now_local()
        reply = f"Il est {now.strftime('%H:%M')}." if user_lang.startswith('fr') else f"It's {now.strftime('%H:%M')}."
        actions.append({"action":"get_time","ok":True,"message":"Local time resolved","data":{"iso":now.isoformat(),"time":now.strftime('%H:%M')}})

    elif name == "get_date":
        now = _now_local()
        if user_lang.startswith('fr'):
            reply = f"Nous sommes le {now.strftime('%A %d %B %Y')}." 
        else:
            reply = f"Today is {now.strftime('%A, %B %d, %Y')}."
        actions.append({"action":"get_date","ok":True,"message":"Local date resolved","data":{"iso":now.isoformat(),"date":now.strftime('%Y-%m-%d')}})

    elif name == "get_weather":
        # extract location after "in/à/a"
        loc = settings.default_location
        m = None
        for pat in [r"\b(?:in|à|a|في)\s+([A-Za-zÀ-ÿ\u0600-\u06FF\s'-]+)$", r"météo\s+(?:de|à|a)\s+([A-Za-zÀ-ÿ\u0600-\u06FF\s'-]+)$"]:
            import re
            m = re.search(pat, message, flags=re.I)
            if m:
                loc = m.group(1).strip(" ?!.")
                break
        try:
            w = await get_weather(loc)
        except Exception as e:
            w = {"ok": False, "message": f"Weather service unavailable: {e}"}
        if w.get("ok"):
            cur = w.get("current") or {}
            locd = w.get("location") or {}
            place = locd.get('name') or loc
            temp = cur.get('temperature_2m')
            wind = cur.get('wind_speed_10m')
            reply = f"Météo à {place}: {temp}°C, vent {wind} km/h (source: Open-Meteo)." if user_lang.startswith('fr') else f"Weather in {place}: {temp}°C, wind {wind} km/h (source: Open-Meteo)."
            actions.append({"action":"get_weather","ok":True,"message":"Weather fetched","data":w})
        else:
            reply = w.get("message", "Je n'ai pas pu récupérer la météo.")
            actions.append({"action":"get_weather","ok":False,"message":reply,"data":w})

    elif name == "create_note":
        extracted = extract_note(message)
        note = await notes_svc.create_note(db, title=extracted["title"], content=extracted.get("content",""))
        reply = f"C'est fait. J'ai créé la note \"{note.title}\"." if user_lang.startswith('fr') else f"Done. I created the note \"{note.title}\"."
        actions.append({"action":"create_note","ok":True,"message":"Note created","data":{"id":note.id,"title":note.title,"content":note.content}})

    elif name == "list_notes":
        import re
        q = extract_search_query(message)
        # don't treat "mes notes" as query
        if q and q.lower() in {"mes notes","my notes","notes","note","les notes"}:
            q = None
        found = await notes_svc.list_notes(db, q=q, limit=10)
        if not found:
            reply = "Je n'ai trouvé aucune note." if user_lang.startswith('fr') else "I didn't find any notes."
        else:
            lines = [f"- {n.title}" for n in found]
            reply = ("Voici tes notes:\n" if user_lang.startswith('fr') else "Here are your notes:\n") + "\n".join(lines)
        actions.append({"action":"list_notes","ok":True,"message":f"{len(found)} notes","data":{"count":len(found),"items":[{"id":n.id,"title":n.title,"updated_at":n.updated_at.isoformat()} for n in found]}})

    elif name == "create_reminder":
        extracted = extract_reminder(message)
        if not extracted:
            reply = "Je n'ai pas compris la date/heure du rappel. Précise par exemple: 'Rappelle-moi demain à 9h d'envoyer le mail'." if user_lang.startswith('fr') else "I couldn't understand the reminder time. Please specify it, e.g. 'Remind me tomorrow at 9 AM to send the email'."
            actions.append({"action":"create_reminder","ok":False,"message":"Missing/invalid datetime","data":{}})
        else:
            rem = await reminders_svc.create_reminder(db, title=extracted["title"], due_at=extracted["due_at"], timezone=str(_now_local().tzinfo or 'UTC'))
            when = rem.due_at.strftime('%Y-%m-%d %H:%M')
            reply = f"C'est noté. Rappel créé: \"{rem.title}\" pour {when}." if user_lang.startswith('fr') else f"Got it. Reminder created: \"{rem.title}\" for {when}."
            actions.append({"action":"create_reminder","ok":True,"message":"Reminder scheduled (local DB)","data":{"id":rem.id,"title":rem.title,"due_at":rem.due_at.isoformat(),"timezone":rem.timezone,"status":rem.status}})

    elif name == "list_reminders":
        rems = await reminders_svc.list_reminders(db)
        if not rems:
            reply = "Tu n'as aucun rappel." if user_lang.startswith('fr') else "You have no reminders."
        else:
            lines = [f"- {r.title} ({r.due_at.strftime('%Y-%m-%d %H:%M')}, {r.status})" for r in rems[:10]]
            reply = ("Tes rappels:\n" if user_lang.startswith('fr') else "Your reminders:\n") + "\n".join(lines)
        actions.append({"action":"list_reminders","ok":True,"message":f"{len(rems)} reminders","data":{"count":len(rems),"items":[{"id":r.id,"title":r.title,"due_at":r.due_at.isoformat(),"status":r.status} for r in rems[:20]]}})

    elif name == "open_target":
        target = extract_open_target(message)
        # This is a device-side action; backend records intent and returns an actionable instruction.
        if not target:
            reply = "Que veux-tu ouvrir ?" if user_lang.startswith('fr') else "What do you want to open?"
            actions.append({"action":"open_target","ok":False,"message":"No target specified","data":{}})
        else:
            reply = f"Je peux ouvrir \"{target}\" sur l'appareil connecté (action à exécuter localement)." if user_lang.startswith('fr') else f"I can open \"{target}\" on the connected device (local action required)."
            actions.append({"action":"open_target","ok":True,"message":"Action planned for device agent","data":{"target":target,"requires_device_agent":True}})

    elif name == "find_file":
        query = extract_search_query(message)
        if not query:
            reply = "Quel fichier dois-je chercher ?" if user_lang.startswith('fr') else "Which file should I search for?"
            actions.append({"action":"find_file","ok":False,"message":"No query","data":{}})
        else:
            reply = f"Je vais chercher \"{query}\" sur l'appareil connecté (action locale requise, dossiers autorisés uniquement)." if user_lang.startswith('fr') else f"I'll search for \"{query}\" on the connected device (local action required, authorized folders only)."
            actions.append({"action":"find_file","ok":True,"message":"Action planned for device agent","data":{"query":query,"requires_device_agent":True}})

    elif name == "smalltalk":
        tl = message.lower()
        if "how are" in tl or "ça va" in tl or "ca va" in tl:
            reply = "Je vais bien, merci. Et toi, qu'est-ce que je peux faire pour toi ?" if user_lang.startswith('fr') else "I'm doing well, thanks. How can I help you?"
        elif "are you there" in tl or "tu es là" in tl or "t'es la" in tl:
            reply = "Oui, je suis là. Qu'est-ce qu'il te faut ?" if user_lang.startswith('fr') else "I'm here. What do you need?"
        else:
            reply = "Bonjour. Je suis Vaniva. Dis-moi ce dont tu as besoin." if user_lang.startswith('fr') else "Hi. I'm Vaniva. Tell me what you need."

    else:
        # General conversation via AI (or local fallback)
        history = await _history(db, conv.id)
        messages = [{"role":"system","content":SYSTEM_PROMPT}] + history + [{"role":"user","content":message}]
        try:
            reply = await ai_service.chat(messages)
        except Exception as e:
            reply = (
                "Je rencontre un problème avec le service IA pour le moment. "
                "Je peux quand même gérer les notes, rappels, heure/date et météo. "
                f"(Détail: {e})"
            )

    db.add(Message(conversation_id=conv.id, role="assistant", content=reply, language=user_lang, meta={"intent": name}))
    conv.updated_at = datetime.now(timezone.utc)
    # auto-title
    if conv.title == "Conversation":
        conv.title = (message[:60] + "…") if len(message) > 60 else message
    await db.commit()

    return {
        "conversation_id": conv.id,
        "reply": reply,
        "language": user_lang,
        "intent": name,
        "actions": actions,
        "requires_confirmation": requires_confirmation,
        "confirmation_id": None,
    }
