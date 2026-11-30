"""PDF zur Hauptansicht: Instanz, Schritte des gierigen Laufs und Ergebnis (fpdf2, Kernschrift; keine Gedankenstriche und kein Euro-Zeichen,
die die Kernschrift nicht kennt)."""

from __future__ import annotations

from fpdf import FPDF
from fpdf.enums import XPos, YPos


def _sauber(text: str) -> str:
    for alt, neu in (("–", "-"), ("—", "-"), ("−", "-"), ("…", "..."), ("„", '"'), ("“", '"'), ("‚", "'"), ("‘", "'"), ("**", ""), ("≥", ">="), ("≤", "<="),
                     ("·", "*"), ("×", "x"), ("α", "alpha"), ("→", "->")):
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(titel: str, instanz: str, zusammenfassung: str, schritte: list[tuple]) -> bytes:
    """schritte: Zeilen (Schritt, Menge, Kosten, neu gedeckt, Preis je Element, ausgedünnt)."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 15)
    pdf.multi_cell(0, 8, _sauber(titel), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5.5, _sauber(instanz), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)
    pdf.multi_cell(0, 5.5, _sauber(zusammenfassung), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)
    breiten = (18, 30, 22, 30, 38, 32)
    pdf.set_font("Helvetica", "B", 9)
    for text, breite in zip(("Schritt", "Menge", "Kosten", "neu gedeckt", "Preis je Element", "Ausdünnen"), breiten):
        pdf.cell(breite, 7, text, border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for zeile in schritte:
        for wert, breite in zip(zeile, breiten):
            pdf.cell(breite, 6, _sauber(str(wert)), border=1)
        pdf.ln()
    return bytes(pdf.output())
