import os
import json
import random
import flet as ft

SAVE_FILE = "escalero_save.json"

OBEN_KATEGORIEN = [
    ("Neuner (1)", "9", 1),
    ("Zehner (2)", "10", 2),
    ("Buben (3)", "B", 3),
    ("Damen (4)", "D", 4),
    ("Könige (5)", "K", 5),
    ("Asse (6)", "A", 6),
]

def main(page: ft.Page):
    page.title = "Escalero — Würfelpoker Punktetafel"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    spieler_namen = ["Spieler 1", "Spieler 2"]
    anzahl_kolonnen = 3
    strasse_25_regel = False
    spiel_daten = {}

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
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(daten_zum_speichern, f, ensure_ascii=False, indent=2)

    def lade_spielstand():
        nonlocal spieler_namen, anzahl_kolonnen, strasse_25_regel, spiel_daten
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
            return True
        except Exception:
            return False

    # --- SETUP CONTROLS ---
    kolonnen_radio = ft.RadioGroup(
        value="3",
        content=ft.Row([
            ft.Radio(value="3", label="3 Kolonnen (Escalero)"),
            ft.Radio(value="1", label="1 Kolonne (Einfach)"),
        ])
    )

    strasse_switch = ft.Switch(
        label="Sonderregel: Straße zählt 25 (serviert 30)",
        value=False
    )

    spieler_liste_col = ft.Column(spacing=8)

    def render_spieler_inputs():
        spieler_liste_col.controls.clear()
        for idx, name in enumerate(spieler_namen):
            tf = ft.TextField(
                value=name,
                label=f"Spieler {idx + 1}",
                width=260,
                on_change=lambda e, i=idx: set_spieler_name(i, e.control.value)
            )
            del_btn = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE,
                icon_color=ft.Colors.RED_400,
                disabled=len(spieler_namen) <= 1,
                on_click=lambda e, i=idx: remove_spieler(i)
            )
            spieler_liste_col.controls.append(ft.Row([tf, del_btn]))
        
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
        nonlocal anzahl_kolonnen, strasse_25_regel, spiel_daten
        for i in range(len(spieler_namen)):
            if not spieler_namen[i].strip():
                spieler_namen[i] = f"Spieler {i + 1}"
        
        anzahl_kolonnen = int(kolonnen_radio.value)
        strasse_25_regel = strasse_switch.value
        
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
            (f"Straße ({s_norm}/{s_serv})", "strasse", s_norm, s_serv),
            ("Full House (30/35)", "full", 30, 35),
            ("Poker (40/45)", "poker", 40, 45),
            ("Grande (50/80)", "grande", 50, 80),
        ]

    def berechne_kolonne(s_idx, kol):
        daten = spiel_daten[s_idx][kol]
        oben = sum(daten[k] for _, k, _ in OBEN_KATEGORIEN if isinstance(daten.get(k), int))
        bonus = 35 if oben >= 63 else 0
        unten = sum(daten[k] for _, k, _, _ in get_unten_kategorien() if isinstance(daten.get(k), int))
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
        # 10 eintragbare Kategorien pro Kolonne (6 oben + 4 unten)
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

        # Sortieren: bei 3 Kolonnen erst nach Partiepunkten, dann nach Gesamtpunkten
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
                punkte_text = f"{eintrag['partie']} Partie-Pkt  ({eintrag['gesamt']} Pkt)"
            else:
                punkte_text = f"{eintrag['gesamt']} Punkte"

            karten_liste.controls.append(
                ft.Container(
                    width=450,
                    padding=15,
                    bgcolor=ft.Colors.AMBER_900 if is_first else ft.Colors.GREY_900,
                    border=ft.Border.all(2 if is_first else 1, ft.Colors.AMBER_400 if is_first else ft.Colors.GREY_700),
                    border_radius=12,
                    content=ft.Row([
                        ft.Row([
                            ft.Text(icon, size=24),
                            ft.Text(eintrag["name"], size=18, weight=ft.FontWeight.BOLD)
                        ], spacing=12),
                        ft.Text(punkte_text, size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_200 if is_first else ft.Colors.WHITE)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                )
            )

        page.add(
            ft.Container(
                alignment=ft.Alignment.CENTER,
                padding=ft.Padding.only(top=20),
                content=ft.Column([
                    ft.Text("🏆 Partie beendet!", size=32, weight=ft.FontWeight.BOLD, color=ft.Colors.AMBER_400),
                    ft.Text(f"Herzlichen Glückwunsch, {sieger['name']}!", size=20),
                    ft.Container(height=15),
                    karten_liste,
                    ft.Container(height=25),
                    ft.Row([
                        ft.Button("Revanche (gleiche Spieler)", icon=ft.Icons.REPLAY, on_click=spiel_starten, height=45),
                        ft.OutlinedButton("Zurück zum Block", icon=ft.Icons.GRID_ON, on_click=lambda e: zeige_spielbrett(), height=45),
                        ft.OutlinedButton("Hauptmenü", icon=ft.Icons.HOME, on_click=lambda e: zeige_setup(), height=45),
                    ], alignment=ft.MainAxisAlignment.CENTER, spacing=12)
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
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

        buttons = []
        if serviert_wert is None:
            for anzahl in range(1, 6):
                punkte = anzahl * basis_wert
                buttons.append(
                    ft.Button(
                        f"{anzahl}x  ({punkte} Pkt)",
                        width=220,
                        on_click=lambda e, p=punkte: wert_setzen(p)
                    )
                )
        else:
            buttons.append(
                ft.Button(
                    f"Nachgeworfen ({basis_wert} Pkt)",
                    width=220,
                    on_click=lambda e, p=basis_wert: wert_setzen(p)
                )
            )
            buttons.append(
                ft.Button(
                    f"Serviert ({serviert_wert} Pkt)",
                    width=220,
                    bgcolor=ft.Colors.AMBER_800,
                    color=ft.Colors.WHITE,
                    on_click=lambda e, p=serviert_wert: wert_setzen(p)
                )
            )

        buttons.append(
            ft.OutlinedButton(
                "Streichen (—)",
                width=220,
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

        dialog = ft.AlertDialog(
            title=ft.Text(f"{spieler_namen[s_idx]} · K{kol+1}\n{cat_label}", size=16),
            content=ft.Column(buttons, tight=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        page.overlay.clear()
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    # --- SPIELBRETT ---
    def zeige_spielbrett():
        page.controls.clear()
        unten_kats = get_unten_kategorien()
        partiepunkte = berechne_partiepunkte()

        alle_zeilen = []
        for label, key, faktor in OBEN_KATEGORIEN:
            alle_zeilen.append(("oben", label, key, faktor, None))
        alle_zeilen.append(("sum", "Oben Gesamt", "sum_oben", 0, None))
        alle_zeilen.append(("sum", "Bonus (+35 ab 63)", "bonus", 0, None))
        for label, key, norm, serv in unten_kats:
            alle_zeilen.append(("unten", label, key, norm, serv))
        alle_zeilen.append(("total", "KOLONNE GESAMT", "total", 0, None))

        header = ft.Row([
            ft.Row([
                ft.Text("🎲 Escalero", size=24, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"({len(spieler_namen)} Spieler · {anzahl_kolonnen} Kolonnen" + (" · Straße 25)" if strasse_25_regel else ")"),
                    color=ft.Colors.GREY_400
                ),
                ft.Icon(ft.Icons.CLOUD_DONE, color=ft.Colors.GREEN_400, size=18, tooltip="Automatisch gespeichert")
            ]),
            ft.Row([
                ft.OutlinedButton("🏆 Auswertung", on_click=zeige_win_screen),
                ft.Button("Menü", icon=ft.Icons.HOME, on_click=lambda e: zeige_setup())
            ], spacing=10)
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

        kat_spalte = ft.Column(spacing=4)
        kat_spalte.controls.append(
            ft.Container(
                height=74, 
                width=170, 
                alignment=ft.Alignment.BOTTOM_LEFT, 
                content=ft.Text("Figur", weight=ft.FontWeight.BOLD)
            )
        )

        for typ, label, _, _, _ in alle_zeilen:
            is_highlight = typ in ["sum", "total"]
            kat_spalte.controls.append(
                ft.Container(
                    height=40,
                    width=170,
                    padding=ft.Padding.only(left=8),
                    bgcolor=ft.Colors.BLUE_GREY_900 if is_highlight else ft.Colors.GREY_900,
                    border_radius=5,
                    alignment=ft.Alignment.CENTER_LEFT,
                    content=ft.Text(
                        label,
                        size=13,
                        weight=ft.FontWeight.BOLD if is_highlight else ft.FontWeight.NORMAL
                    )
                )
            )

        spieler_row = ft.Row(spacing=15, scroll=ft.ScrollMode.ALWAYS, vertical_alignment=ft.CrossAxisAlignment.START)

        for s_idx, name in enumerate(spieler_namen):
            kol_row = ft.Row(spacing=4)
            gesamt_alle_kols = 0

            for kol in range(anzahl_kolonnen):
                oben_sum, bonus_val, kol_total = berechne_kolonne(s_idx, kol)
                gesamt_alle_kols += kol_total

                spalte = ft.Column(spacing=4)
                kol_name = ["I", "II", "III"][kol] if anzahl_kolonnen == 3 else "Punkte"
                spalte.controls.append(
                    ft.Container(
                        height=30, width=68, alignment=ft.Alignment.CENTER,
                        content=ft.Text(kol_name, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400)
                    )
                )

                for typ, label, key, val1, val2 in alle_zeilen:
                    if typ in ["sum", "total"]:
                        anzeige = str(oben_sum) if key == "sum_oben" else (str(bonus_val) if key == "bonus" else str(kol_total))
                        spalte.controls.append(
                            ft.Container(
                                height=40, width=68,
                                bgcolor=ft.Colors.BLUE_GREY_900,
                                border_radius=5,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Text(anzeige, weight=ft.FontWeight.BOLD, size=14)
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

                        zelle = ft.Container(
                            height=40, width=68,
                            bgcolor=bg,
                            border=ft.Border.all(1, ft.Colors.GREY_700),
                            border_radius=5,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Text(text_str, weight=ft.FontWeight.BOLD, color=txt_col, size=14),
                            on_click=lambda e, s=s_idx, k=kol, ck=key, cl=label, v1=val1, v2=val2: oeffne_auswahl(s, k, ck, cl, v1, v2)
                        )
                        spalte.controls.append(zelle)

                kol_row.controls.append(spalte)

            if anzahl_kolonnen == 3 and len(spieler_namen) >= 2:
                status_badge = ft.Container(
                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                    bgcolor=ft.Colors.AMBER_800 if partiepunkte[s_idx] > 0 else ft.Colors.GREY_800,
                    border_radius=12,
                    content=ft.Text(f"{partiepunkte[s_idx]} Partie-Pkt", size=12, weight=ft.FontWeight.BOLD)
                )
            else:
                status_badge = ft.Text(f"Σ {gesamt_alle_kols}", size=14, color=ft.Colors.AMBER_400, weight=ft.FontWeight.BOLD)

            karte = ft.Container(
                padding=10,
                border=ft.Border.all(1, ft.Colors.GREY_700),
                border_radius=10,
                content=ft.Column([
                    ft.Row([
                        ft.Text(name, size=16, weight=ft.FontWeight.BOLD),
                        status_badge
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    kol_row
                ], spacing=6)
            )
            spieler_row.controls.append(karte)

        spielfeld = ft.Row([
            kat_spalte,
            ft.Container(content=spieler_row, expand=True)
        ], vertical_alignment=ft.CrossAxisAlignment.START)

        page.add(header, ft.Divider(), spielfeld)
        page.update()

    # --- SETUP ---
    def zeige_setup():
        page.controls.clear()
        render_spieler_inputs()
        
        action_buttons = [
            ft.Button("Neues Spiel starten", icon=ft.Icons.PLAY_ARROW, on_click=spiel_starten, height=45)
        ]
        
        if os.path.exists(SAVE_FILE):
            action_buttons.append(
                ft.OutlinedButton(
                    "Letztes Spiel fortsetzen", 
                    icon=ft.Icons.RESTORE, 
                    on_click=spiel_fortsetzen, 
                    height=45
                )
            )

        page.add(
            ft.Text("🎲 Escalero — Würfelpoker", size=28, weight=ft.FontWeight.BOLD),
            ft.Text("Der Erste in der Liste beginnt.", color=ft.Colors.GREY_400),
            ft.Row([add_btn, shuffle_btn], spacing=10),
            spieler_liste_col,
            ft.Divider(),
            kolonnen_radio,
            strasse_switch,
            ft.Container(height=10),
            ft.Row(action_buttons, spacing=15)
        )
        page.update()

    zeige_setup()

ft.run(main)
