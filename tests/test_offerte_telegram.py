"""Il bot delle offerte su Telegram (offerte_telegram.py)."""
import json
from datetime import date

import offerte_telegram as ot


def test_ogni_voce_ha_i_campi():
    voci = json.loads(ot.VOCI.read_text(encoding="utf-8"))
    assert len(voci) >= 20
    for v in voci:
        assert v["titolo"] and v["perche"] and (v.get("cerca") or v.get("url"))


def test_testo_con_tag_e_dicitura():
    t = ot.testo({"titolo": "Dashcam", "perche": "Utile.", "cerca": "dashcam auto"})
    assert "k=dashcam+auto&tag=davidedurazzi-21" in t
    assert "Link affiliato" in t


def test_cambia_ogni_giorno():
    voci = [{"titolo": str(i)} for i in range(3)]
    assert ot.voce_del_giorno(voci, date(2026, 12, 11)) != ot.voce_del_giorno(voci, date(2026, 12, 12))


def test_senza_canale_non_fa_niente(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_CANALE_OFFERTE", raising=False)
    assert ot.main([]) == 0
    assert "non configurato" in capsys.readouterr().out


def test_voce_con_link_diretto():
    t = ot.testo({"titolo": "Sedie", "perche": "Comode.",
                  "url": "https://esempio.pxf.io/abc", "dove": "Arccaptain"})
    assert 'href="https://esempio.pxf.io/abc"' in t
    assert "su Arccaptain" in t and "Link affiliato" in t


class _Risposta:
    def __init__(self, ok=True, dati=None, status=200):
        self.ok, self._dati, self.status_code, self.text = ok, dati or {}, status, ""

    def json(self):
        return self._dati


def test_ogni_voce_ha_la_foto():
    voci = json.loads(ot.VOCI.read_text(encoding="utf-8"))
    assert all(v.get("foto") for v in voci)


def test_foto_pexels_sceglie_una_foto():
    dati = {"photos": [{"src": {"large": f"https://images.pexels.com/{i}.jpg"}} for i in range(3)]}
    chiamate = []

    def get(url, **kw):
        chiamate.append(kw["params"]["query"])
        return _Risposta(dati=dati)

    url = ot.foto_pexels({"titolo": "Cuffie", "foto": "gaming headset"}, date(2026, 12, 13), "k", get=get)
    assert url.startswith("https://images.pexels.com/") and chiamate == ["gaming headset"]


def test_foto_pexels_senza_chiave_o_risultati():
    assert ot.foto_pexels({"foto": "x"}, date(2026, 12, 13), "") is None
    assert ot.foto_pexels({"foto": "x"}, date(2026, 12, 13), "k",
                          get=lambda *a, **k: _Risposta(dati={"photos": []})) is None


def test_pubblica_con_foto_usa_sendphoto():
    usati = []

    def post(url, **kw):
        usati.append((url.rsplit("/", 1)[-1], kw["data"]))
        return _Risposta()

    _, con_foto = ot.pubblica("T", "@c", "ciao", "https://images.pexels.com/1.jpg", post=post)
    assert con_foto and usati[0][0] == "sendPhoto" and usati[0][1]["caption"] == "ciao"


def test_se_la_foto_fallisce_esce_il_testo():
    usati = []

    def post(url, **kw):
        metodo = url.rsplit("/", 1)[-1]
        usati.append(metodo)
        return _Risposta(ok=metodo != "sendPhoto", status=400)

    r, con_foto = ot.pubblica("T", "@c", "ciao", "https://x/1.jpg", post=post)
    assert r.ok and not con_foto and usati == ["sendPhoto", "sendMessage"]


def test_didascalie_sotto_il_limite_telegram():
    voci = json.loads(ot.VOCI.read_text(encoding="utf-8"))
    import re
    for v in voci:
        visibile = re.sub(r"<[^>]+>", "", ot.testo(v))
        assert len(visibile) <= 1024
