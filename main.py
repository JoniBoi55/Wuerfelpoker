import os
import json
import time
import random
import asyncio
import threading
import flet as ft

OBEN_KATEGORIEN = [
    ("Neuner", "1", "9", 1),
    ("Zehner", "2", "10", 2),
    ("Buben", "3", "B", 3),
    ("Damen", "4", "D", 4),
    ("Könige", "5", "K", 5),
    ("Asse", "6", "A", 6),
]

KATEGORIE_BESCHREIBUNG = {
    "9": "Alle gewürfelten Neuner zählen",
    "10": "Alle gewürfelten Zehner zählen",
    "B": "Alle gewürfelten Buben zählen",
    "D": "Alle gewürfelten Damen zählen",
    "K": "Alle gewürfelten Könige zählen",
    "A": "Alle gewürfelten Asse zählen",
    "strasse": "5 aufeinanderfolgende Werte (z. B. 9-10-B-D-K oder 10-B-D-K-A)",
    "full": "Zwei gleiche und drei gleiche Werte",
    "poker": "Vier gleiche Werte",
    "grande": "Fünf gleiche Werte",
}

REGELN_TEXT = {
    "DE": (
        "🎲 ZIEL DES SPIELS\n"
        "Gespielt wird mit 5 Pokerwürfeln (9, 10, Bube, Dame, König, Ass). Pro Zug hat man bis zu 3 Würfe, um Figuren in die Tabelle einzutragen.\n\n"
        "📋 OBERER TEIL & BONUS\n"
        "• Neuner (1) bis Asse (6): Es zählen nur die jeweiligen Würfel (z. B. 3 Könige = 15 Pkt).\n"
        "• Bonus: Wer im oberen Teil mindestens 63 Punkte erreicht, erhält +35 Bonuspunkte.\n\n"
        "🏆 UNTERER TEIL (Nachgeworfen / Serviert)\n"
        "Wird eine Figur direkt im 1. Wurf („serviert“) erzielt, gibt es höhere Punkte:\n"
        "• Straße: 5 aufeinanderfolgende Werte (20 / 25 Pkt, bzw. 25 / 30 Pkt mit Sonderregel)\n"
        "• Full House: Drei gleiche und zwei gleiche Werte (30 / 35 Pkt)\n"
        "• Poker: Vier gleiche Werte (40 / 45 Pkt)\n"
        "• Grande: Fünf gleiche Werte (50 / 80 Pkt)\n\n"
        "📊 3 KOLONNEN & PARTIEPUNKTE\n"
        "Beim Spiel über 3 Kolonnen zählen die Spalten unterschiedlich viel:\n"
        "• Kolonne I = 1 Partiepunkt\n"
        "• Kolonne II = 2 Partiepunkte\n"
        "• Kolonne III = 4 Partiepunkte\n"
        "• Gewinnt ein Spieler alle 3 Kolonnen, erhält er +2 Zusatzpunkte (gesamt 9)."
    ),
    "EN": (
        "🎲 OBJECTIVE\n"
        "Played with 5 poker dice (9, 10, Jack, Queen, King, Ace). On each turn, you have up to 3 rolls to score a combination on the sheet.\n\n"
        "📋 UPPER SECTION & BONUS\n"
        "• Nines (1) through Aces (6): Only dice matching the chosen face count (e.g., 3 Kings = 15 pts).\n"
        "• Bonus: Scoring 63 or more points in the upper section awards a +35 point bonus.\n\n"
        "🏆 LOWER SECTION (Rolled / Served)\n"
        "Rolling a combination on your very first throw ('served' / 'serviert') awards extra points:\n"
        "• Straight (Straße): 5 consecutive values (20 / 25 pts, or 25 / 30 pts with variant rule)\n"
        "• Full House: Three of a kind and a pair (30 / 35 pts)\n"
        "• Poker (Four of a Kind): Four matching dice (40 / 45 pts)\n"
        "• Grande (Five of a Kind): Five matching dice (50 / 80 pts)\n\n"
        "📊 3 COLUMNS & MATCH POINTS\n"
        "When playing with 3 columns, each column awards match points to its winner:\n"
        "• Column I = 1 match point\n"
        "• Column II = 2 match points\n"
        "• Column III = 4 match points\n"
        "• Winning all 3 columns awards a +2 sweep bonus (9 points total)."
    ),
}

RAINBOW_COLORS = [
    "#E40303",  # Red
    "#FF8C00",  # Orange
    "#FFED00",  # Yellow
    "#008026",  # Green
    "#24408E",  # Blue
    "#732982",  # Violet
]
def main(page: ft.Page):
    page.title = "Escalero — Würfelpoker"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.scroll = None

    app_data_dir = os.getenv("FLET_APP_STORAGE_DATA") or "."
    SAVE_FILE = os.path.join(app_data_dir, "escalero_save.json")

    spieler_namen = ["Spieler 1", "Spieler 2"]
    anzahl_kolonnen = 3
    strasse_25_regel = False
    spiel_daten = {}
    aktiver_spieler = 0
    easter_egg_triggered = set()

    def is_mobile():
        w = page.width or 400
        return w < 700

    # --- REGELN DIALOG (DE / EN) ---
    def zeige_regeln_dialog(e=None):
        aktuelle_sprache = {"lang": "DE"}

        titel_txt = ft.Text("📖 Spielregeln (DE)", size=18, weight=ft.FontWeight.BOLD)
        inhalt_txt = ft.Text(REGELN_TEXT["DE"], size=13)

        def set_sprache(lang):
            aktuelle_sprache["lang"] = lang
            titel_txt.value = "📖 Spielregeln (DE)" if lang == "DE" else "📖 Game Rules (EN)"
            inhalt_txt.value = REGELN_TEXT[lang]
            btn_de.bgcolor = ft.Colors.AMBER_800 if lang == "DE" else ft.Colors.GREY_800
            btn_en.bgcolor = ft.Colors.AMBER_800 if lang == "EN" else ft.Colors.GREY_800
            dialog.update()

        btn_de = ft.Button(
            "Deutsch",
            bgcolor=ft.Colors.AMBER_800,
            color=ft.Colors.WHITE,
            on_click=lambda e: set_sprache("DE"),
        )
        btn_en = ft.Button(
            "English",
            bgcolor=ft.Colors.GREY_800,
            color=ft.Colors.WHITE,
            on_click=lambda e: set_sprache("EN"),
        )

        def close_dialog(e=None):
            dialog.open = False
            page.update()

        dialog = ft.AlertDialog(
            title=titel_txt,
            content=ft.Container(
                width=420,
                height=380,
                content=ft.Column(
                    [
                        ft.Row([btn_de, btn_en], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
                        ft.Divider(height=8),
                        ft.Container(
                            expand=True,
                            content=ft.Column([inhalt_txt], scroll=ft.ScrollMode.AUTO),
                        ),
                    ],
                    spacing=8,
                ),
            ),
            actions=[
                ft.TextButton("Schließen / Close", on_click=close_dialog),
            ],
        )

        page.overlay.clear()
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    # --- EASTER EGG (5 Buben / 3x 5 Buben) ---
    def trigger_rainbow_easter_egg(spieler_name):
        flashing = {"active": True}

        easter_img = ft.Image(
            src="easter.png",
            width=180,
            height=180,
            fit=ft.BoxFit.CONTAIN,
        )

        rainbow_text = ft.Text(
            "GAY",
            size=76,
            weight=ft.FontWeight.W_900,
            color=ft.Colors.WHITE,
        )

        sub_text = ft.Text(
            f"🏳️‍🌈 {spieler_name} hat alle Buben gesammelt! 🏳️‍🌈",
            size=16,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.WHITE,
            text_align=ft.TextAlign.CENTER,
        )

        def close_egg(e=None):
            flashing["active"] = False
            egg_overlay.visible = False
            if egg_overlay in page.overlay:
                page.overlay.remove(egg_overlay)
            page.update()

        egg_overlay = ft.Container(
            expand=True,
            bgcolor=RAINBOW_COLORS[0],
            alignment=ft.Alignment.CENTER,
            padding=24,
            on_click=close_egg,
            content=ft.Column(
                [
                    easter_img,
                    rainbow_text,
                    sub_text,
                    ft.Container(height=20),
                    ft.Button(
                        "Weiter",
                        bgcolor=ft.Colors.BLACK,
                        color=ft.Colors.WHITE,
                        on_click=close_egg,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
        )

        page.overlay.append(egg_overlay)
        page.update()

        async def flash_loop():
            idx = 1
            while flashing["active"] and egg_overlay in page.overlay:
                await asyncio.sleep(0.18)
                if not flashing["active"]:
                    break
                egg_overlay.bgcolor = RAINBOW_COLORS[idx % len(RAINBOW_COLORS)]
                idx += 1
                egg_overlay.update()

        page.run_task(flash_loop)

    def check_buben_easter_egg(s_idx):
        # Nur bei 3 Kolonnen auslösen: 5 Buben = 15 Punkte in Kategorie "B"
        hat_alle_buben = (
            anzahl_kolonnen == 3
            and all(spiel_daten[s_idx][k].get("B") == 15 for k in range(3))
        )

        if hat_alle_buben and s_idx not in easter_egg_triggered:
            easter_egg_triggered.add(s_idx)
            trigger_rainbow_easter_egg(spieler_namen[s_idx])
        elif not hat_alle_buben:
            easter_egg_triggered.discard(s_idx)

    # --- SPEICHERN & LADEN ---
    def speichere_spielstand():
        daten_zum_speichern = {
            "spieler_namen": spieler_namen,
            "anzahl_kolonnen": anzahl_kolonnen,
            "strasse_25_regel": strasse_25_regel,
            "spiel_daten": {
                str(s_idx): {str(k): v for k, v in kols.items()}
                for s_idx, kols in spiel_daten.items()
            }
        }
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(daten_zum_speichern, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def lade_spielstand():
        nonlocal spieler_namen, anzahl_kolonnen, strasse_25_regel, spiel_daten, aktiver_spieler, easter_egg_triggered
        if not os.path.exists(SAVE_FILE):
            return False
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                geladene_daten = json.load(f)
            spieler_namen = geladene_daten["spieler_namen"]
            anzahl_kolonnen = geladene_daten["anzahl_kolonnen"]
            strasse_25_regel = geladene_daten["strasse_25_regel"]
            spiel_daten = {
                int(s_idx): {int(k): v for k, v in kols.items()}
                for s_idx, kols in geladene_daten["spiel_daten"].items()
            }
            aktiver_spieler = 0
            easter_egg_triggered = set()
            return True
        except Exception:
            return False

    # --- SETUP CONTROLS ---
    kolonnen_radio = ft.RadioGroup(
        value="3",
        content=ft.Column([
            ft.Radio(value="3", label="3 Kolonnen (Escalero)"),
            ft.Radio(value="1", label="1 Kolonne (Einfach)"),
        ], spacing=4)
    )

    strasse_switch = ft.Switch(
        label="Straße zählt 25 (serviert 30)",
        value=False
    )

    spieler_liste_col = ft.Column(spacing=8)

    def render_spieler_inputs():
        spieler_liste_col.controls.clear()
        for idx, name in enumerate(spieler_namen):
            tf = ft.TextField(
                value=name,
                label=f"Spieler {idx + 1}",
                expand=True,
                on_change=lambda e, i=idx: set_spieler_name(i, e.control.value)
            )
            del_btn = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_color=ft.Colors.RED_400,
                disabled=len(spieler_namen) <= 1,
                on_click=lambda e, i=idx: remove_spieler(i)
            )
            spieler_liste_col.controls.append(ft.Row([tf, del_btn], spacing=6))
        
        add_btn.disabled = len(spieler_namen) >= 8
        page.update()

    def set_spieler_name(idx, val):
        spieler_namen[idx] = val

    def add_spieler(e):
        if len(spieler_namen) < 8:
            spieler_namen.append(f"Spieler {len(spieler_namen) + 1}")
            render_spieler_inputs()

    def remove_spieler(idx):
        if len(spieler_namen) > 1:
            spieler_namen.pop(idx)
            render_spieler_inputs()

    def auslosen(e):
        random.shuffle(spieler_namen)
        render_spieler_inputs()

    add_btn = ft.OutlinedButton("+ Spieler", icon=ft.Icons.PERSON_ADD, on_click=add_spieler)
    shuffle_btn = ft.OutlinedButton("Auslosen", icon=ft.Icons.SHUFFLE, on_click=auslosen)

    def spiel_starten(e=None):
        nonlocal anzahl_kolonnen, strasse_25_regel, spiel_daten, aktiver_spieler, easter_egg_triggered
        for i in range(len(spieler_namen)):
            if not spieler_namen[i].strip():
                spieler_namen[i] = f"Spieler {i + 1}"
        
        anzahl_kolonnen = int(kolonnen_radio.value)
        strasse_25_regel = strasse_switch.value
        aktiver_spieler = 0
        easter_egg_triggered = set()
        
        spiel_daten = {
            s_idx: {k: {} for k in range(anzahl_kolonnen)}
            for s_idx in range(len(spieler_namen))
        }
        speichere_spielstand()
        zeige_spielbrett()

    def spiel_fortsetzen(e):
        if lade_spielstand():
            zeige_spielbrett()

    # --- WERTUNGS-LOGIK ---
    def get_unten_kategorien():
        s_norm, s_serv = (25, 30) if strasse_25_regel else (20, 25)
        return [
            ("Straße", f"{s_norm}/{s_serv}", "strasse", s_norm, s_serv),
            ("Full House", "30/35", "full", 30, 35),
            ("Poker", "40/45", "poker", 40, 45),
            ("Grande", "50/80", "grande", 50, 80),
        ]

    def berechne_kolonne(s_idx, kol):
        daten = spiel_daten[s_idx][kol]
        oben = sum(daten[k] for _, _, k, _ in OBEN_KATEGORIEN if isinstance(daten.get(k), int))
        bonus = 35 if oben >= 63 else 0
        unten = sum(daten[k] for _, _, k, _, _ in get_unten_kategorien() if isinstance(daten.get(k), int))
        return oben, bonus, oben + bonus + unten

    def berechne_partiepunkte():
        partiepunkte = [0] * len(spieler_namen)
        if anzahl_kolonnen != 3 or len(spieler_namen) < 2:
            return partiepunkte

        gewonnene_kols = [0] * len(spieler_namen)
        kol_werte = [1, 2, 4]

        for kol in range(3):
            totals = [berechne_kolonne(s_idx, kol)[2] for s_idx in range(len(spieler_namen))]
            max_val = max(totals)
            if max_val > 0 and totals.count(max_val) == 1:
                sieger = totals.index(max_val)
                partiepunkte[sieger] += kol_werte[kol]
                gewonnene_kols[sieger] += 1

        for s_idx, wins in enumerate(gewonnene_kols):
            if wins == 3:
                partiepunkte[s_idx] += 2

        return partiepunkte

    def ist_spiel_komplett():
        pflichtfelder = 10 * anzahl_kolonnen * len(spieler_namen)
        eingetragen = sum(
            len(spiel_daten[s][k])
            for s in range(len(spieler_namen))
            for k in range(anzahl_kolonnen)
        )
        return eingetragen >= pflichtfelder

    # --- WIN SCREEN ---
    def zeige_win_screen(e=None):
        page.controls.clear()
        partiepunkte = berechne_partiepunkte()
        
        rangliste = []
        for s_idx, name in enumerate(spieler_namen):
            gesamt_punkte = sum(berechne_kolonne(s_idx, k)[2] for k in range(anzahl_kolonnen))
            rangliste.append({
                "name": name,
                "partie": partiepunkte[s_idx],
                "gesamt": gesamt_punkte
            })

        if anzahl_kolonnen == 3 and len(spieler_namen) >= 2:
            rangliste.sort(key=lambda x: (x["partie"], x["gesamt"]), reverse=True)
        else:
            rangliste.sort(key=lambda x: x["gesamt"], reverse=True)

        sieger = rangliste[0]
        medaillen = ["🥇", "🥈", "🥉"]

        karten_liste = ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        for platz, eintrag in enumerate(rangliste):
            icon = medaillen[platz] if platz < 3 else f"{platz + 1}."
            is_first = (platz == 0)
            
            if anzahl_kolonnen == 3 and len(spieler_namen) >= 2:
                punkte_text = f"{eintrag['partie']} Partie-Pkt ({eintrag['gesamt']})"
            else:
                punkte_text = f"{eintrag['gesamt']} Pkt"

            karten_liste.controls.append(
                ft.Container(
                    padding=14,
                    bgcolor=ft.Colors.AMBER_900 if is_first else ft.Colors.GREY_900,
                    border=ft.Border.all(2 if is_first else 1, ft.Colors.AMBER_400 if is_first else ft.Colors.GREY_700),
                    border_radius=12,
                    content=ft.Row([
                        ft.Row([
                            ft.Text(icon, size=22),
                            ft.Text(eintrag["name"], size=16, weight=ft.FontWeight.BOLD)
                        ], spacing=10),
                        ft.Text(punkte_text, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_200 if is_first else ft.Colors.WHITE)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                )
            )

        page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Container(
                    padding=16,
                    content=ft.Column([
                        ft.Text("🏆 Partie beendet!", size=26, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_400),
                        ft.Text(f"Glückwunsch, {sieger['name']}!", size=18),
                        ft.Container(height=10),
                        karten_liste,
                        ft.Container(height=20),
                        ft.Column([
                            ft.Button("Revanche (gleiche Spieler)", icon=ft.Icons.REPLAY, on_click=spiel_starten, height=48, width=300),
                            ft.OutlinedButton("Zurück zum Block", icon=ft.Icons.GRID_ON, on_click=lambda e: zeige_spielbrett(), height=48, width=300),
                            ft.OutlinedButton("Hauptmenü", icon=ft.Icons.HOME, on_click=lambda e: zeige_setup(), height=48, width=300),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)
                )
            )
        )
        page.update()

    # --- POPUP AUSWAHL FÜR ZELLEN ---
    def oeffne_auswahl(s_idx, kol, cat_key, cat_label, basis_wert, serviert_wert=None):
        def wert_setzen(val):
            if val is None:
                spiel_daten[s_idx][kol].pop(cat_key, None)
            else:
                spiel_daten[s_idx][kol][cat_key] = val
            speichere_spielstand()
            dialog.open = False
            if ist_spiel_komplett():
                zeige_win_screen()
            else:
                zeige_spielbrett()
            if cat_key == "B":
                check_buben_easter_egg(s_idx)

        buttons = []
        if serviert_wert is None:
            for anzahl in range(1, 6):
                punkte = anzahl * basis_wert
                buttons.append(
                    ft.Button(
                        f"{anzahl}x   ({punkte} Pkt)",
                        width=240,
                        height=46,
                        on_click=lambda e, p=punkte: wert_setzen(p)
                    )
                )
        else:
            buttons.append(
                ft.Button(
                    f"Nachgeworfen ({basis_wert} Pkt)",
                    width=240,
                    height=48,
                    on_click=lambda e, p=basis_wert: wert_setzen(p)
                )
            )
            buttons.append(
                ft.Button(
                    f"Serviert ({serviert_wert} Pkt)",
                    width=240,
                    height=48,
                    bgcolor=ft.Colors.AMBER_800,
                    color=ft.Colors.WHITE,
                    on_click=lambda e, p=serviert_wert: wert_setzen(p)
                )
            )

        buttons.append(
            ft.OutlinedButton(
                "Streichen (—)",
                width=240,
                height=46,
                on_click=lambda e: wert_setzen(0)
            )
        )

        if cat_key in spiel_daten[s_idx][kol]:
            buttons.append(
                ft.TextButton(
                    "Feld wieder leeren",
                    on_click=lambda e: wert_setzen(None)
                )
            )

        kol_bez = ["I", "II", "III"][kol] if anzahl_kolonnen == 3 else "1"
        dialog_title = f"{spieler_namen[s_idx]} · Kol. {kol_bez}\n{cat_label}"
        beschreibung = KATEGORIE_BESCHREIBUNG.get(cat_key, "")

        dialog_content = [
            ft.Text(
                beschreibung,
                size=12,
                color=ft.Colors.GREY_400,
                text_align=ft.TextAlign.CENTER,
            ),
            *buttons,
        ]

        dialog = ft.AlertDialog(
            title=ft.Text(dialog_title, size=17, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                dialog_content,
                tight=True,
                spacing=8,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        page.overlay.clear()
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    # --- SPIELBRETT (HANDY & DESKTOP RESPONSIVE) ---
    def waehle_spieler(idx):
        nonlocal aktiver_spieler
        aktiver_spieler = idx
        zeige_spielbrett()

    def baue_spieler_tabelle(s_idx, kompakte_breite=False):
        unten_kats = get_unten_kategorien()
        alle_zeilen = []
        for label, sub, key, faktor in OBEN_KATEGORIEN:
            alle_zeilen.append(("oben", label, sub, key, faktor, None))
        alle_zeilen.append(("sum", "Oben", "", "sum_oben", 0, None))
        alle_zeilen.append(("sum", "Bonus", "+35 ab 63", "bonus", 0, None))
        for label, sub, key, norm, serv in unten_kats:
            alle_zeilen.append(("unten", label, sub, key, norm, serv))
        alle_zeilen.append(("total", "GESAMT", "", "total", 0, None))

        zeilen_controls = []
        row_height = 46 if kompakte_breite else 40

        header_cells = [
            ft.Container(
                expand=kompakte_breite,
                width=None if kompakte_breite else 155,
                height=34,
                alignment=ft.Alignment.CENTER_LEFT,
                padding=ft.Padding.only(left=6),
                content=ft.Text("Figur", size=13, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400)
            )
        ]
        for kol in range(anzahl_kolonnen):
            kol_name = ["I", "II", "III"][kol] if anzahl_kolonnen == 3 else "Punkte"
            header_cells.append(
                ft.Container(
                    expand=kompakte_breite,
                    width=None if kompakte_breite else 66,
                    height=34,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Text(kol_name, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_300)
                )
            )
        zeilen_controls.append(ft.Row(header_cells, spacing=5))

        kol_ergebnisse = [berechne_kolonne(s_idx, k) for k in range(anzahl_kolonnen)]

        for typ, label, sub, key, val1, val2 in alle_zeilen:
            is_highlight = typ in ["sum", "total"]
            label_texts = [ft.Text(label, size=14 if kompakte_breite else 13, weight=ft.FontWeight.BOLD if is_highlight else ft.FontWeight.W_500)]
            if sub:
                label_texts.append(ft.Text(sub, size=10, color=ft.Colors.GREY_400))

            row_cells = [
                ft.Container(
                    expand=kompakte_breite,
                    width=None if kompakte_breite else 155,
                    height=row_height,
                    padding=ft.Padding.only(left=8),
                    bgcolor=ft.Colors.BLUE_GREY_900 if is_highlight else ft.Colors.GREY_900,
                    border_radius=6,
                    alignment=ft.Alignment.CENTER_LEFT,
                    content=ft.Column(label_texts, spacing=0, alignment=ft.MainAxisAlignment.CENTER)
                )
            ]

            for kol in range(anzahl_kolonnen):
                oben_sum, bonus_val, kol_total = kol_ergebnisse[kol]
                if typ in ["sum", "total"]:
                    anzeige = str(oben_sum) if key == "sum_oben" else (str(bonus_val) if key == "bonus" else str(kol_total))
                    row_cells.append(
                        ft.Container(
                            expand=kompakte_breite,
                            width=None if kompakte_breite else 66,
                            height=row_height,
                            bgcolor=ft.Colors.BLUE_GREY_900,
                            border_radius=6,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(anzeige, weight=ft.FontWeight.BOLD, size=15 if key == "total" else 14)
                        )
                    )
                else:
                    eintrag = spiel_daten[s_idx][kol].get(key)
                    if eintrag is None:
                        text_str = ""
                        bg = ft.Colors.GREY_900
                        txt_col = ft.Colors.WHITE
                    elif eintrag == 0:
                        text_str = "—"
                        bg = ft.Colors.GREY_800
                        txt_col = ft.Colors.RED_300
                    else:
                        text_str = str(eintrag)
                        is_serviert = (typ == "unten" and eintrag == val2)
                        bg = ft.Colors.AMBER_900 if is_serviert else ft.Colors.TEAL_900
                        txt_col = ft.Colors.AMBER_200 if is_serviert else ft.Colors.WHITE

                    row_cells.append(
                        ft.Container(
                            expand=kompakte_breite,
                            width=None if kompakte_breite else 66,
                            height=row_height,
                            bgcolor=bg,
                            border=ft.Border.all(1, ft.Colors.GREY_700),
                            border_radius=6,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(text_str, weight=ft.FontWeight.BOLD, color=txt_col, size=15),
                            on_click=lambda e, s=s_idx, k=kol, ck=key, cl=label, v1=val1, v2=val2: oeffne_auswahl(s, k, ck, cl, v1, v2)
                        )
                    )

            zeilen_controls.append(ft.Row(row_cells, spacing=5))

        return ft.Column(zeilen_controls, spacing=5)

    def zeige_spielbrett():
        page.controls.clear()
        partiepunkte = berechne_partiepunkte()
        mobil = is_mobile()

        if mobil:
            header = ft.Row([
                ft.Text("🎲 Escalero", size=20, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.IconButton(icon=ft.Icons.MENU_BOOK, tooltip="Regeln / Rules", on_click=zeige_regeln_dialog),
                    ft.IconButton(icon=ft.Icons.EMOJI_EVENTS, icon_color=ft.Colors.AMBER_400, tooltip="Auswertung", on_click=zeige_win_screen),
                    ft.IconButton(icon=ft.Icons.HOME, tooltip="Hauptmenü", on_click=lambda e: zeige_setup()),
                ], spacing=0)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

            tabs_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)
            for idx, name in enumerate(spieler_namen):
                is_active = (idx == aktiver_spieler)
                gesamt_s = sum(berechne_kolonne(idx, k)[2] for k in range(anzahl_kolonnen))
                if anzahl_kolonnen == 3 and len(spieler_namen) >= 2:
                    sub_info = f"{partiepunkte[idx]} P-Pkt · {gesamt_s}"
                else:
                    sub_info = f"{gesamt_s} Pkt"

                tabs_row.controls.append(
                    ft.Container(
                        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                        bgcolor=ft.Colors.AMBER_800 if is_active else ft.Colors.GREY_800,
                        border=ft.Border.all(1.5 if is_active else 1, ft.Colors.AMBER_300 if is_active else ft.Colors.GREY_700),
                        border_radius=10,
                        on_click=lambda e, i=idx: waehle_spieler(i),
                        content=ft.Column([
                            ft.Text(name, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text(sub_info, size=11, color=ft.Colors.AMBER_100 if is_active else ft.Colors.GREY_400)
                        ], spacing=1, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                    )
                )

            prev_idx = (aktiver_spieler - 1) % len(spieler_namen)
            next_idx = (aktiver_spieler + 1) % len(spieler_namen)
            nav_bar = ft.Row([
                ft.OutlinedButton(
                    f"◀ {spieler_namen[prev_idx]}",
                    expand=True,
                    disabled=len(spieler_namen) <= 1,
                    on_click=lambda e: waehle_spieler(prev_idx)
                ),
                ft.Button(
                    f"{spieler_namen[next_idx]} ▶",
                    expand=True,
                    disabled=len(spieler_namen) <= 1,
                    on_click=lambda e: waehle_spieler(next_idx)
                )
            ], spacing=10)

            page.add(
                ft.SafeArea(
                    expand=True,
                    content=ft.Container(
                        padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                        content=ft.Column([
                            header,
                            tabs_row,
                            ft.Divider(height=6),
                            ft.Container(
                                expand=True,
                                content=ft.Column(
                                    [baue_spieler_tabelle(aktiver_spieler, kompakte_breite=True)],
                                    scroll=ft.ScrollMode.AUTO
                                )
                            ),
                            nav_bar
                        ], spacing=6, expand=True)
                    )
                )
            )
        else:
            header = ft.Row([
                ft.Row([
                    ft.Text("🎲 Escalero", size=24, weight=ft.FontWeight.BOLD),
                    ft.Text(
                        f"({len(spieler_namen)} Spieler · {anzahl_kolonnen} Kolonnen" + (" · Straße 25)" if strasse_25_regel else ")"),
                        color=ft.Colors.GREY_400
                    ),
                ]),
                ft.Row([
                    ft.IconButton(icon=ft.Icons.MENU_BOOK, tooltip="Regeln / Rules", on_click=zeige_regeln_dialog),
                    ft.OutlinedButton("🏆 Auswertung", on_click=zeige_win_screen),
                    ft.Button("Menü", icon=ft.Icons.HOME, on_click=lambda e: zeige_setup())
                ], spacing=10)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

            spieler_cards = ft.Row(spacing=15, scroll=ft.ScrollMode.ALWAYS, vertical_alignment=ft.CrossAxisAlignment.START)
            for s_idx, name in enumerate(spieler_namen):
                gesamt_s = sum(berechne_kolonne(s_idx, k)[2] for k in range(anzahl_kolonnen))
                if anzahl_kolonnen == 3 and len(spieler_namen) >= 2:
                    badge = ft.Container(
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        bgcolor=ft.Colors.AMBER_800 if partiepunkte[s_idx] > 0 else ft.Colors.GREY_800,
                        border_radius=12,
                        content=ft.Text(f"{partiepunkte[s_idx]} Partie-Pkt", size=12, weight=ft.FontWeight.BOLD)
                    )
                else:
                    badge = ft.Text(f"Σ {gesamt_s}", size=14, color=ft.Colors.AMBER_400, weight=ft.FontWeight.BOLD)

                spieler_cards.controls.append(
                    ft.Container(
                        padding=10,
                        border=ft.Border.all(1, ft.Colors.GREY_700),
                        border_radius=10,
                        content=ft.Column([
                            ft.Row([ft.Text(name, size=16, weight=ft.FontWeight.BOLD), badge], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            baue_spieler_tabelle(s_idx, kompakte_breite=False)
                        ], spacing=6)
                    )
                )

            page.add(
                ft.Container(
                    padding=20,
                    expand=True,
                    content=ft.Column([
                        header,
                        ft.Divider(),
                        ft.Container(content=spieler_cards, expand=True)
                    ], expand=True)
                )
            )
        page.update()

    # --- SETUP ---
    def zeige_setup():
        page.controls.clear()
        render_spieler_inputs()
        
        action_buttons = [
            ft.Button("Neues Spiel starten", icon=ft.Icons.PLAY_ARROW, on_click=spiel_starten, height=48, expand=True)
        ]
        
        if os.path.exists(SAVE_FILE):
            action_buttons.append(
                ft.OutlinedButton(
                    "Fortsetzen", 
                    icon=ft.Icons.RESTORE, 
                    on_click=spiel_fortsetzen, 
                    height=48,
                    expand=True
                )
            )

        page.add(
            ft.SafeArea(
                expand=True,
                content=ft.Container(
                    padding=16,
                    content=ft.Column([
                        ft.Row([
                            ft.Text("🎲 Escalero", size=26, weight=ft.FontWeight.BOLD),
                            ft.IconButton(icon=ft.Icons.MENU_BOOK, tooltip="Regeln / Rules", on_click=zeige_regeln_dialog),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Text("Der Erste in der Liste beginnt.", size=13, color=ft.Colors.GREY_400),
                        ft.Row([add_btn, shuffle_btn], spacing=10),
                        spieler_liste_col,
                        ft.Divider(),
                        kolonnen_radio,
                        strasse_switch,
                        ft.Container(height=8),
                        ft.Row(action_buttons, spacing=10)
                    ], scroll=ft.ScrollMode.AUTO, spacing=10)
                )
            )
        )
        page.update()

    zeige_setup()

ft.run(main, assets_dir="assets")
