"""Un'offerta al giorno sul canale Telegram delle offerte (auto e gaming).

Prende la voce del giorno da offerte_telegram.json (gira in tondo, una al
giorno) e la pubblica sul canale con il link Amazon col tag di Davide e la
dicitura di link affiliato. Usa il bot di Samaritan (TELEGRAM_BOT_TOKEN),
che deve essere amministratore del canale.

Ogni offerta esce con una foto (13/12/2026: Davide, "escono senza foto"):
la foto si cerca su Pexels con il campo 'foto' della voce (parole in
inglese) e si manda con sendPhoto, il testo diventa la didascalia. Se Pexels
non risponde o la foto non passa, l'offerta esce lo stesso come solo testo.

Variabili:
  TELEGRAM_BOT_TOKEN       segreto, gia' usato da Samaritan
  TELEGRAM_CANALE_OFFERTE  variabile del repo: @nomecanale o id -100...
  PEXELS_API_KEY           segreto, gia' usato da Samaritan per le clip
Senza il canale non fa niente (cosi' il workflow non fallisce prima che
Davide lo crei).

Uso:  python offerte_telegram.py            pubblica la voce di oggi
      python offerte_telegram.py --prova    stampa e basta
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

import requests

TAG_AMAZON = "davidedurazzi-21"
VOCI = Path(__file__).with_name("offerte_telegram.json")


def voce_del_giorno(voci, oggi):
    return voci[oggi.toordinal() % len(voci)]


def testo(voce):
    """Link Amazon col tag di Davide; oppure, se la voce ha 'url', il link
    affiliato diretto del negozio ('dove' = nome del negozio)."""
    if voce.get("url"):
        url, dove = voce["url"], voce.get("dove") or "sul sito del negozio"
    else:
        url = f"https://www.amazon.it/s?k={quote_plus(voce['cerca'])}&tag={TAG_AMAZON}"
        dove = "Amazon"
    return (f"🔥 <b>{voce['titolo']}</b>\n"
            f"{voce['perche']}\n\n"
            f"👉 <a href=\"{url}\">Vedi i prezzi di oggi su {dove}</a>\n\n"
            "<i>Link affiliato: se compri da qui ricevo una piccola "
            "commissione, a te non costa nulla.</i>")


def foto_pexels(voce, oggi, chiave, get=requests.get):
    """Indirizzo di una foto Pexels per la voce, o None.

    Tra le prime foto della ricerca se ne prende una diversa a ogni giro
    (la stessa voce torna ogni ~27 giorni), cosi' il canale non ripete
    sempre la stessa immagine."""
    query = (voce.get("foto") or voce.get("cerca") or voce.get("titolo") or "").strip()
    if not chiave or not query:
        return None
    try:
        r = get("https://api.pexels.com/v1/search", timeout=20,
                headers={"Authorization": chiave},
                params={"query": query, "per_page": 10, "orientation": "landscape"})
        foto = (r.json().get("photos") or []) if r.ok else []
    except (requests.RequestException, ValueError):
        return None
    if not foto:
        return None
    scelta = foto[oggi.toordinal() % len(foto)]
    src = scelta.get("src") or {}
    return src.get("large") or src.get("large2x") or src.get("original")


def pubblica(token, canale, messaggio, foto=None, post=requests.post):
    """Manda l'offerta: con la foto se c'e', altrimenti solo testo.
    Torna (risposta, uscita_con_foto)."""
    base = f"https://api.telegram.org/bot{token}"
    if foto:
        r = post(f"{base}/sendPhoto", timeout=30, data={
            "chat_id": canale, "photo": foto, "caption": messaggio,
            "parse_mode": "HTML"})
        if r.ok:
            return r, True
        print(f"Foto rifiutata ({r.status_code}: {r.text[:200]}): esce solo il testo.")
    return post(f"{base}/sendMessage", timeout=30, data={
        "chat_id": canale, "text": messaggio, "parse_mode": "HTML",
        "disable_web_page_preview": "true"}), False


def main(argv):
    voci = json.loads(VOCI.read_text(encoding="utf-8"))
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    voce = voce_del_giorno(voci, oggi)
    messaggio = testo(voce)
    chiave = os.environ.get("PEXELS_API_KEY", "").strip()
    if "--prova" in argv:
        print(messaggio)
        print("Foto:", foto_pexels(voce, oggi, chiave) if chiave else "(manca PEXELS_API_KEY)")
        return 0
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    canale = os.environ.get("TELEGRAM_CANALE_OFFERTE", "").strip()
    if not token or not canale:
        print("Canale offerte non configurato (TELEGRAM_CANALE_OFFERTE): niente da fare.")
        return 0
    foto = foto_pexels(voce, oggi, chiave)
    if not foto:
        print("Nessuna foto trovata: esce solo il testo.")
    r, con_foto = pubblica(token, canale, messaggio, foto)
    if not r.ok:
        print(f"Telegram ha risposto {r.status_code}: {r.text[:300]}")
        return 1
    print("Offerta pubblicata con foto." if con_foto else "Offerta pubblicata (solo testo).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
