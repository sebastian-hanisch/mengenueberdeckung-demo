# Gierig wählen: Mengenüberdeckung – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-mengenueberdeckung-demo.streamlit.app/)**

Konzept-Demo zur Frage „Wenig auswählen, sodass alles abgedeckt ist: Wie nah ist man am Optimum, und woher weiß man das?“. Gesucht ist die billigste Auswahl von **Mengen**, in der jedes **Element mindestens einmal** vorkommt (**Mengenüberdeckung**); im Bild sind es Standorte und Kunden. Das ist nicht das Problem der Demo [Set Partitioning](https://github.com/sebastian-hanisch/gewichtete-ueberdeckung-demo): Dort muss jedes Element **genau** einmal gedeckt sein.

## Warum dieses Problem

Das gierige Verfahren (immer die Menge mit den kleinsten Kosten je neu gedecktem Element) ist wenige Zeilen lang und hat eine bekannte Garantie. Offen ist im Einzelfall: Wie nah ist die Lösung wirklich? Die Demo hält drei Aussagen auseinander: die **Garantie** vorab (H(d), d = größte Menge), das **Zertifikat** für diese Instanz (Lösung geteilt durch eine bewiesene untere Schranke) und die **Messung** (Lösung geteilt durch das bewiesene Optimum). Ein Zertifikat gilt dem Modell, nicht der Welt.

## Modell

* m Elemente, n Mengen mit ganzzahligen Kosten c_j ≥ 1; jede Auswahl muss jedes Element mindestens einmal enthalten.
* **Gierig:** wiederholt die Menge mit den kleinsten Kosten je neu gedecktem Element. Gleichstände werden exakt verglichen (ganzzahlig über Kreuz). Gleichstandsregeln: kleinster Index (Standard), zufällig, „seltene zuerst“ (größte Summe 1 durch die Zahl der Mengen je neuem Element, dann Index). Liegt jedes Element in gleich vielen Mengen, zählt bei „seltene zuerst“ nur die Zahl der neuen Elemente: Das gilt in den zyklischen Schichtfamilien (jede Stunde in 27 Schichten) und bei den Steiner-Systemen (jedes Tripel in 3 Mengen; dort, mit Einheitskosten, ist es der kleinste Index).
* **Ausdünnen:** überflüssige Mengen entfernen, teuerste zuerst, dann kleinster Index. Die Befunde unten sagen jeweils, ob ausgedünnt wurde.
* **Preis** y_i = Kosten je neu gedecktem Element in dem Schritt, der i deckt (Summe der Preise = Kosten ohne Ausdünnen). **Überzahlung** einer Menge = Preissumme ihrer Elemente durch ihre Kosten, **α** = größte Überzahlung. Preise heißen **zulässig** (dual zulässig), wenn y ≥ 0 ist und keine Menge billiger ist als die Preise ihrer Elemente zusammen; dann ist ihre Summe eine untere Schranke, und bei ganzzahligen Kosten darf man sie aufrunden.

Die Formeln stehen im Ausklapper „📐 Mathematische Formulierung“ der App.

## Methodik

Fünf untere Schranken ohne LP-Löser:

| Schranke | Was sie tut |
|---|---|
| Kosten durch H(d) | die gierigen Kosten ohne Ausdünnen durch H(d) = 1 + 1/2 + … + 1/d (die Garantie als Schranke) |
| Preise durch α | Lehrbuchfassung (Dual Fitting): alle Preise durch die größte Überzahlung teilen |
| einzeln geteilt (eigene Fassung) | jeden Preis nur durch die größte Überzahlung (mindestens 1) der Mengen teilen, in denen sein Element liegt |
| einzeln + aufgefüllt (eigene Fassung) | danach der Reihe nach (Element-Index) jeden Preis anheben, bis eine Menge des Elements dicht ist |
| Anteil ohne Lauf | je Element die kleinsten Kosten je Element unter seinen Mengen; braucht keinen gierigen Lauf |

Die beiden eigenen Fassungen beanspruchen nicht, neu zu sein. Das Optimum kommt aus `scipy.optimize.milp` (HiGHS) mit `mip_rel_gap=0`; „bewiesen“ heißt Status 0, die Wahl deckt und ihr Wert passt zum Zielwert. Der LP-Wert steht in der Tabelle nur als Bezugszahl: So viel kann ein Satz zulässiger Preise höchstens ergeben. Wie man die besten Preise ausrechnet und daraus rundet, zeigt [die Schranke von unten](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo).

**Familien** (eigene Instanzen, **nicht** die OR-Library; Zufall nur über SplitMix64, Koordinaten und Kosten ganzzahlig; Test-Instanzen 0 bis 29, bei Steiner v = 9, 15, 27, 45):

| Familie | m × n | Regel |
|---|---|---|
| Zufall Kosten | 200 × 1000, Dichte 2 % | keine leere Menge, jedes Element in mindestens 2 Mengen; Kosten 1 bis 100 |
| Zufall Einheit | 100 × 500, Dichte 4 % | ebenso, Kosten 1 |
| Kreise Einheit und Kreise Kosten | 300 Kunden, höchstens 150 Standorte | Gitter 0 bis 9999, Radius 1200; Standorte ohne Kunden entfallen; Kosten 1 bzw. 50 bis 150 |
| Schicht linear und zyklisch | 24 × 73 bzw. 96 | Längen 4, 6, 8, 9 Stunden; Kosten Länge × Stundensatz 80 bis 140, je Schicht gezogen |
| Steiner | v = 9 bis 45 | Element = Tripel, Menge = Punkt (nicht Fulkersons A45) |
| Zusatz „Stundensatz je Beginn“ (linear, zyklisch) | wie Schichten | ein Satz je Beginnstunde: alle Längen mit gleichem Beginn haben dieselben Kosten je Stunde (nur für den Gleichstand) |

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen sind Mittel über die Test-Instanzen einer Familie, wenn nichts anderes dasteht. Die Familienzeilen stehen eingefroren in `mgu_tabellen.json` und werden aus den Instanzzeilen berechnet; `tests/test_claims.py` prüft die Zahlen der Befunde gegen die Tabelle bzw. rechnet sie nach und rechnet einen Teil der Instanzzeilen neu; alle rechnet `tools/mgu_make_tables.py --check` neu. Nicht in Tests stehen die Rechenzeiten und der einmalige Vergleich mit dem früheren Messskript. Die Kernaussage steht als Text auch in der App (aus den Familienzeilen gebildet).

### Wie weit liegt gierig vom Optimum? (kleinster Index, % über dem bewiesenen Optimum)

| | Zufall Kosten | Zufall Einheit | Kreise Einheit | Kreise Kosten | Schicht linear | Schicht zyklisch | Steiner |
|---|---|---|---|---|---|---|---|
| ohne Ausdünnen | 12,0 | 11,4 | 16,1 | 14,8 | 22,3 | 15,6 | 1,4 |
| ausgedünnt (größte Instanz) | 5,0 (9,9) | 11,4 (23,5) | 12,8 (23,3) | 7,8 (15,2) | 18,7 (41,4) | 14,3 (27,8) | 1,4 (5,6) |
| optimal | 0/30 | 2/30 | 0/30 | 0/30 | 0/30 | 0/30 | 3/4 |

Ausgedünnt liegt das Familienmittel zwischen 1,4 und 18,7 %; einzelne Instanzen liegen bis 41,4 % darüber (Schicht linear). Ausdünnen ändert bei Zufall Einheit und Steiner nichts; bei Zufall Kosten nimmt es im Mittel mehr als die Hälfte des Abstands weg (12,0 auf 5,0 %). Vorab zugesagt ist nur ein Vielfaches: H(d) im Familienmittel 2,8 bis 3,7.

### Wer gewinnt den Gleichstand? (ausgedünnt, % über dem Optimum)

| | ZK | ZE | KrE | KrK | SL | SZ | St |
|---|---|---|---|---|---|---|---|
| kleinster Index, ein Lauf | 5,0 | 11,4 | 12,8 | 7,8 | 18,7 | 14,3 | 1,4 |
| ein Zufallslauf (Median von 200 je Instanz) | 5,1 | 10,9 | 12,6 | 7,8 | 19,0 | 15,2 | 1,4 |
| Spanne je Instanz, Mittel von kleinstem bis größtem Lauf | 4,0 bis 6,4 | 3,7 bis 22,2 | 5,2 bis 20,9 | 7,6 bis 8,1 | 16,2 bis 20,8 | 11,9 bis 18,4 | 0,0 bis 1,4 |
| bestes von 20 (Läufe 0 bis 19) | 4,1 | 4,4 | 7,8 | 7,6 | 16,2 | 11,9 | 0,0 |
| bestes von 20: Familienmittel je Block, kleinster bis größter der 10 Blöcke | 4,0 bis 4,1 | 4,4 bis 5,3 | 6,7 bis 7,8 | 7,6 | 16,2 | 11,9 bis 12,0 | 0,0 |
| „seltene zuerst“, ein Lauf | 4,8 | 9,0 | 12,4 | 7,8 | 19,4 | 15,0 | 1,4 |

Abkürzungen: ZK/ZE Zufall Kosten/Einheit, KrE/KrK Kreise Einheit/Kosten, SL/SZ Schicht linear/zyklisch, St Steiner.

* **Im Familienmittel** liegt der Median eines Zufallslaufs auf jeder dieser sieben Familien weniger als 1 Punkt vom kleinsten Index entfernt (beim Zusatz unten nicht). Auf der **einzelnen** Instanz kann ein anderer Gleichstand viel ändern (Zeile „Spanne“). Was „bestes von 20“ gewinnt, gewinnt es aus 20 Versuchen mit Auswahl; mit einem einzelnen Lauf ist es nicht vergleichbar.
* **Kreise Kosten:** Nur 46 von 1162 Schritten des Laufs mit kleinstem Index haben einen Gleichstand, und 23 von 30 Instanzen liefern in 200 Läufen immer denselben Wert; bestes von 20 senkt das Mittel von 7,8 (Median) auf 7,6 %. Auch der Anteil der Schritte mit Gleichstand sagt den Nutzen allein nicht voraus: Bei den Steiner-Systemen sind es 82 %, bestes von 20 senkt das Mittel dort aber nur von 1,4 (Median) auf 0,0 % (mehr ist nicht zu holen); bei Kreise Einheit sind es 68 % und 12,6 auf 7,8 %.
* **Zusatz „Stundensatz je Beginn“:** Mit dem kleinsten Index (in der Liste: früherer Beginn zuerst, bei gleichem Beginn die kürzere Schicht) liegt gierig 22,8 % (linear) bzw. 27,8 % (zyklisch) über dem Optimum, ein Zufallslauf im Median 19,2 bzw. 18,2 %, „seltene zuerst“ 12,7 bzw. 10,2 % (besser als der Index in 25 bzw. 27 von 30, schlechter in 5 bzw. 3), bestes von 20 5,4 bzw. 4,6 %. Deutung: Bei exakten Gleichständen entscheidet die Reihenfolge der Liste, also eine Regel, die niemand bewusst gewählt hat (bei gleichem Beginn die kürzere Schicht zuerst). Der Gewinn von „seltene zuerst“ hat mit Seltenheit zyklisch nichts zu tun: Jede Stunde liegt in 27 Schichten, die Regel nimmt dort bei Gleichstand die Schicht mit den meisten neu gedeckten Stunden (dann den kleinsten Index). Linear läuft diese einfache Regel in 27 von 30 Instanzen genauso und kommt im Mittel auf 13,2 statt 12,7 %. Auch der kleinste Index auf der umgekehrt sortierten Liste kommt auf 12,4 bzw. 11,9 %. Auf den sieben Familien oben ist „seltene zuerst“ im Mittel höchstens 2,4 Punkte besser als der Index (Zufall Einheit) und in Schicht linear und zyklisch 0,7 Punkte schlechter (zyklisch ist es auch dort nur die Regel „meiste neue Stunden“).

### Was kann gierig über sich selbst beweisen?

Faktor = ausgedünnte Lösung durch Schranke („bewiesen“) bzw. durch das Optimum („tatsächlich“), kleinster Index, Mittel (in Klammern kleinster bis größter):

| | Zufall Kosten | Zufall Einheit | Kreise Einheit | Kreise Kosten | Schicht linear | Schicht zyklisch | Steiner |
|---|---|---|---|---|---|---|---|
| bewiesen mit Preisen durch α | 1,88 (1,65 bis 2,14) | 2,29 (1,85 bis 2,79) | 2,30 (1,81 bis 2,60) | 2,10 (1,88 bis 2,43) | 1,58 (1,26 bis 1,84) | 1,54 (1,23 bis 1,89) | 2,14 (1,48 bis 2,80) |
| dasselbe mit aufgerundeter Schranke | 1,88 | 2,17 | 2,22 | 2,10 | 1,58 | 1,54 | 2,00 |
| tatsächlich | 1,05 | 1,11 | 1,13 | 1,08 | 1,19 | 1,14 | 1,01 |
| Garantie H(d) | 3,07 | 3,02 | 3,74 | 3,74 | 2,83 | 2,83 | 2,89 |

Die Schranken ohne LP-Löser, Mittel in **Prozent unter dem Optimum** (kleiner ist besser):

| | ZK | ZE | KrE | KrK | SL | SZ | St |
|---|---|---|---|---|---|---|---|
| Kosten durch H(d) | 63,5 | 63,1 | 69,0 | 69,3 | 56,8 | 59,1 | 63,3 |
| Preise durch α | 44,0 | 50,9 | 50,8 | 48,4 | 24,4 | 25,3 | 50,0 |
| Anteil ohne Lauf | 57,1 | 36,9 | 37,7 | 42,0 | 9,0 | 6,6 | 41,7 |
| einzeln geteilt (eigen) | 19,6 | 38,5 | 31,6 | 27,7 | 11,1 | 13,9 | 48,3 |
| einzeln + aufgefüllt (eigen) | 13,7 | 26,7 | 21,2 | 17,6 | 3,2 | 5,2 | 42,2 |
| Anteil + aufgefüllt | 16,3 | 28,3 | 25,3 | 22,8 | 4,8 | 5,2 | 41,7 |
| Bezug: LP-Wert | 0,4 | 15,1 | 1,8 | 0,3 | 0,0 | 0,3 | 41,7 |

* **Ein guter Teil der Schwäche liegt am gemeinsamen Teilen durch α.** Teilt man dieselben Preise einzeln, sinkt der mittlere Abstand außerhalb der Steiner-Systeme von 24,4 bis 50,9 % auf 11,1 bis 38,5 % (Steiner: 50,0 auf 48,3 %). In sechs der sieben Familien liegt im Mittel sogar die Anteilsschranke, die gar keinen Lauf braucht, näher am Optimum als Preise durch α. Je Instanz ist sie besser in 30/30 (Zufall Einheit, Kreise Einheit, Schicht linear, Schicht zyklisch), in 27/30 (Kreise Kosten), in 4/4 (Steiner) und in 0/30 (Zufall Kosten). Auf der Leiter ist es umgekehrt: Keine der beiden ist immer besser.
* **Einzeln teilen** ist nach Bauart nie schlechter als Preise durch α. Allein ist es auf einem Teil der Instanzen schwächer als der Anteil (Zufall Einheit 20/30, Schicht linear 21/30, Schicht zyklisch 30/30, Steiner 4/4). Bei den Steiner-Systemen verbessert die Reparatur wenig (42,2 statt 50,0 %), dort liegt auch der LP-Wert 41,7 % unter dem Optimum.
* **Aufgefüllt hilft auch dem Anteil** (Zeile „Anteil + aufgefüllt“): Gegenüber ihm gewinnt die Fassung aus dem gierigen Lauf (einzeln + aufgefüllt) im Mittel, aus ungerundeten Werten gerechnet, nur 1,5 (Zufall Einheit) bis 5,1 Punkte (Kreise Kosten), in Schicht zyklisch nichts, und bei den Steiner-Systemen liegt Anteil + aufgefüllt 0,5 Punkte näher am Optimum.
* **Der Gleichstand verschiebt auch das Zertifikat:** Bei Zufall Einheit liegt die Schranke Kosten durch α über 200 Gleichstände im Mittel der je Instanz besten bzw. schlechtesten Läufe 41,2 bis 59,0 % unter dem Optimum; das Maximum aus den ersten 20 Schranken ist wieder eine gültige Schranke (43,6 %).
* **Beweis der Optimalität:** Optimal war der Lauf mit kleinstem Index nur in **5** von 184 Instanzen (Zufall Einheit 2, Steiner 3). In den anderen 179 kann ihn keine gültige Schranke beweisen. In den 5 möglichen Fällen reicht keine der fünf Schranken und auch nicht der aufgerundete LP-Wert; alle fünf liegen in den zwei Familien, in denen schon das LP weit weg ist. Auf kleinen Instanzen kann ein Preis-Zertifikat das Optimum sehr wohl beweisen (disjunkte Mengen, die Fallen unten).

### Wo gierig wirklich schlecht wird (gebaut, ohne Gleichstand)

* **Leiter:** gierig nimmt k Mengen, zwei genügen (k = 3 bis 7: Faktor k/2 bei 2^(k+1) − 2 Elementen; k = 2 ist noch optimal). Die Schranke k/α ist dort genau 2, also das Optimum.
* **H(n)-Falle:** gierig zahlt genau H(n), das Optimum ist 1,01 (n = 2 bis 12). Die Schranke Kosten durch α ist auch hier genau 1,01.

Das sind zwei gebaute Familien, keine Regel: Gerade wo gierig hier schlecht ist, beweist das Zertifikat das Optimum.

### Kleine Fälle

* **Vier Mengen** {1,2}, {1,3}, {1,4}, {2,3} mit Kosten 1: Optimum 2. Der kleinste Index nimmt drei. Würfelt man jeden Gleichstand gleichverteilt, liefert die ausgedünnte Lösung 2 mit Wahrscheinlichkeit 3/4 und 3 mit 1/4 (vollständig aufgezählt); das beste von 5 Läufen trifft 2 mit 1023/1024.
* **Eine überzahlte Menge verdirbt alle Preise:** Leiter (k = 3) plus drei Elemente mit eigener Einzelmenge. Gierig 6, Optimum 5. Preise durch α ergeben 4 (eins zu wenig), einzeln geteilt 5, Anteil 34/7 (aufgerundet 5).
* **Vollständig geprüft:** Auf allen 4505 Mengenfamilien über 4 Elemente mit höchstens 5 Mengen (Einheitskosten) gilt für den Lauf mit kleinstem Index α ≤ H(d), jede Schranke ist höchstens das Optimum und gierig höchstens H(d) mal so groß (Brüche, Aufzählung).

## Zweitprüfung der Optima

Die eingefrorenen Optima stammen von HiGHS. `tools/mgu_make_tables.py --gegenprobe` prüft jedes davon mit CP-SAT (OR-Tools, nur in `requirements-dev.txt`; 8 Arbeiter, 20 s je Instanz, Zeitgrenze nur in diesem Werkzeug): CP-SAT findet in keiner Instanz etwas Billigeres, und seine Schranke liegt nie über dem eingefrorenen Wert. Im gespeicherten Lauf beweist CP-SAT 238 der 244 Optima selbst (wie viele es sind, kann je Lauf abweichen): alle Instanzen aus 8 der 9 Familien, bei Zufall Einheit 24 von 30. Die übrigen 6 Optima dieser Familie sind in diesem Lauf **nur mit HiGHS bewiesen** (CP-SAT erreicht dort denselben Wert, aber seine Schranke bleibt darunter).

## Befunde und Korrekturen gegenüber früheren Rechnungen

* Die Instanzen sind bitgleich zu einem früheren, getrennt geschriebenen Messskript (einmaliger Vergleich beim Bau über alle 324 Instanzen einschließlich der Abstimm-Instanzen), gierig, „seltene zuerst“ und ein Zufallslauf ebenfalls; die Mittelwerte zu Abstand, Gleichstand, Beweisfaktoren und Schranken stimmen damit überein.
* **Berichtigt:** Für „bestes von 20“ über zehn Blöcke waren als Spanne der Familienmittel 3,7 bis 6,6 % (Zufall Einheit) angegeben. Diese Zahlen sind die Mittel der je Instanz besten bzw. schlechtesten Blöcke. Die Familienmittel je Block liegen zwischen 4,4 und 5,3 %.
* Neu gerechnet: die Beweisfaktoren mit aufgerundeter Schranke; sie sinken in Zufall Einheit, Kreise Einheit und Steiner etwas (2,29 auf 2,17, 2,30 auf 2,22, 2,14 auf 2,00).
* Auf der nach Regel gewählten Instanz „Zufall Einheit mit Median-Lücke“ (Instanz 4) bringt „bestes von 20“ nichts (bester gleich Median: 19, Optimum 18), obwohl es im Familienmittel von 10,9 auf 4,4 % fällt. Das Beispiel zeigt diese Instanz.
* Ebenso beim Zusatz „Stundensatz je Beginn, zyklisch“: Die nach Regel gewählte Instanz (6) ist eine der 3 von 30, auf denen „seltene zuerst“ schlechter ist als der kleinste Index (2968 gegen 2624). Die Instanzen der Beispiele werden nach der Regel „Lücke am nächsten am Familienmedian, bei Gleichstand die kleinste Nummer“ gewählt, nicht ausgesucht.

## Ehrliche Grenzen

* Selbst erzeugte Instanzen; jede Familie nur in **einer** Größe (Steiner: vier Größen). Wie sich die Abstände mit der Größe ändern, ist nicht gemessen.
* Die Abstände gelten für kleinsten Index und die genannten Regeln. Die Spanne über **alle** Gleichstandsfolgen ist nur an winzigen Fällen vollständig; auf den Messgrößen sind es 200 Stichproben.
* Beim Auffüllen ist nur die Reihenfolge „Element-Index“ gemessen; eine andere Reihenfolge kann die Schranke ändern.
* Die Garantie H(d) gilt für gierig über **alle** Mengen. Nahe an sie heran kommt gierig hier nur in der gebauten H(n)-Falle (Faktor H(n)/1,01). Härtesätze sind Aussagen über den schlechtesten Fall und sagen über diese Instanzen nichts.
* Bedarf 1, alle Mengen aufgezählt. Literaturstellen sind nur als Fundstellen genannt (siehe unten); ein Literatur-Test gegen den Wortlaut eines Lehrbuchbeispiels fehlt.
* Ein Zertifikat beweist etwas über das Modell, nicht über die Welt dahinter.

## Bewusst nicht umgesetzt

* LP, duale LP-Preise und Runden: [die Schranke von unten](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo).
* Lokalsuche und Suchbaum: [Lokalsuche zur Mengenüberdeckung](https://github.com/sebastian-hanisch/mengenueberdeckung-lokalsuche-demo).
* Budgetvariante (höchstens k Mengen, möglichst viel decken, 1 − 1/e): andere Frage, andere Garantie ([Submodularität](https://github.com/sebastian-hanisch/submodularitaet-demo), [über gierig hinaus](https://github.com/sebastian-hanisch/ueber-greedy-demo), [Einflussmaximierung](https://github.com/sebastian-hanisch/einflussmaximierung-demo)).
* GRASP (randomisiert-gierige Neustarts als eigenes Verfahren): [GRASP](https://github.com/sebastian-hanisch/grasp-demo). Hier wird nur der Gleichstand gewürfelt.
* Spezialfälle und Nachbarn: [Knotenüberdeckung](https://github.com/sebastian-hanisch/vertex-cover-demo), [Kantenclique-Überdeckung](https://github.com/sebastian-hanisch/edge-clique-cover-demo), [Schichtplanung](https://github.com/sebastian-hanisch/shift-demo), [Crew Pairing](https://github.com/sebastian-hanisch/crew-pairing-demo), [Standortplanung](https://github.com/sebastian-hanisch/standortplanung-demo) (Dual Ascent, gleiches Denkmuster wie das Auffüllen). Mengenüberdeckung ist kein Matroid-Problem; wann gierig exakt ist, zeigt [Greedy und Tausch](https://github.com/sebastian-hanisch/greedy-austausch-demo).

## Literatur

Zahlen, Instanzen und Messungen dieser Demo sind selbst gerechnet bzw. gebaut; die H(n)-Falle ist hier mit ganzzahligen Kosten gebaut. Fundstellen (von keinem Test geprüft):

* D. P. Williamson und D. B. Shmoys, *The Design of Approximation Algorithms* ([elektronische Ausgabe von 2011](https://www.designofapproxalgs.com/)), Abschnitt 1.6: die Garantie gierig ≤ H(d) · LP ist Theorem 1.12.
* C. Chekuri, [Vorlesungsnotizen zur Überdeckung (CS 583, 2018)](https://courses.grainger.illinois.edu/cs583/sp2018/Notes/covering.pdf), Abschnitt 2.2 und Abbildung 1: ein Beispiel vom Aufbau der Leiter (zwei Mengen genügen, gierig nimmt die Mengen mit 2, 4, …, 2^k Elementen).

## Rechenzeiten

Live rechnet die App Instanzen, gierige Läufe, Preise und Schranken sowie das Optimum des kleinen Bildes. Ungefähre Werte, auf einem Windows-Rechner gemessen (ein Prozess; auf anderen Rechnern oder unter Last andere Zeiten): eine Messinstanz erzeugen wenige hundertstel Sekunden oder weniger, gierig samt aller Preise auf der größten Familie (Zufall Kosten) ebenso, 50 Zufallsläufe dort rund 0,2 bis 0,3 s, das Optimum des Bildes an den Reglerenden (60 Kunden, 30 Standorte, 100 Zufalls-Seeds, nach dem ersten Löseraufruf) wenige hundertstel Sekunden. Die Optima der Messinstanzen sind vorgerechnet: Bei Zufall mit Einheitskosten dauerte eines mit HiGHS auf demselben Rechner etwa 8 bis 16 s (zwei Instanzen, je zweimal gemessen).

## Verifikation

241 Tests in der Testsuite (`pytest tests`):

* **Mini-Instanzen je Einheit** (`test_algorithm.py`): Erzeuger (vektorisierte Ziehung gleich Schleifenfassung, Steiner: jedes Punktepaar genau einmal), exakter Gleichstandsvergleich, Gleichstandsregeln, Ausdünn-Reihenfolge, Preise, Schranken, Fallen für alle Reglerwerte, Verhalten von `exakt` ohne Beweis.
* **Orakel** (`test_oracle_gierig.py`): eine zweite gierige Fassung mit Python-Mengen und Brüchen, Optimum durch Aufzählen gegen HiGHS, jeder Zufallslauf liegt in der vollständigen Aufzählung der Gleichstandsfolgen, Schranken ≤ LP (`linprog`) ≤ Optimum, die 4505 kleinen Mengenfamilien, Steiner v = 9 und 15 durch Aufzählung.
* **Eigenschaften** (`test_eigenschaften_gierig.py`): Schranke ≤ LP ≤ Optimum ≤ ausgedünnt ≤ roh ≤ H(d) · LP, einzeln geteilt nie schlechter als durch α, Auffüllen senkt nie, Kosten mal 7, doppelte Menge, ausgedünnte Lösung ohne überflüssige Menge, Zweig-Tests der Regeln.
* **Randfälle, Verdikte, Zahlen dieser README, Presets** (je Preset die erwartete Verdikt-Zeile), Layout, ausblendbare Regler, AppTest-Rauchtest, Footer, Laufzeit-Importe, `modul_frisch`.
* **Eingefrorene Tabelle:** `python tools/mgu_make_tables.py --check` rechnet alle 244 Instanzzeilen samt Optima neu und vergleicht (ganze Zahlen exakt, Schranken mit relativer Toleranz 1e-9, LP 1e-6).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `mgu_instanzen.py` | Instanzfamilien, Fallen, Zufallslauf-Seeds |
| `mgu_kern.py` | gierig, Gleichstandsregeln, Ausdünnen, Prüfer |
| `mgu_schranken.py` | Preise, Überzahlung, Schranken ohne LP |
| `mgu_exakt.py` | Optimum mit HiGHS (`mip_rel_gap=0`) |
| `mgu_evaluation.py` | Messzeile je Instanz, Familienzeilen, Verdikte |
| `mgu_tabellen.json` | eingefrorene Optima, LP-Bezug, Messzeilen, Familienzeilen |
| `mgu_charts.py`, `mgu_pdf.py` | Abbildungen (Plotly, Achsen gesperrt), PDF |
| `mgu_constants.py`, `mgu_presets.py`, `mgu_layout.py` | Namen und Grenzen, Presets und Permalink, fester Kopf |
| `mgu_rng.py` | SplitMix64 (plattformfest) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tools/mgu_make_tables.py` | erzeugt und prüft die Tabelle (`--check`, `--gegenprobe`) |
| `tests/` | Mini-Instanzen je Einheit, Orakel, Eigenschaften, Randfälle, Verdikte, Zahlen dieser README, Presets, Layout, AppTest |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit bzw. Tests (pytest, OR-Tools nur für die Gegenprobe) |
| `.github/workflows/tests.yml`, `.streamlit/config.toml`, `.gitignore` | CI, Einstellungen |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
python tools/mgu_make_tables.py --check     # alle 244 eingefrorenen Instanzzeilen neu rechnen (dauert einige Minuten)
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy (HiGHS) und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
