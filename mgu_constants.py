"""Konstanten: Regler-Grenzen, Namen der Familien, Regeln und Preisarten, Farben und Presets."""

# --- Primäransicht ------------------------------------------------------------------------------------------------------------------------
BEISPIELE = ("bild", "vier", "leiter", "ueberzahlt")
BEISPIEL_NAMEN = {
    "bild": "Bild: Standorte und Kunden",
    "vier": "Vier Mengen mit Gleichstand",
    "leiter": "Leiter (k = 3)",
    "ueberzahlt": "Leiter und drei Einzelelemente",
}
BEISPIEL_HILFE = {
    "bild": "Kunden und Standorte auf einer quadratischen Karte; ein Standort deckt alle Kunden im Kreis. Alle Standorte kosten 1.",
    "vier": "Elemente 1 bis 4 und die Mengen {1,2}, {1,3}, {1,4}, {2,3}, alle mit Kosten 1: Schon der erste Schritt ist ein Gleichstand.",
    "leiter": "14 Elemente, fünf Mengen: gierig nimmt drei Mengen, zwei genügen.",
    "ueberzahlt": "Die Leiter mit drei zusätzlichen Elementen, die nur in je einer eigenen Menge liegen.",
}
KUNDEN_MIN, KUNDEN_MAX, KUNDEN_DEFAULT = 20, 60, 40
STANDORTE_MIN, STANDORTE_MAX, STANDORTE_DEFAULT = 10, 30, 20
RADIUS_MIN, RADIUS_MAX, RADIUS_DEFAULT, RADIUS_SCHRITT = 0.15, 0.35, 0.25, 0.01
SEED_MAX, SEED_DEFAULT = 999, 1

# --- Messfamilien -------------------------------------------------------------------------------------------------------------------------
FAMILIEN = ("zufall_kosten", "zufall_eins", "kreise_eins", "kreise_kosten", "schichten_linear", "schichten_zyklisch", "steiner")
ZUSATZ = ("stundensatz_linear", "stundensatz_zyklisch")
FAMILIE_NAMEN = {
    "zufall_kosten": "Zufall mit Kosten (200 Elemente, 1000 Mengen)",
    "zufall_eins": "Zufall, Einheitskosten (100 Elemente, 500 Mengen)",
    "kreise_eins": "Kreise, Einheitskosten (300 Kunden)",
    "kreise_kosten": "Kreise mit Kosten (300 Kunden)",
    "schichten_linear": "Schichten, linear (24 Stunden)",
    "schichten_zyklisch": "Schichten, zyklisch (24 Stunden)",
    "steiner": "Steiner-Tripel (v = 9, 15, 27, 45)",
    "stundensatz_linear": "Zusatz: Stundensatz je Beginn, linear",
    "stundensatz_zyklisch": "Zusatz: Stundensatz je Beginn, zyklisch",
}
FAMILIE_KURZ = {
    "zufall_kosten": "Zufall Kosten",
    "zufall_eins": "Zufall Einheit",
    "kreise_eins": "Kreise Einheit",
    "kreise_kosten": "Kreise Kosten",
    "schichten_linear": "Schicht linear",
    "schichten_zyklisch": "Schicht zyklisch",
    "steiner": "Steiner",
    "stundensatz_linear": "Satz je Beginn linear",
    "stundensatz_zyklisch": "Satz je Beginn zyklisch",
}
FAMILIE_HILFE = {
    "zufall_kosten": "Jede Menge enthält jedes Element mit Wahrscheinlichkeit 2 %; Kosten 1 bis 100.",
    "zufall_eins": "Jede Menge enthält jedes Element mit Wahrscheinlichkeit 4 %; alle Kosten 1.",
    "kreise_eins": "300 Kunden und höchstens 150 Standorte auf einem Gitter, Radius 1200 von 10000; alle Standorte kosten 1.",
    "kreise_kosten": "Wie Kreise Einheit, Kosten 50 bis 150 je Standort.",
    "schichten_linear": "Schichten von 4, 6, 8 oder 9 Stunden innerhalb eines Tages; Kosten Länge mal Stundensatz je Schicht.",
    "schichten_zyklisch": "Wie linear, aber Schichten dürfen über Mitternacht laufen.",
    "steiner": "Elemente sind Tripel, Mengen sind Punkte; jede Wahl muss jedes Tripel treffen. Feste Systeme ohne Zufall.",
    "stundensatz_linear": "Wie Schicht linear, aber ein Stundensatz je Beginnstunde: Alle Längen mit gleichem Beginn kosten je Stunde gleich viel.",
    "stundensatz_zyklisch": "Wie Schicht zyklisch, mit einem Stundensatz je Beginnstunde.",
}
STEINER_V = (9, 15, 27, 45)
INSTANZ_MIN, INSTANZ_MAX = 0, 29

# --- Gleichstandsregeln und Preisarten --------------------------------------------------------------------------------------------------------
REGELN = ("index", "zufall", "selten")
REGEL_NAMEN = {"index": "kleinster Index", "zufall": "zufällig", "selten": "seltene zuerst"}
REGEL_HILFE = {
    "index": "Unter gleich guten Mengen gewinnt die mit der kleinsten Nummer (hier die Reihenfolge der Liste).",
    "zufall": "Unter gleich guten Mengen wird gleichverteilt gewürfelt; mehrere Läufe, der beste zählt.",
    "selten": ("Unter gleich guten Mengen gewinnt die mit der größten Summe von 1 geteilt durch die Zahl der Mengen je neuem Element, dann die kleinste "
               "Nummer. Liegt jedes Element in gleich vielen Mengen (zyklische Schichten, Steiner-Systeme), zählt damit nur die Zahl der neuen Elemente."),
}
LAEUFE_MIN, LAEUFE_MAX, LAEUFE_DEFAULT = 1, 50, 20
TIESEED_MAX = 999

PREISARTEN = ("alpha", "einzeln", "einzeln_auf", "anteil")
PREIS_NAMEN = {
    "alpha": "alle durch α",
    "einzeln": "einzeln geteilt",
    "einzeln_auf": "einzeln + aufgefüllt",
    "anteil": "Anteil ohne Lauf",
}
SCHRANKEN = ("garantie_h", "preis_alpha", "einzeln", "einzeln_auf", "anteil")
SCHRANKE_NAMEN = {
    "garantie_h": "Kosten durch H(d)",
    "preis_alpha": "Preise durch α",
    "einzeln": "einzeln geteilt",
    "einzeln_auf": "einzeln + aufgefüllt",
    "anteil": "Anteil ohne Lauf",
}
SCHRANKE_HILFE = {
    "garantie_h": "Die gierigen Kosten ohne Ausdünnen, geteilt durch H(d) = 1 + 1/2 + ... + 1/d (d = größte Menge). So wird aus der Garantie eine Schranke.",
    "preis_alpha": "Lehrbuchfassung (Dual Fitting): alle Preise durch die größte Überzahlung α teilen.",
    "einzeln": "Eigene Fassung: jeden Preis nur durch die größte Überzahlung der Mengen teilen, in denen sein Element liegt.",
    "einzeln_auf": "Eigene Fassung: nach dem einzelnen Teilen die Preise der Reihe nach anheben, bis eine Menge des Elements dicht ist.",
    "anteil": "Ohne jeden Lauf: je Element die kleinsten Kosten je Element unter seinen Mengen.",
}

FALLEN = ("leiter", "harmonisch")
FALLE_NAMEN = {"leiter": "Leiter", "harmonisch": "H(n)-Falle"}
LEITER_MIN, LEITER_MAX, LEITER_DEFAULT = 2, 7, 3
HN_MIN, HN_MAX, HN_DEFAULT = 2, 12, 4

# Standard der Experimente
E1_FAMILIE, E2_FAMILIE, E3_FAMILIE = "kreise_eins", "kreise_eins", "kreise_eins"

# Median-Lücken-Instanz je Familie (Regel: Lücke am nächsten am Familienmedian, bei Gleichstand die kleinste Nummer); ein Test hält sie an der Tabelle fest.
PRESET_INSTANZ = {"zufall_eins": 4, "stundensatz_zyklisch": 6, "kreise_eins": 19}

# --- Farben -------------------------------------------------------------------------------------------------------------------------------
FARBE_GEWAEHLT = "#2F6B65"
FARBE_NEU = "#E08E0B"
FARBE_OFFEN = "#c0392b"
FARBE_GRAU = "rgba(140,140,140,0.65)"
FARBE_BLAU = "#4c78a8"

# --- Presets ------------------------------------------------------------------------------------------------------------------------------
PRESET_NAMEN = (
    "Gierig Schritt für Schritt",
    "Vier Mengen, ein Gleichstand",
    "Die Leiter: 3 statt 2",
    "Neustarts auf Einheitskosten",
    "Die versteckte Regel der Liste",
    "Zertifikat über 2, Lösung nahe 1,1",
)
PRESETS = {
    "Gierig Schritt für Schritt": {},
    "Vier Mengen, ein Gleichstand": {"beispiel": "vier"},
    "Die Leiter: 3 statt 2": {"beispiel": "leiter", "e4_falle": "leiter", "e4_k": 3},
    "Neustarts auf Einheitskosten": {"e2_familie": "zufall_eins", "e2_inst": PRESET_INSTANZ["zufall_eins"], "e2_regel": "zufall",
                                     "e2_laeufe": 20, "e2_seed": 0},
    "Die versteckte Regel der Liste": {"e2_familie": "stundensatz_zyklisch", "e2_inst": PRESET_INSTANZ["stundensatz_zyklisch"], "e2_regel": "index"},
    "Zertifikat über 2, Lösung nahe 1,1": {"e3_familie": "kreise_eins", "e3_inst": PRESET_INSTANZ["kreise_eins"], "e3_preise": "alpha"},
}
PRESET_HELP = {
    "Gierig Schritt für Schritt": "Standard: 40 Kunden und 20 Standorte als Bild; Schritt für Schritt mit Kandidatentabelle.",
    "Vier Mengen, ein Gleichstand": "Vier Mengen mit je zwei Elementen: Der kleinste Index nimmt drei, zwei genügen.",
    "Die Leiter: 3 statt 2": "Gebaute Falle: gierig nimmt drei Mengen, zwei genügen (auch in Experiment 4).",
    "Neustarts auf Einheitskosten": ("Stellt Experiment 2 ein: Zufall mit Einheitskosten, 20 Läufe. Auf dieser nach Regel gewählten Instanz bringt die Auswahl "
                                     "gegenüber dem Median eines Zufallslaufs nichts, im Familienmittel schon."),
    "Die versteckte Regel der Liste": ("Stellt Experiment 2 ein: zyklische Schichten mit Stundensatz je Beginn. Bei Gleichstand nimmt der kleinste Index, was "
                                       "früher in der Liste steht, bei gleichem Beginn also die kürzere Schicht. In 27 von 30 ist seltene zuerst besser als der "
                                       "kleinste Index; mit Seltenheit hat das hier nichts zu tun: Jede Stunde liegt in 27 Schichten, die Regel nimmt die "
                                       "Schicht mit den meisten neu gedeckten Stunden. Diese nach Regel gewählte Instanz ist eine der 3 Ausnahmen."),
    "Zertifikat über 2, Lösung nahe 1,1": "Stellt Experiment 3 ein: Kreise mit Einheitskosten, Preise durch α; Beweis und Wahrheit im Vergleich.",
}
# Zu welchem Experiment ein Preset führt (Hinweis unter der Einleitung)
PRESET_ZIEL = {
    "Neustarts auf Einheitskosten": ("e2", "Experiment 2: Wer gewinnt den Gleichstand?"),
    "Die versteckte Regel der Liste": ("e2", "Experiment 2: Wer gewinnt den Gleichstand?"),
    "Zertifikat über 2, Lösung nahe 1,1": ("e3", "Experiment 3: Was kann gierig über sich selbst beweisen?"),
}
