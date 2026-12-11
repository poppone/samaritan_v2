"""Un'offerta al giorno sul canale Telegram delle offerte (auto e gaming).

Prende la voce del giorno da offerte_telegram.json (gira in tondo, una al
giorno) e la pubblica sul canale con il link Amazon col tag di Davide e la
dicitura di link affiliato. Usa il bot di Samaritan (TELEGRAM_BOT_TOKEN),
che deve essere amministratore del canale.

Variabili:
  TELEGRAM_BOT_TOKEN       segreto, gia' usato da Samaritan
  TELEGRAM_CANALE_OFFERTE  variabile del repo: @nomecanale o id -100...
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


def main(argv):
    voci = json.loads(VOCI.read_text(encoding="utf-8"))
    oggi = datetime.now(ZoneInfo("Europe/Rome")).date()
    messaggio = testo(voce_del_giorno(voci, oggi))
    if "--prova" in argv:
        print(messaggio)
        return 0
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    canale = os.environ.get("TELEGRAM_CANALE_OFFERTE", "").strip()
    if not token or not canale:
        print("Canale offerte non configurato (TELEGRAM_CANALE_OFFERTE): niente da fare.")
        return 0
    r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=30, data={
        "chat_id": canale, "text": messaggio, "parse_mode": "HTML",
        "disable_web_page_preview": "true"})
    if not r.ok:
        print(f"Telegram ha risposto {r.status_code}: {r.text[:300]}")
        return 1
    print("Offerta pubblicata.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
