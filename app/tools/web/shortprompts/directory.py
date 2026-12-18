"""Direkte Suche und Dateioperationen für die native Kurzprompt-Oberfläche.

Die Fachregeln und atomare Speicherung des Originalprojekts bleiben maßgeblich.
Keine Suchindizes, Ergebnis-Caches oder Datenbanken.
"""
from . import storage as server


def load(locale="de"):
    with server.LOCK:
        data = server.load_data()
    return localized(_validate(data), locale)


def _validate(data):
    if not isinstance(data, list):
        raise ValueError("Die Projektdatei muss eine Kategorienliste enthalten.")
    for group in data:
        if (not isinstance(group, dict) or not isinstance(group.get("name"), str)
                or not isinstance(group.get("prompts"), list)
                or ("name_en" in group and not isinstance(group["name_en"], str))):
            raise ValueError("Ungültige Kategorie in der Projektdatei.")
        for entry in group["prompts"]:
            if (not isinstance(entry, dict) or not isinstance(entry.get("prompt"), str)
                    or not isinstance(entry.get("description"), str)
                    or any(key in entry and not isinstance(entry[key], str)
                           for key in ("prompt_en", "description_en"))):
                raise ValueError("Ungültiger Kurzprompt in der Projektdatei.")
    return data


def localized(data, locale="de"):
    """Present the requested language without changing canonical source identifiers.

    User-created content is retained verbatim; only shipped translations are used.
    """
    if locale != "en":
        return data
    return [{"name": group.get("name_en", group["name"]), "prompts": [
        {"prompt": entry.get("prompt_en", entry["prompt"]),
         "description": entry.get("description_en", entry["description"])}
        for entry in group["prompts"]]} for group in data]


def search(data, query):
    """Alle Wörter müssen in Kategorie, Kurzprompt oder Beschreibung vorkommen."""
    words = query.lower().split()
    result = []
    for group in data:
        name = group["name"].lower()
        entries = group["prompts"]
        if words and not all(word in name for word in words):
            entries = [entry for entry in entries if _matches(name, entry, words)]
        if entries or (not group["prompts"] and all(word in name for word in words)):
            result.append((group["name"], entries))
    return result


def _matches(name, entry, words):
    text = f'{name} {entry["prompt"]} {entry["description"]}'.lower()
    return all(word in text for word in words)


def _canonical_payload(data, payload, locale):
    """Resolve localized names directly from the current source, not a cached index."""
    payload = dict(payload)
    if locale != "en" or (payload.get("action") == "add" and payload.get("newCategory") is True):
        return payload
    category = server.field(payload, "category", 200)
    group = next((g for g in data if g.get("name_en", g["name"]) == category), None)
    if group is None:
        raise server.RequestError("Die Kategorie existiert nicht mehr.", 409)
    payload["category"] = group["name"]
    if payload.get("action") == "deletePrompt":
        prompt = server.field(payload, "prompt", 300)
        entry = next((p for p in group["prompts"] if p.get("prompt_en", p["prompt"]) == prompt), None)
        if entry is None:
            raise server.RequestError("Der Kurzprompt existiert nicht mehr.", 409)
        payload["prompt"] = entry["prompt"]
    return payload


def commit(payload, locale="de"):
    """Vor jeder Änderung Originaldatei neu lesen; atomar schreiben."""
    with server.LOCK:
        data = _validate(server.load_data())
        server.change(data, _canonical_payload(data, payload, locale))
        server.save_data(data)
    return localized(data, locale)
