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
