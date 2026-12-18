claude# NTT und Polynommultiplikation in ML-KEM – Lernleitfaden

Dec 10, 2026 · @Robin

## Überblick

Ziel: Am Ende kannst du `NTT`, `NTT⁻¹`, `MultiplyNTTs` und `BaseCaseMultiply` aus FIPS 203 (Algorithmen 9–12) selbst schreiben und jede Zeile begründen. Der Weg dahin führt über fünf Phasen. Jede baut auf der vorherigen auf und endet mit Code, den du gegen eine Referenz testest.

| Phase | Kernfrage | Dein Code am Ende |
| --- | --- | --- |
| 0 | Was wird überhaupt multipliziert? | `schoolbook_negacyclic` als Referenz |
| 1 | Warum hilft „Auswerten an Einheitswurzeln“? | `dft`, `fft`, `poly_mul_fft` (komplex) |
| 2 | Wie funktioniert das mit ganzen Zahlen mod q? | `ntt_ct`, `intt_gs` für n = 8, q = 17 |
| 3 | Was rechnet eine Butterfly algebraisch? | Reste mod Xᵐ − c von Hand nachrechnen |
| 4 | Warum ist die ML-KEM-NTT „unvollständig“? | `mlkem_ntt`, `mlkem_ntt_inv`, `multiply_ntts` |
| 5 | Wie rechnet echter Code schnell? | `montgomery_reduce`, `barrett_reduce` |

So arbeitest du damit:

1. Lies die Erklärung einer Phase und rechne die kleinen Beispiele mit Stift und Papier nach.
2. Schreib den Code selbst, *bevor* du in den Musterlösungen nachsiehst.
3. Teste immer gegen die Schulmethode aus Phase 0. Sie ist langsam, aber garantiert richtig.

Den Code schreibst du selbst. Die Datei `ntt_uebungen.py` enthält für jede Funktion eine leere Hülle mit Hinweisen und fertige Tests. `python3 ntt_uebungen.py 2` prüft zum Beispiel nur Phase 2. Im Dokument steht bei jeder Phase ein Gerüst mit TODOs. Die Musterlösung ist jeweils zugeklappt, und du öffnest sie erst, wenn deine Tests laufen oder du wirklich festsitzt.

## Der rote Faden

### Worum geht es überhaupt?

ML-KEM (früher „Kyber“) ist ein Verfahren, mit dem zwei Parteien einen gemeinsamen geheimen Schlüssel vereinbaren. Es soll auch Angriffen mit Quantencomputern standhalten. Intern rechnet es ständig mit großen Polynomen, und am teuersten ist deren Multiplikation. Die NTT ist der Trick, der sie schnell macht. Sie ist also **kein Teil der Verschlüsselungsidee**, sondern ein Rechenverfahren. Die Sicherheit kommt woanders her.

### Die eine Idee

**Polynome multiplizieren ist teuer, Zahlen multiplizieren ist billig.** Also zerlegst du große Polynome in kleine Stücke, multiplizierst die Stücke einzeln und setzt das Ergebnis wieder zusammen:

```text
   a(X), b(X)  ──── direkt multiplizieren: langsam, O(n²) ────►  c(X)
       │                                                          ▲
       │ NTT                                                      │ NTT⁻¹
       │ O(n log n)                                               │ O(n log n)
       ▼                                                          │
   â, b̂ (Werte) ──── einzeln multiplizieren: billig, O(n) ────►  ĉ (Werte)
```

Logarithmen machen etwas Ähnliches: Statt zwei Zahlen zu multiplizieren, wechselst du die Darstellung, addierst und wechselst zurück. Der Umweg lohnt sich, weil die Operation in der anderen Darstellung einfacher ist.

### Wie die Phasen zusammenhängen

Jede Phase löst ein Problem, das die vorherige offen lässt:

| Phase | Was sie beiträgt | Was danach noch fehlt |
| --- | --- | --- |
| 0 | Die Aufgabe und eine langsame, sichere Lösung | Sie ist zu langsam |
| 1 | Den schnellen Umweg über Punktwerte | Rundungsfehler, und der Ring ist Xⁿ − 1 statt Xⁿ + 1 |
| 2 | Denselben Umweg exakt mod q und für Xⁿ + 1 | Warum klappt das, und was tun, wenn es kein passendes ψ gibt? |
| 3 | Die Erklärung: Eine Butterfly bildet Reste | Nichts, das ist das Werkzeug für Phase 4 |
| 4 | Die echte ML-KEM-NTT, eine Ebene früher gestoppt | `% q` ist in C langsam |
| 5 | Schnelles Reduzieren ohne Division | Nichts |

### Das ganze Verfahren in Mini (n = 2, q = 17)

Gesucht ist (1 + 2X) · (3 + X) mod X² + 1.

**Direkt:** 3 + 7X + 2X². Mit X² = −1 wird daraus **1 + 7X**.

**Mit NTT:** Mod 17 ist 4² = 16 ≡ −1. Also ist X² + 1 = (X − 4)(X + 4), und die Nullstellen sind 4 und −4.

1. **Auswerten:** a(4) = 9, a(−4) = −7 ≡ 10. Ebenso b(4) = 7, b(−4) = −1 ≡ 16.
2. **Einzeln multiplizieren:** 9 · 7 = 63 ≡ 12 und 10 · 16 = 160 ≡ 7.
3. **Zurückrechnen:** Gesucht ist c₀ + c₁X mit c₀ + 4c₁ = 12 und c₀ − 4c₁ = 7.
   - Addieren: 2c₀ = 19 ≡ 2, also c₀ = 1.
   - Subtrahieren: 8c₁ = 5, also c₁ = 5 · 8⁻¹ = 5 · 15 = 75 ≡ 7.

Das ergibt wieder **1 + 7X**. Alles Weitere in diesem Leitfaden ist dieses Verfahren in größer.

Warum gerade die Nullstellen von X² + 1? Weil dort X² + 1 = 0 ist. Das Wegwerfen von Vielfachen von X² + 1 ändert die Werte an diesen Stellen also nicht.

### Videos und Webseiten zum Einstieg

- Video (EN, 9 min): Cryptography 101, [Kyber (ML-KEM) – Post-Quantum Cryptography Explained](https://www.youtube.com/watch?v=G-A1d6P_1yo). Zeigt, in welches Verfahren die NTT eingebaut ist.
- Webseite (EN): Filippo Valsorda, [Enough Polynomials and Linear Algebra to Implement Kyber](https://words.filippo.io/kyber-math/). Erklärt Polynome, modulare Arithmetik, NTT und Matrizen aus Sicht eines Programmierers. Guter Begleittext für den ganzen Leitfaden.

Unbekannte Begriffe und Zeichen findest du im [Glossar](#glossar) am Ende.

## Phase 0: Polynomringe und modulare Arithmetik

In ML-KEM ist jedes Rechenobjekt ein Polynom mit 256 Koeffizienten in ℤ₃₃₂₉. Die teuerste Operation ist das Produkt zweier solcher Polynome. Alles Weitere in diesem Leitfaden dient nur dazu, diese eine Operation von rund 65.000 auf rund 3.600 Multiplikationen zu drücken (Rechnung in Phase 4).

### Einfach erklärt

**Rechnen mod q** kennst du von der Uhr: 10 Uhr plus 5 Stunden ist 3 Uhr, weil bei 12 neu gezählt wird. Hier wird bei q neu gezählt. So bleiben alle Zahlen klein.

**Rechnen mod Xⁿ + 1** macht dasselbe mit dem Grad. Multiplizierst du zwei Polynome, wird das Ergebnis zu lang. Alles, was über Xⁿ⁻¹ hinausragt, kommt vorne wieder herein, aber mit umgedrehtem Vorzeichen:

```text
n = 4, es gilt X⁴ = −1

Position:    0    1    2    3  │  4    5    6
             ▲    ▲    ▲       │  │    │    │
             └────┼────┼───────┼─ −    │    │
                  └────┼───────┼────── −    │
                       └───────┼─────────── −
```

Kurz gesagt: **mod q hält die Zahlen klein, mod Xⁿ + 1 hält die Polynome kurz.**

Ein **Ring** ist einfach eine Menge, in der du addieren, subtrahieren und multiplizieren kannst, ohne sie zu verlassen. Dividieren muss nicht immer gehen.

**Einheitswurzeln** sind Zahlen, deren Potenzen im Kreis laufen und wieder bei 1 ankommen. Die Länge des Kreises ist die **Ordnung**:

```text
Potenzen von 4 mod 17:   1 → 4 → 16 → 13 → 1            Ordnung 4
Potenzen von 2 mod 17:   1 → 2 → 4 → 8 → 16 → 15 → 13 → 9 → 1     Ordnung 8
```

Nach der Hälfte des Kreises steht immer 16 ≡ −1. Dieses „Halbzeit = −1“ ist der Grund, warum später überall Paare +x und −x auftauchen.

**Verbindung zu den nächsten Phasen:** Die Schulmethode hier ist dein Prüfmaßstab. Alles Schnellere muss genau dasselbe Ergebnis liefern.

### Der Ring R\_q

```latex
R_q = \mathbb{Z}_q[X]/(X^n + 1), \qquad n = 256,\; q = 3329
```

Das bedeutet zweierlei:

- **Koeffizienten mod q:** Jede Zahl liegt in {0, …, q−1}. Nach jeder Addition oder Multiplikation reduzierst du mod q.
- **Polynom mod Xⁿ + 1:** Du darfst Xⁿ durch −1 ersetzen. Ein Term a·X^(n+k) wird also zu −a·X^k. Er „wickelt“ sich mit umgedrehtem Vorzeichen nach vorne. Das heißt **negazyklische Faltung**.

Zum Vergleich: Mod Xⁿ − 1 würde der Term ohne Vorzeichenwechsel nach vorne wandern. Das ist die **zyklische Faltung**, die die klassische FFT berechnet. Der Unterschied ist später wichtig.

### Mini-Beispiel (n = 4, q = 17)

(1 + 2X) · (3X² + X³) = 3X² + X³ + 6X³ + 2X⁴ = 3X² + 7X³ + 2X⁴

Mit X⁴ = −1 wird 2X⁴ zu −2. Ergebnis: −2 + 3X² + 7X³, also mod 17 die Koeffizienten \[15, 0, 3, 7\].

### Was du aus der Zahlentheorie brauchst

- **Inverses mod q:** a⁻¹ mit a·a⁻¹ ≡ 1. In Python: `pow(a, -1, q)`. Es existiert für jedes a ≠ 0, weil q prim ist.
- **Kleiner Satz von Fermat:** a^(q−1) ≡ 1 mod q für a ≠ 0. Daraus folgt: Die Ordnung jedes Elements teilt q − 1.
- **Ordnung:** das kleinste k > 0 mit aᵏ ≡ 1. Beispiel: 3 hat mod 17 die Ordnung 16, und 17 hat mod 3329 die Ordnung 256.
- **Primitive m-te Einheitswurzel:** ein ω mit Ordnung genau m. Sie existiert genau dann, wenn m | (q − 1). Du findest sie so: Nimm ein beliebiges g, setze ω = g^((q−1)/m) und prüfe, ob die Ordnung wirklich m ist.

Die entscheidende Rechnung für später: q − 1 = 3328 = 2⁸ · 13. Also existiert eine primitive **256-te** Einheitswurzel mod 3329, aber keine **512-te**. Behalte das im Kopf, es erklärt Phase 4.

### Code

```python
def schoolbook_negacyclic(a, b, q):
    n = len(a)
    c = [0] * n
    for i in range(n):
        for j in range(n):
            # TODO: Wohin gehört a[i]*b[j]?
            #       Fall 1: i + j < n
            #       Fall 2: i + j >= n  (Was gilt für X^n?)
            pass
    return c

def order(a, q):
    # TODO: kleinstes k > 0 mit a^k ≡ 1 mod q
    ...

def primitive_root_of_unity(m, q):
    # TODO: g^((q-1)/m) ist immer eine m-te Einheitswurzel.
    #       Aber hat sie wirklich Ordnung m?
    ...
```

Test: `python3 ntt_uebungen.py 0`

- Musterlösung Phase 0 (erst nach eigenem Versuch öffnen)

  ```python
  def schoolbook_negacyclic(a, b, q):
      n = len(a)
      c = [0] * n
      for i in range(n):
          for j in range(n):
              k = i + j
              if k < n:
                  c[k] = (c[k] + a[i] * b[j]) % q
              else:                      # X^n = -1  ->  Vorzeichen kippt
                  c[k - n] = (c[k - n] - a[i] * b[j]) % q
      return c
  
  def order(a, q):
      k, x = 1, a % q
      while x != 1:
          x = x * a % q
          k += 1
      return k
  
  def primitive_root_of_unity(m, q):
      assert (q - 1) % m == 0
      for g in range(2, q):
          w = pow(g, (q - 1) // m, q)
          if order(w, q) == m:
              return w
  ```

### Videos und Webseiten

- Video (DE, 13 min): Weitz / HAW Hamburg, [Modulare Arithmetik](https://www.youtube.com/watch?v=pyVAbcuiNR8). Grundlagen des Rechnens mod q.
- Video (EN, 16 min): Mu Prime Math, [What is the Order of x mod p?](https://www.youtube.com/watch?v=Ida2JWofuUA). Ordnung und der Zusammenhang mit dem kleinen Satz von Fermat.
- Webseite (DE): Wikipedia, [Einheitswurzel](https://de.wikipedia.org/wiki/Einheitswurzel). Zum Nachschlagen.

### Übungen

- [ ] Rechne (1 + 2X)(3 + X⁷) mod (X⁸ + 1, 17) von Hand aus. Erwartet: 1 + 6X + X⁷.
- [ ] Prüfe mit `order`, dass 17 mod 3329 die Ordnung 256 hat und dass 17¹²⁸ ≡ −1 = 3328 gilt.
- [ ] Zeige mit `primitive_root_of_unity(512, 3329)`, dass der `assert` fehlschlägt, und erkläre warum.

## Phase 1: Fourier-Intuition – Polynome als Punktwerte

Die ganze Idee von FFT und NTT in einem Satz: Werte beide Polynome an n Punkten aus, multipliziere die Werte einzeln und rechne zurück. Die Einheitswurzeln sind dabei nur der Trick, der Auswerten und Zurückrechnen schnell macht.

### Einfach erklärt

Eine Gerade kannst du auf zwei Arten beschreiben: durch ihre Formel oder durch zwei Punkte, die auf ihr liegen. Beides enthält dieselbe Information. Bei Polynomen ist es genauso, nur brauchst du mehr Punkte.

Mit Punkten ist Multiplizieren leicht. Für a(X) = 1 + 2X und b(X) = 3 + X:

| x | a(x) | b(x) | a(x) · b(x) |
| --- | --- | --- | --- |
| 0 | 1 | 3 | 3 |
| 1 | 3 | 4 | 12 |
| 2 | 5 | 5 | 25 |

Das gesuchte Produkt ist 3 + 7X + 2X², und es geht genau durch diese drei Punkte. Teuer ist nur das Hin- und Herrechnen.

**Der Spartrick:** Werte an Paaren x und −x aus. Schreib a(x) = E + x · O, wobei E die geraden und O die ungeraden Koeffizienten enthält. Beide hängen nur von x² ab, und x² ist für x und −x gleich. Du berechnest E und O einmal und bekommst zwei Ergebnisse:

```text
   E ───────●───────►  E + x·O  =  a(x)
             ╲ ╱
              ╳                          ← sieht aus wie ein Schmetterling
             ╱ ╲
 x·O ───────●───────►  E − x·O  =  a(−x)
```

Das halbiert die Arbeit einmal. Damit es **auf jeder Ebene** klappt, müssen auch die Quadrate wieder Plus-Minus-Paare bilden. Genau das leisten Einheitswurzeln:

```text
n = 8:   ω⁰ ω¹ ω² ω³ ω⁴ ω⁵ ω⁶ ω⁷     8 Punkte
              quadrieren
n = 4:   ω⁰ ω² ω⁴ ω⁶                 4 Punkte, jeder doppelt getroffen
              quadrieren
n = 2:   ω⁰ ω⁴                       2 Punkte, nämlich 1 und −1
              quadrieren
n = 1:   ω⁰                          1 Punkt, nämlich 1
```

**Verbindung zu den anderen Phasen:** Die Butterfly bleibt bis Phase 4 dieselbe. Es ändert sich nur, welche Zahl für x eingesetzt wird.

### Schritt 1: Zwei Darstellungen desselben Polynoms

Ein Polynom vom Grad < n ist durch n Punktwerte eindeutig bestimmt. Zwei Punkte bestimmen eine Gerade, drei eine Parabel, und so weiter. Du kannst ein Polynom also auf zwei Arten speichern:

| Darstellung | Beispiel für a(X) = 1 + 2X | Multiplikation kostet |
| --- | --- | --- |
| Koeffizienten | \[1, 2\] | O(n²), jeder mal jeden |
| Punktwerte | a(0)=1, a(1)=3, a(2)=5 | O(n), Wert mal Wert |

Warum ist die Multiplikation in Punktwerten so billig? Weil c(x) = a(x) · b(x) an jedem Punkt einzeln gilt. Wichtig ist nur, dass du genug Punkte hast, denn das Produkt hat einen höheren Grad.

### Schritt 2: Der Umweg kostet normalerweise zu viel

Der Plan lautet: Koeffizienten → Punktwerte (Auswerten) → punktweise multiplizieren → Koeffizienten (Interpolieren). An n beliebigen Punkten kostet allein das Auswerten aber schon O(n²). Gewonnen hast du also nichts.

### Schritt 3: Einheitswurzeln machen es schnell

Der Trick liegt in der Wahl der Punkte. Nimm die n-ten Einheitswurzeln ω⁰, ω¹, …, ωⁿ⁻¹ mit ωⁿ = 1. Teile das Polynom in gerade und ungerade Koeffizienten auf:

```latex
a(X) = a_{\text{gerade}}(X^2) + X \cdot a_{\text{ungerade}}(X^2)
```

Jetzt kommen zwei Eigenschaften zusammen:

- **Quadrate fallen zusammen:** (ωᵏ)² und (ω^(k+n/2))² sind gleich. Die n Punkte schrumpfen also auf n/2 Punkte, und das sind wieder Einheitswurzeln, nämlich die (n/2)-ten.
- **Symmetrie:** ω^(n/2) = −1, also ω^(k+n/2) = −ωᵏ.

Daraus folgt die **Butterfly**. Aus zwei halb so großen Teilproblemen E und O bekommst du zwei Ergebnisse:

```latex
A_k = E_k + \omega^k O_k, \qquad A_{k+n/2} = E_k - \omega^k O_k
```

Rekursiv angewendet ergibt das log₂ n Ebenen mit je O(n) Arbeit, insgesamt also O(n log n). Das ist die FFT (Cooley-Tukey).

Die Inverse ist dieselbe Transformation mit ω⁻¹ statt ω, am Ende geteilt durch n.

### Schritt 4: Der Faltungssatz

Das Koeffizientenprodukt zweier Polynome heißt **Faltung**. Der Faltungssatz fasst Schritt 1 bis 3 zusammen:

```latex
a * b = \mathrm{DFT}^{-1}\big(\mathrm{DFT}(a) \odot \mathrm{DFT}(b)\big)
```

Dabei steht ⊙ für komponentenweise Multiplikation. Achtung: Mit n Punkten berechnet die DFT genau die Faltung **mod Xⁿ − 1**, also zyklisch. Für ein gewöhnliches Produkt füllst du deshalb mit Nullen auf (Zero-Padding).

### Code

```python
import cmath

def dft(a):
    # TODO: A_k = Summe über i von a_i * w^(i*k), w = e^(-2πi/n)
    ...

def fft(a, inverse=False):
    n = len(a)
    if n == 1:
        return list(a)
    # TODO 1: w = e^(∓ 2πi/n)  (Vorzeichen hängt von inverse ab)
    # TODO 2: even = fft(gerade Indizes), odd = fft(ungerade Indizes)
    # TODO 3: Butterfly für k = 0 .. n/2-1 (Formel aus Schritt 3)
    ...

def poly_mul_fft(a, b):
    # TODO 1: Ergebnislänge m = len(a) + len(b) - 1
    # TODO 2: auf Zweierpotenz n >= m mit Nullen auffüllen
    # TODO 3: transformieren, punktweise multiplizieren, zurück
    # TODO 4: durch n teilen, Realteil runden, auf m kürzen
    ...
```

Test: `python3 ntt_uebungen.py 1`

- Musterlösung Phase 1 (erst nach eigenem Versuch öffnen)

  ```python
  import cmath
  
  def dft(a):
      n = len(a)
      w = cmath.exp(-2j * cmath.pi / n)
      return [sum(a[i] * w ** (i * k) for i in range(n)) for k in range(n)]
  
  def fft(a, inverse=False):
      n = len(a)
      if n == 1:
          return list(a)
      sign = 1 if inverse else -1
      w = cmath.exp(sign * 2j * cmath.pi / n)
      even, odd = fft(a[0::2], inverse), fft(a[1::2], inverse)
      out = [0] * n
      for k in range(n // 2):
          t = w ** k * odd[k]
          out[k] = even[k] + t
          out[k + n // 2] = even[k] - t
      return out
  
  def poly_mul_fft(a, b):
      m = len(a) + len(b) - 1
      n = 1
      while n < m:
          n *= 2
      A = fft(a + [0] * (n - len(a)))
      B = fft(b + [0] * (n - len(b)))
      C = fft([x * y for x, y in zip(A, B)], inverse=True)
      return [round((c / n).real) for c in C[:m]]
  ```

### Videos und Webseiten

- **Wichtigstes Video** (EN, 28 min): Reducible, [The Fast Fourier Transform (FFT): Most Ingenious Algorithm Ever?](https://www.youtube.com/watch?v=h7apO7q16V0). Erklärt die FFT genau so wie oben über Polynommultiplikation.
- Video (EN, 8 min): Reducible, [FFT Example: Unraveling the Recursion](https://www.youtube.com/watch?v=Ty0JcR6Dvis). Rechnet ein Beispiel durch alle Rekursionsebenen durch. Hilft, wenn dir `fft` im Code unklar ist.
- Video (DE, 31 min): Weitz / HAW Hamburg, [Schnelle Multiplikation von Polynomen mit FFT](https://www.youtube.com/watch?v=G4XiNDprjXA). Dasselbe Thema auf Deutsch. Am Anfang ist der Ton gestört, das lässt nach.
- Video (DE, 20 min): Weitz / HAW Hamburg, [Schnelle Fouriertransformation (FFT)](https://www.youtube.com/watch?v=HFlIIIi5cEM).
- Video (DE, 8 min): Weitz / HAW Hamburg, [Komplexe Einheitswurzeln](https://www.youtube.com/watch?v=ayBqMGexm34). Falls dir komplexe Zahlen noch fremd sind.
- Video (EN, 20 min): 3Blue1Brown, [But what is the Fourier Transform? A visual introduction](https://www.youtube.com/watch?v=spUNpyF58BY). Gibt dir das Bild von Frequenzen. Für die NTT ist es Hintergrundwissen und nicht zwingend nötig.
- Webseite (EN): cp-algorithms, [Fast Fourier transform](https://cp-algorithms.com/algebra/fft.html). Text mit Herleitung und Code.
- Folien (DE): TU München, [Numerisches Programmieren, Kapitel FFT](https://cvg.cit.tum.de/_media/teaching/ws2016/numerics/in0019-07_fft-col.pdf) (PDF).

### Übungen

- [ ] Zeichne für n = 8 die acht Einheitswurzeln auf den Einheitskreis und markiere, welche Paare beim Quadrieren zusammenfallen.
- [ ] Prüfe, dass `dft(a)` und `fft(a)` für zufällige a bis auf Rundungsfehler gleich sind.
- [ ] Lass in `poly_mul_fft` das Zero-Padding weg und beobachte, wie die oberen Koeffizienten zyklisch nach vorne wandern.

## Phase 2: Die NTT – Fourier mit ganzen Zahlen mod q

Die NTT ist die FFT aus Phase 1, nur dass ω keine komplexe Zahl ist, sondern ein Element von ℤ\_q mit ωⁿ ≡ 1. Alles bleibt exakt, es gibt keine Rundungsfehler. Für die Rechnung in R\_q (mod Xⁿ + 1) brauchst du zusätzlich einen kleinen Trick, den negazyklischen Twist.

Im ganzen Abschnitt rechnen wir mit dem Spielzeugbeispiel **n = 8, q = 17**. Es passt auf ein Blatt Papier.

### Einfach erklärt

Die FFT braucht von ω eigentlich nur zwei Eigenschaften: Die Potenzen laufen im Kreis, und nach der Hälfte steht −1. Ob ω eine komplexe Zahl oder eine ganze Zahl mod q ist, spielt keine Rolle:

| | Phase 1 (FFT) | Phase 2 (NTT) |
| --- | --- | --- |
| Zahlen | komplex, gerundet | ganze Zahlen mod q, exakt |
| ω für n = 8 | e^(−2πi/8) | 9 (mod 17) |
| „Halbzeit“ | ω⁴ = −1 | 9⁴ ≡ 16 ≡ −1 |
| Butterfly | E ± ωᵏO | dieselbe, alles mod q |

**Warum es zusätzlich ψ gibt:** Du willst an den Nullstellen des Modulus auswerten, wie im Mini-Beispiel am Anfang. Die Potenzen von ω sind die Nullstellen von Xⁿ **− 1**. Wir brauchen aber die von Xⁿ **+ 1**. Dafür nimmst du einen doppelt so langen Kreis und davon jeden zweiten Punkt:

```text
Potenzen von ψ = 3 mod 17 (Kreis der Länge 16):

Exponent:  0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
Wert:      1  3  9 10 13  5 15 11 16 14  8  7  4 12  2  6

gerade Exponenten   → Nullstellen von X⁸ − 1 (zyklisch)
ungerade Exponenten → Nullstellen von X⁸ + 1 (negazyklisch, das wollen wir)
```

**Zwei Wege, ein Ziel:** Der Twist schiebt das Problem auf den zyklischen Fall zurück und ist leichter zu verstehen. Die schnelle Variante `ntt_ct` hat die ψ-Potenzen schon in die Butterflies eingebaut und spart sich den Extraschritt. Beide liefern dasselbe Produkt.

### Komplettes Beispiel: die Aufgabe aus Phase 0 mit NTT

Phase 0 hat (1 + 2X) · (3X² + X³) mod (X⁴ + 1, 17) = \[15, 0, 3, 7\] ergeben. Jetzt dasselbe mit der schnellen NTT. Für n = 4 brauchst du ψ mit Ordnung 8, das ist ψ = 2. Die Zetas in Bit-Reversal-Reihenfolge sind ψ² = 4, dann ψ¹ = 2 und ψ³ = 8.

**1. NTT von a und b**

| Schritt | a | b |
| --- | --- | --- |
| Start | \[1, 2, 0, 0\] | \[0, 0, 3, 1\] |
| Ebene 1, Abstand 2, Zeta 4 | \[1, 2, 1, 2\] | \[12, 4, 5, 13\] |
| Ebene 2, Abstand 1, Zetas 2 und 8 | \[5, 14, 0, 2\] | \[3, 4, 7, 3\] |

**2. Einzeln multiplizieren:** \[5·3, 14·4, 0·7, 2·3\] mod 17 = \[15, 5, 0, 6\]

**3. Inverse NTT**

| Schritt | Zustand |
| --- | --- |
| Start | \[15, 5, 0, 6\] |
| Abstand 1, Zetas 8 und 2 | \[3, 5, 6, 12\] |
| Abstand 2, Zeta 4 | \[9, 0, 12, 11\] |
| mal 4⁻¹ = 13 | **\[15, 0, 3, 7\]** |

Das stimmt mit der Schulmethode überein. Rechne dieses Beispiel einmal komplett von Hand nach, dann hast du alle Schritte der NTT gesehen.

### Zyklische NTT

Voraussetzung: n | (q − 1). Bei q = 17 ist q − 1 = 16, also gibt es eine 8-te Einheitswurzel. Wir nehmen ω = 9 (9⁸ ≡ 1, Ordnung genau 8).

```latex
\hat a_k = \sum_{i=0}^{n-1} a_i\, \omega^{ik} \bmod q, \qquad a_i = n^{-1} \sum_{k=0}^{n-1} \hat a_k\, \omega^{-ik} \bmod q
```

Das ist wortwörtlich die DFT. Mit dieser NTT gilt der Faltungssatz für Multiplikation **mod Xⁿ − 1**.

### Negazyklisch: der ψ-Twist

Wir brauchen aber mod Xⁿ + 1. Die Lösung ist eine **2n-te** Einheitswurzel ψ mit ψ² = ω und ψⁿ = −1. Bei q = 17 ist das ψ = 3, denn 3 hat die Ordnung 16.

Das Rezept:

1. Multipliziere Koeffizient i mit ψⁱ (Twist).
2. Mache eine zyklische NTT mit ω = ψ², multipliziere punktweise und mache die inverse NTT.
3. Multipliziere Koeffizient i mit ψ⁻ⁱ (Twist rückgängig).

Warum funktioniert das? Setzt du X = ψY, dann wird Xⁿ + 1 = ψⁿYⁿ + 1 = −Yⁿ + 1. Aus der negazyklischen wird also eine zyklische Faltung.

Gleichwertig und für Phase 3 wichtiger: Die negazyklische NTT wertet a(X) an den Nullstellen von Xⁿ + 1 aus. Das sind die ungeraden Potenzen ψ¹, ψ³, …, ψ²ⁿ⁻¹.

### Schnell: Butterflies und Bit-Reversal

In der Praxis rechnet man den Twist direkt in die Butterflies ein. Die Vorwärts-NTT nach **Cooley-Tukey (CT)** sieht dann so aus:

```latex
(x, y) \mapsto (x + \zeta y,\; x - \zeta y)
```

Die Inverse nach **Gentleman-Sande (GS)** dreht das um:

```latex
(x, y) \mapsto (x + y,\; \zeta^{-1}(x - y)) \quad \text{bzw. in FIPS 203: } \zeta (y - x)
```

Die Zetas sind Potenzen von ψ in **Bit-Reversal-Reihenfolge**: Der k-te Butterfly-Block nimmt ψ^bitrev(k). Bei n = 8 hat bitrev 3 Bits, also bitrev(1) = 100₂ = 4, bitrev(2) = 2, bitrev(3) = 6 und so weiter. Auch die Ausgabe der Vorwärts-NTT steht in Bit-Reversal-Reihenfolge. Das ist kein Problem, denn punktweise Multiplikation ist die Reihenfolge egal, solange die Inverse sie wieder zurücksortiert.

### Durchgerechnet: NTT von \[1, 2, …, 8\] mit ψ = 3, q = 17

Potenzen von 3 mod 17 zum Nachschlagen: 3⁰…3¹⁵ = 1, 3, 9, 10, 13, 5, 15, 11, 16, 14, 8, 7, 4, 12, 2, 6.

| Ebene | Abstand len | Zetas (k → bitrev → ψ^…) | Zustand danach |
| --- | --- | --- | --- |
| Start | – | – | \[1, 2, 3, 4, 5, 6, 7, 8\] |
| 1 | 4 | k=1 → 4 → 13 | \[15, 12, 9, 6, 4, 9, 14, 2\] |
| 2 | 2 | k=2 → 2 → 9; k=3 → 6 → 15 | \[11, 15, 2, 9, 10, 5, 15, 13\] |
| 3 | 1 | k=4…7 → 1, 5, 3, 7 → 3, 5, 10, 11 | \[5, 0, 13, 8, 9, 11, 5, 8\] |

Beispiel für Ebene 1 an Position j = 0: t = 13 · f\[4\] = 13 · 5 = 65 ≡ 14. Dann f\[4\] = 1 − 14 ≡ 4 und f\[0\] = 1 + 14 = 15.

Kontrolle: Der erste Ausgabewert 5 ist a(3) mod 17, also das Polynom ausgewertet an ψ¹.

### Code

Schreib zuerst die langsame Variante. Sie ist näher an den Formeln, und du hast damit eine zweite Referenz.

```python
def ntt_naive_cyclic(a, w, q):
    # TODO: Formel der zyklischen NTT, alles mod q
    ...

def intt_naive_cyclic(A, w, q):
    # TODO: w^-1 statt w, am Ende mal n^-1  (pow(x, -1, q))
    ...

def negacyclic_mul_naive_ntt(a, b, psi, q):
    # TODO: Twist -> zyklische NTT mit w = psi^2 -> punktweise -> inverse -> Twist zurück
    ...
```

Dann die schnelle Variante:

```python
def bitrev(x, bits):
    # TODO: bitrev(1, 3) == 4, bitrev(6, 3) == 3
    ...

def ntt_ct(a, psi, q):
    f = list(a)
    n = len(f)
    bits = n.bit_length() - 1
    k = 1
    length = n // 2
    while length >= 1:
        for start in range(0, n, 2 * length):
            # TODO: zeta für diesen Block bestimmen, k weiterzählen
            for j in range(start, start + length):
                # TODO: CT-Butterfly auf f[j] und f[j + length]
                pass
        length //= 2
    return f

def intt_gs(A, psi, q):
    # TODO: Spiegelbild von ntt_ct:
    #   k startet bei n - 1 und zählt rückwärts
    #   length läuft 1, 2, 4, ... n/2
    #   GS-Butterfly: t = f[j]; f[j] = t + f[j+len]; f[j+len] = zeta * (f[j+len] - t)
    #   am Ende mal n^-1
    ...
```

Kontrolle von Hand: Dein `ntt_ct(list(range(1, 9)), 3, 17)` muss die Zeilen der Tabelle oben Ebene für Ebene reproduzieren. Gib dazu `f` nach jeder Ebene mit `print` aus. Test: `python3 ntt_uebungen.py 2`

- Musterlösung Phase 2 (erst nach eigenem Versuch öffnen)

  ```python
  def ntt_naive_cyclic(a, w, q):
      n = len(a)
      return [sum(a[i] * pow(w, i * k, q) for i in range(n)) % q for k in range(n)]
  
  def intt_naive_cyclic(A, w, q):
      n = len(A)
      w_inv, n_inv = pow(w, -1, q), pow(n, -1, q)
      return [n_inv * sum(A[k] * pow(w_inv, i * k, q) for k in range(n)) % q for i in range(n)]
  
  def negacyclic_mul_naive_ntt(a, b, psi, q):
      n = len(a)
      w = psi * psi % q
      at = [a[i] * pow(psi, i, q) % q for i in range(n)]
      bt = [b[i] * pow(psi, i, q) % q for i in range(n)]
      C = [x * y % q for x, y in zip(ntt_naive_cyclic(at, w, q), ntt_naive_cyclic(bt, w, q))]
      ct = intt_naive_cyclic(C, w, q)
      psi_inv = pow(psi, -1, q)
      return [ct[i] * pow(psi_inv, i, q) % q for i in range(n)]
  
  def bitrev(x, bits):
      return int(format(x, f"0{bits}b")[::-1], 2)
  
  def ntt_ct(a, psi, q):
      f = list(a)
      n = len(f)
      bits = n.bit_length() - 1
      k = 1
      length = n // 2
      while length >= 1:
          for start in range(0, n, 2 * length):
              zeta = pow(psi, bitrev(k, bits), q)
              k += 1
              for j in range(start, start + length):
                  t = zeta * f[j + length] % q
                  f[j + length] = (f[j] - t) % q
                  f[j] = (f[j] + t) % q
          length //= 2
      return f
  
  def intt_gs(A, psi, q):
      f = list(A)
      n = len(f)
      bits = n.bit_length() - 1
      k = n - 1
      length = 1
      while length < n:
          for start in range(0, n, 2 * length):
              zeta = pow(psi, bitrev(k, bits), q)
              k -= 1
              for j in range(start, start + length):
                  t = f[j]
                  f[j] = (t + f[j + length]) % q
                  f[j + length] = zeta * (f[j + length] - t) % q
          length *= 2
      n_inv = pow(n, -1, q)
      return [x * n_inv % q for x in f]
  ```

In `intt_gs` steht `zeta * (f[j+len] - t)` und nicht `zeta⁻¹ * (t - f[j+len])`. Das ist dasselbe, weil ψ^bitrev(k) in umgekehrter Reihenfolge durchlaufen wird und −ψ^m = ψ^(m+n) gilt. Genau so steht es auch in FIPS 203.

### Videos und Webseiten

- Video (EN, 3 min): RISC Zero, [Intro to Number Theoretic Transforms 1: Basic Intuition](https://www.youtube.com/watch?v=IFsxQUbI6x0). Kurzer Einstieg.
- Video (EN, 52 min): RISC Zero, [Introduction to Number Theoretic Transforms](https://www.youtube.com/watch?v=Pct3rS4Y0IA). Der vollständige Vortrag dazu.
- Video (EN, 14 min): Elucyda, [Roots Of Unity for Number Theoretic Transform (NTT) in ML-KEM & ML-DSA](https://www.youtube.com/watch?v=vT0Ddj9CR6U). Behandelt die Einheitswurzeln der beiden Standards.
- **Wichtigster Text** (EN): Satriawan & Mareta, [A Complete Beginner Guide to the Number Theoretic Transform (NTT)](https://eprint.iacr.org/2024/585), IACR ePrint 2024/585. Führt Schritt für Schritt von linearer über zyklische und negazyklische Faltung bis zu den schnellen Butterfly-Varianten.
- Webseite (EN): Nayuki, [Number-theoretic transform (integer DFT)](https://www.nayuki.io/page/number-theoretic-transform-integer-dft). Kurzer Text zur NTT als DFT mit ganzen Zahlen.
- Webseite (EN): [Introduction to Number Theoretic Transform](https://arxiv.org/html/2509.05884v1), arXiv 2509.05884. Stellt zyklische und negazyklische Faltung gegenüber.

### Übungen

- [ ] Rechne Ebene 1 der Tabelle für j = 1, 2, 3 selbst nach.
- [ ] Implementiere zuerst die naive Variante (Twist + O(n²)-NTT) und danach `ntt_ct`. Beide müssen dasselbe Produkt liefern.
- [ ] Prüfe, dass `ntt_ct([1..8], 3, 17)[i]` gleich a(ψ^(2·bitrev(i)+1)) ist.

## Phase 3: Die algebraische Sicht – NTT als Chinesischer Restsatz

Jede Butterfly-Ebene zerlegt ein Polynom X^(2m) − c² in zwei Faktoren (X^m − c)(X^m + c) und berechnet die Reste modulo dieser beiden. Die NTT ist also nichts anderes als die Rechnung „Reste modulo aller Faktoren von Xⁿ + 1“. Diese Sicht brauchst du, um die unvollständige NTT von ML-KEM zu verstehen.

### Einfach erklärt

**Zuerst mit Zahlen:** Jede Zahl von 0 bis 14 ist durch ihre Reste mod 3 und mod 5 eindeutig bestimmt, weil 15 = 3 · 5. Du kannst also mit den kleinen Resten rechnen statt mit der großen Zahl:

| | mod 3 | mod 5 |
| --- | --- | --- |
| 7 | 1 | 2 |
| 8 | 2 | 3 |
| Produkt der Reste | 2 | 6 ≡ 1 |

Welche Zahl unter 15 hat Rest 2 mod 3 und Rest 1 mod 5? Die 11. Und tatsächlich: 7 · 8 = 56 ≡ 11 mod 15. Das ist der Chinesische Restsatz.

**Jetzt mit Polynomen:** Genau dasselbe, nur zerlegst du nicht 15 in 3 · 5, sondern X⁸ + 1 in kleinere Polynome.

**Warum „Rest“ und „Auswerten“ dasselbe sind:** Mod (X − r) zu rechnen heißt, X − r = 0 zu setzen, also X = r. Der Rest von a(X) mod (X − r) ist deshalb einfach a(r). Beispiel: 1 + 2X mod (X − 4) ist 1 + 2·4 = 9. Das war a(4) im Mini-Beispiel.

**Verbindung:** Damit hast du für dieselbe Rechnung zwei Sichtweisen. Phase 1 und 2 sagen „an Punkten auswerten“, Phase 3 sagt „Reste bilden“. Die zweite ist mächtiger, weil sie auch dann noch funktioniert, wenn die Zerlegung nicht bis zu linearen Faktoren geht. Das ist der Fall in Phase 4.

### Der Chinesische Restsatz für Polynome

Wenn f = g · h mit teilerfremden g und h, dann gilt:

```latex
\mathbb{Z}_q[X]/(f) \;\cong\; \mathbb{Z}_q[X]/(g) \times \mathbb{Z}_q[X]/(h), \qquad a \mapsto (a \bmod g,\; a \bmod h)
```

Das Entscheidende: Multiplikation geht **komponentenweise**. Du kannst statt im großen Ring in zwei kleinen Ringen rechnen und am Ende zurückrechnen. Wiederholst du das bis zu linearen Faktoren X − r, dann ist „a mod (X − r)“ einfach a(r). Das sind genau die Punktwerte aus Phase 1.

### Eine Butterfly ist eine Restbildung

Wie berechnest du a mod (X^m − c), wenn a Grad < 2m hat? Schreib a = a\_unten + X^m · a\_oben. Wegen X^m ≡ c gilt:

```latex
a \bmod (X^m - c) = a_{\text{unten}} + c \cdot a_{\text{oben}}, \qquad a \bmod (X^m + c) = a_{\text{unten}} - c \cdot a_{\text{oben}}
```

Koeffizientenweise ist das f\[j\] ± c · f\[j+m\]. Das ist exakt die CT-Butterfly aus Phase 2 mit ζ = c und len = m.

### Nachgerechnet mit n = 8, q = 17, ψ = 3

Wegen ψ⁸ = 3⁸ ≡ 16 ≡ −1 ist X⁸ + 1 = X⁸ − ψ⁸. Die erste Zerlegung lautet (X⁴ − ψ⁴)(X⁴ + ψ⁴) = (X⁴ − 13)(X⁴ − 4).

Für a = \[1, 2, …, 8\] ist a\_unten = \[1, 2, 3, 4\] und a\_oben = \[5, 6, 7, 8\]:

- a mod (X⁴ − 13) = \[1 + 13·5, 2 + 13·6, 3 + 13·7, 4 + 13·8\] mod 17 = \[15, 12, 9, 6\]
- a mod (X⁴ + 13) = \[1 − 13·5, …\] mod 17 = \[4, 9, 14, 2\]

Vergleiche mit der Tabelle aus Phase 2: Das ist genau der Zustand nach Ebene 1. Die linke Hälfte des Arrays ist der eine Rest, die rechte Hälfte der andere.

So geht es weiter, bis nur noch lineare Faktoren übrig sind:

```text
                             X⁸ + 1
                ┌──────────────┴──────────────┐
             X⁴ − 13                        X⁴ − 4            Ebene 1, Zeta 13
        ┌───────┴───────┐             ┌───────┴───────┐
      X² − 9          X² − 8        X² − 15         X² − 2    Ebene 2, Zetas 9, 15
     ┌──┴──┐         ┌──┴──┐       ┌──┴──┐         ┌──┴──┐
    X−3   X−14      X−5   X−12    X−10   X−7      X−11   X−6  Ebene 3, Zetas 3, 5, 10, 11

     5     0         13    8       9     11        5      8   NTT-Ausgabe für [1, …, 8]
```

So liest du den Baum: Jede Verzweigung folgt X² − c² = (X − c)(X + c). Links steht der Faktor mit −c, rechts der mit +c, und c ist das Zeta der zugehörigen Butterfly. Mod 17 wird das Plus umgeschrieben, zum Beispiel X⁴ + 13 = X⁴ − 4, weil −13 ≡ 4.

Jede Zeile des Baums entspricht einer Ebene in der Tabelle aus Phase 2. Ein Blatt X − r liefert den Wert a(r), und die Blätter stehen von links nach rechts in derselben Reihenfolge wie die NTT-Ausgabe.

### Warum Bit-Reversal?

In jeder Ebene braucht der linke Ast die Wurzel aus c, also ψ^(e/2) für c = ψ^e. Die Exponenten der Zetas halbieren sich deshalb von Ebene zu Ebene. Liest du sie Block für Block von links nach rechts, kommt genau die Bit-Reversal-Reihenfolge heraus: 4 | 2, 6 | 1, 5, 3, 7. Die Blätter sind X − ψ^(2·bitrev(i)+1).

### Code

```python
def poly_mod_binomial(a, c, q):
    # TODO: Rest von a(X) modulo (X^m - c) mit m = len(a) // 2
    #       Zerlege a in unten (erste Hälfte) und oben (zweite Hälfte).
    ...
```

Rechne damit den ganzen Baum aus dem Diagramm nach: Ruf die Funktion Ebene für Ebene auf und vergleiche mit deiner `ntt_ct`. Test: `python3 ntt_uebungen.py 3`

- Musterlösung Phase 3 (erst nach eigenem Versuch öffnen)

  ```python
  def poly_mod_binomial(a, c, q):
      m = len(a) // 2
      return [(a[i] + c * a[i + m]) % q for i in range(m)]
  ```

### Videos und Webseiten

- Video (DE, 14 min): Weitz / HAW Hamburg, [Chinesischer Restsatz - Einführung](https://www.youtube.com/watch?v=656IDQ2fooc). Der Restsatz für ganze Zahlen. Danach ist der Schritt zu Polynomen klein.
- Video (DE, 12 min): Weitz / HAW Hamburg, [Chinesischer Restsatz, Beispiel](https://www.youtube.com/watch?v=oXPUe0c-iR0).
- Video (EN, 27 min): Alfred Menezes, [V4a: The Dilithium Number-Theoretic Transform](https://www.youtube.com/watch?v=ey1ND_xPITw). Dilithium hat eine **vollständige** NTT, wie unser Beispiel mit n = 8. Schau es deshalb vor dem Kyber-Video aus Phase 4.
- **Wichtigster Text** (EN): [Intro to the Number Theoretic Transform in ML-DSA and ML-KEM](https://electricdusk.com/ntt.html). Beginnt beim Chinesischen Restsatz, zerlegt dann Polynome Schritt für Schritt und landet bei Dilithium und Kyber, also derselbe Weg wie hier.
- Webseite (DE): Wikipedia, [Chinesischer Restsatz](https://de.wikipedia.org/wiki/Chinesischer_Restsatz). Zum Nachschlagen.
- Sahil Sharma, [The NTT and residues of a polynomial modulo factors of X^(2^d) + 1](https://eprint.iacr.org/2023/1812), ePrint 2023/1812: leitet genau diese Verbindung zwischen NTT und Resten mod Faktoren von X^(2^d) + 1 her und daraus die NTTs von Kyber und Dilithium.

### Übungen

- [ ] Rechne die zweite Ebene für den linken Ast nach: \[15, 12, 9, 6\] mod (X² − 9) und mod (X² + 9). Erwartet: \[11, 15\] und \[2, 9\].
- [ ] Prüfe für jedes Blatt, dass r² der Konstante des Elternknotens entspricht, zum Beispiel 5² = 25 ≡ 8.
- [ ] Erkläre in eigenen Worten, warum die inverse NTT dem CRT-Zurückrechnen entspricht.

## Phase 4: ML-KEM – unvollständige NTT und BaseCaseMultiply

ML-KEM führt nur 7 statt 8 Butterfly-Ebenen aus, weil es mod 3329 keine 512-te Einheitswurzel gibt. Deshalb endet die NTT bei 128 Polynomen vom Grad 1 statt bei 256 Zahlen. Die punktweise Multiplikation wird so zu einer Multiplikation von 128 kleinen Polynomen modulo X² − γ. Das ist `BaseCaseMultiply`.

### Einfach erklärt

Stell dir wieder den Baum aus Phase 3 vor. Um X² − γ in zwei lineare Faktoren zu zerlegen, brauchst du eine Wurzel aus γ. Mod 17 gab es die auf jeder Ebene. Mod 3329 geht sie dir auf der letzten Ebene aus, also hörst du dort auf:

```text
Spielzeug (n = 8, q = 17)             ML-KEM (n = 256, q = 3329)

X⁸ + 1                                X²⁵⁶ + 1
  │  3 Ebenen                           │  7 Ebenen
  ▼                                     ▼
8 Faktoren X − r                      128 Faktoren X² − γ
  │                                     │
  ▼                                     ▼  hier ist Schluss: keine Wurzel aus γ
8 Zahlen                              128 Mini-Polynome a₀ + a₁X
  │                                     │
  ▼                                     ▼
Zahl mal Zahl                         BaseCaseMultiply
```

Das ist kein Fehler und kostet wenig. Statt Zahl mal Zahl rechnest du Mini-Polynom mal Mini-Polynom. `BaseCaseMultiply` ist dafür die Schulmethode aus Phase 0 mit nur zwei Koeffizienten und der Regel X² = γ statt X² = −1.

**Beispiel:** (1 + 2X)(3 + 4X) mod (X² − 17)

1. Ausmultiplizieren: 3 + (4 + 6)X + 8X²
2. X² durch 17 ersetzen: 3 + 8·17 = 139
3. Ergebnis: 139 + 10X

**ZETAS und GAMMAS nicht verwechseln:** Die ZETAS gehören zu den *Verzweigungen* des Baums und stecken in den Butterflies. Die GAMMAS gehören zu den *Blättern* und werden nur beim Multiplizieren gebraucht.

**Was ist woher?** `mlkem_ntt` und `mlkem_ntt_inv` sind fast unverändert dein Code aus Phase 2. Neu ist nur `multiply_ntts`, und das erklärt Phase 3.

### Die Parameter

| Größe | Wert | Bedeutung |
| --- | --- | --- |
| n | 256 | Koeffizienten pro Polynom |
| q | 3329 | Primzahl, q − 1 = 2⁸ · 13 |
| ζ | 17 | primitive 256-te Einheitswurzel, 17¹²⁸ ≡ −1 |
| 128⁻¹ mod q | 3303 | Skalierung am Ende der inversen NTT |
| Ebenen | 7 | len = 128, 64, 32, 16, 8, 4, 2 |

### Warum unvollständig? Die Rechnung aus Phase 3

Eine vollständige negazyklische NTT bräuchte ein ψ mit ψ²⁵⁶ = −1, also ein Element der Ordnung 512. Weil 512 kein Teiler von 3328 ist, gibt es das nicht. ζ = 17 hat nur die Ordnung 256, also ζ¹²⁸ = −1.

Damit lässt sich X²⁵⁶ + 1 = X²⁵⁶ − ζ¹²⁸ genau 7-mal halbieren, wie im Baum aus Phase 3. Danach bleiben 128 quadratische Faktoren übrig, die sich mod 3329 nicht weiter zerlegen lassen:

```latex
X^{256} + 1 = \prod_{i=0}^{127} \left(X^2 - \gamma_i\right), \qquad \gamma_i = \zeta^{\,2\,\mathrm{BitRev}_7(i) + 1} \bmod q
```

Die ersten Werte: γ₀ = 17, γ₁ = 3312 (= −17), γ₂ = 2761, γ₃ = 568. Sie kommen immer als Paar ±γ, weil jeder quadratische Faktor X⁴ − c in (X² − √c)(X² + √c) zerfällt.

Der Rest eines Polynoms mod (X² − γ) hat die Form â₀ + â₁X. Die Ausgabe der NTT ist deshalb so angeordnet: Die Einträge 2i und 2i+1 sind die zwei Koeffizienten des i-ten Rests.

### Die Zetas (FIPS 203, Anhang A)

```python
Q, ZETA = 3329, 17

def bitrev7(x):
    # TODO: wie bitrev aus Phase 2, mit 7 Bits
    ...

# TODO: ZETAS  = 128 Werte ZETA^bitrev7(i) mod Q          (für NTT / NTT^-1)
# TODO: GAMMAS = 128 Werte ZETA^(2*bitrev7(i)+1) mod Q    (für BaseCaseMultiply)
# Kontrolle: ZETAS[:8]  == [1, 1729, 2580, 3289, 2642, 630, 1897, 848]
#            GAMMAS[:4] == [17, 3312, 2761, 568]
```

ZETAS\[0\] = 1 wird nie benutzt. Die NTT beginnt bei i = 1, denn die erste Ebene braucht ζ^bitrev₇(1) = ζ⁶⁴, die Wurzel aus ζ¹²⁸ = −1.

### Algorithmus 9: NTT

```python
def mlkem_ntt(f):
    # TODO: Kopiere deine ntt_ct aus Phase 2 und ändere genau drei Dinge:
    #   1. zeta kommt aus ZETAS[i] statt aus pow(psi, bitrev(...))
    #   2. i startet bei 1
    #   3. die Schleife läuft nur für length = 128, 64, ..., 2
    ...
```

Vergleiche das mit `ntt_ct` aus Phase 2: Der einzige Unterschied ist die Abbruchbedingung `length >= 2` statt `length >= 1`.

### Algorithmus 10: inverse NTT

```python
def mlkem_ntt_inv(f):
    # TODO: Kopiere deine intt_gs aus Phase 2 und passe an:
    #   1. zeta = ZETAS[i], i startet bei 127 und zählt rückwärts
    #   2. length = 2, 4, ..., 128
    #   3. Skalierung am Ende: mit welcher Zahl? (Tipp: Wie oft wird verdoppelt?)
    ...
```

Am Ende wird mit 128⁻¹ skaliert, nicht mit 256⁻¹. Jede der 7 Ebenen verdoppelt die Werte, also 2⁷ = 128.

### Algorithmen 11 und 12: Multiplikation im NTT-Bereich

Zwei Reste a₀ + a₁X und b₀ + b₁X werden modulo X² − γ multipliziert. Wegen X² ≡ γ gilt:

```latex
(a_0 + a_1X)(b_0 + b_1X) = a_0b_0 + (a_0b_1 + a_1b_0)X + a_1b_1X^2 \equiv (a_0b_0 + \gamma\, a_1b_1) + (a_0b_1 + a_1b_0)X
```

```python
def base_case_multiply(a0, a1, b0, b1, gamma):
    # TODO: die Formel oben, beide Komponenten mod Q
    ...

def multiply_ntts(f, g):
    h = [0] * 256
    for i in range(128):
        # TODO: Paar (2i, 2i+1) aus f und g mit GAMMAS[i] multiplizieren
        pass
    return h
```

Test: `python3 ntt_uebungen.py 4`. Er prüft genau den Code unter „Alles zusammen“.

- Musterlösung Phase 4 (erst nach eigenem Versuch öffnen)

  ```python
  Q, ZETA = 3329, 17
  
  def bitrev7(x):
      return int(format(x, "07b")[::-1], 2)
  
  ZETAS  = [pow(ZETA, bitrev7(i), Q) for i in range(128)]
  GAMMAS = [pow(ZETA, 2 * bitrev7(i) + 1, Q) for i in range(128)]
  
  def mlkem_ntt(f):
      f = list(f)
      i = 1
      length = 128
      while length >= 2:
          for start in range(0, 256, 2 * length):
              zeta = ZETAS[i]
              i += 1
              for j in range(start, start + length):
                  t = zeta * f[j + length] % Q
                  f[j + length] = (f[j] - t) % Q
                  f[j] = (f[j] + t) % Q
          length //= 2
      return f
  
  def mlkem_ntt_inv(f):
      f = list(f)
      i = 127
      length = 2
      while length <= 128:
          for start in range(0, 256, 2 * length):
              zeta = ZETAS[i]
              i -= 1
              for j in range(start, start + length):
                  t = f[j]
                  f[j] = (t + f[j + length]) % Q
                  f[j + length] = zeta * (f[j + length] - t) % Q
          length *= 2
      return [x * 3303 % Q for x in f]          # 3303 = 128^-1 mod Q
  
  def base_case_multiply(a0, a1, b0, b1, gamma):
      c0 = (a0 * b0 + a1 * b1 % Q * gamma) % Q
      c1 = (a0 * b1 + a1 * b0) % Q
      return c0, c1
  
  def multiply_ntts(f, g):
      h = [0] * 256
      for i in range(128):
          h[2*i], h[2*i+1] = base_case_multiply(
              f[2*i], f[2*i+1], g[2*i], g[2*i+1], GAMMAS[i])
      return h
  ```

### Alles zusammen

```python
import random
f = [random.randrange(Q) for _ in range(256)]
g = [random.randrange(Q) for _ in range(256)]
assert mlkem_ntt_inv(mlkem_ntt(f)) == f
assert mlkem_ntt_inv(multiply_ntts(mlkem_ntt(f), mlkem_ntt(g))) \
       == schoolbook_negacyclic(f, g, Q)
```

Der Aufwand im Vergleich: Die Schulmethode braucht 256² = 65.536 Multiplikationen. Mit NTT sind es 3 Transformationen × 7 Ebenen × 128 Butterflies = 2.688, dazu 128 × 5 in `BaseCaseMultiply` und 256 für die Skalierung, zusammen rund 3.600.

In ML-KEM selbst ist es noch günstiger: Matrix Â und geheimer Vektor bleiben die ganze Zeit im NTT-Bereich, also werden viele Transformationen gespart.

### Typische Fehler

- **Zetas ab Index 0 benutzt:** Die NTT beginnt bei ZETAS\[1\], die inverse bei ZETAS\[127\].
- **ZETAS statt GAMMAS in BaseCaseMultiply:** Dort gehört der Exponent 2·BitRev₇(i)+1 hin, nicht BitRev₇(i).
- **Mit 256⁻¹ skaliert:** Richtig ist 128⁻¹ = 3303.
- **Negative Zwischenwerte:** In Python liefert `% Q` immer nicht-negative Werte. In C liefert `%` bei negativen Zahlen ein negatives Ergebnis, dort brauchst du deshalb Phase 5.

### Videos und Webseiten

- **Wichtigstes Video** (EN, 19 min): Alfred Menezes, [V4b: The Kyber Number-Theoretic Transform](https://www.youtube.com/watch?v=pgNZFA3yj7M). Behandelt genau diese Phase, also Definition, Berechnung, Laufzeit und Multiplikation der Reste.
- Kursseite (EN): [Kyber and Dilithium](https://cryptography101.ca/kyber-dilithium/). Folien und alle Videos des Kurses, auch zum Rest von ML-KEM.
- Webseite (EN): [Intro to the NTT in ML-DSA and ML-KEM](https://electricdusk.com/ntt.html), Abschnitt „The structure of q in Kyber“.
- [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), Abschnitt 4.3 (Algorithmen 9–12) und Anhang A (Zeta-Tabellen). Lies es erst jetzt, dann ist jede Zeile vertraut.

### Übungen

- [ ] Prüfe, dass deine ZETAS mit Anhang A von FIPS 203 übereinstimmen.
- [ ] Zeige: Setzt du f = X (also f\[1\] = 1, sonst 0), dann hat NTT(f) an Position 2i den Wert 0 und an Position 2i+1 den Wert 1. Warum?
- [ ] Multipliziere X¹²⁸ mit sich selbst über die NTT. Ergebnis muss −1 sein, also f\[0\] = 3328.

## Phase 5: Schnelle Reduktion – Montgomery und Barrett

Echter ML-KEM-Code rechnet nicht mit `% q`, denn Division ist langsam und in C bei negativen Zahlen tückisch. Stattdessen nutzt er zwei Tricks, die nur Multiplikationen und Shifts brauchen: Montgomery-Reduktion nach jeder Multiplikation mit einem Zeta und Barrett-Reduktion nach Additionen. Für das Verständnis der NTT ist diese Phase optional. Für eigenen C- oder Rust-Code ist sie Pflicht.

### Einfach erklärt

Durch 7 zu teilen ist im Kopf mühsam, durch 10 zu teilen ist leicht: Du streichst eine Null. Für den Computer sind Zweierpotenzen das, was für dich die 10 ist. Durch 2¹⁶ zu teilen ist nur ein Verschieben der Bits. Beide Verfahren ersetzen die schwere Division durch eine leichte.

**Montgomery im Dezimalsystem** (q = 7, R = 10, a = 25):

1. Suche ein Vielfaches von 7 mit derselben Endziffer wie 25. Das ist 35.
2. Ziehe es ab: 25 − 35 = −10. Mod 7 ändert das nichts, und die letzte Ziffer ist jetzt 0.
3. Teile durch 10: Ergebnis −1.

Das Ergebnis ist nicht 25 mod 7, sondern 25 · 10⁻¹ mod 7. Probe: −1 · 10 = −10 ≡ 4 und 25 ≡ 4. Der Faktor 10⁻¹ stört nicht, wenn du ihn vorher einplanst. Deshalb werden die Zetas schon mit R multipliziert gespeichert, und beides hebt sich auf.

**Barrett im Dezimalsystem** (q = 7, a = 100):

1. Speichere einmalig 1/7 ≈ 14/100.
2. Schätze den Quotienten: 100 · 14 / 100 = 14. Durch 100 zu teilen ist wieder leicht.
3. Ziehe ab: 100 − 14 · 7 = 2. Das ist der Rest.

| | Montgomery | Barrett |
| --- | --- | --- |
| Idee | letzte Stellen zu null machen | Quotienten schätzen |
| Ergebnis | a · R⁻¹ mod q | a mod q |
| Einsatz in der NTT | nach Multiplikation mit einem Zeta | nach Additionen |

**Mit den echten Zahlen** (q = 3329, a = 5000): `barrett_reduce(5000)` schätzt den Quotienten auf 2 und liefert 5000 − 2·3329 = −1658. `montgomery_reduce(5000)` liefert −566, denn −566 · 2¹⁶ ≡ 5000 mod 3329. Negative Ergebnisse sind hier normal, weil die Reste um 0 herum liegen.

**Verbindung:** Mathematisch kommt nichts Neues dazu. Du tauschst in deinem Code aus Phase 4 nur `% Q` gegen schnellere Funktionen aus.

### Montgomery-Reduktion

Idee: Statt durch q zu teilen, teilst du durch R = 2¹⁶, und das ist nur ein Shift. Dafür bekommst du nicht a mod q, sondern a · R⁻¹ mod q. Diesen Faktor gleichst du aus, indem die Zetas schon vorab mit R multipliziert gespeichert werden.

```latex
t = (a \cdot q^{-1}) \bmod 2^{16} \;(\text{signiert}), \qquad r = \frac{a - t\,q}{2^{16}} \equiv a \cdot 2^{-16} \pmod q
```

Warum ist das exakt teilbar? t ist so gewählt, dass a − t·q durch 2¹⁶ teilbar ist. Die unteren 16 Bit heben sich also auf.

```python
# TODO: QINV = q^-1 mod 2^16   (pow mit drittem Argument 1 << 16)

def to_signed16(x):
    # TODO: untere 16 Bit von x als vorzeichenbehaftete Zahl in [-32768, 32767]
    ...

def montgomery_reduce(a):
    # TODO: t = to_signed16(a * QINV); r = (a - t*Q) >> 16
    #       Prüfe auf Papier: Warum sind die unteren 16 Bit von a - t*Q null?
    ...
```

- Musterlösung Montgomery (erst nach eigenem Versuch öffnen)

  ```python
  QINV = pow(Q, -1, 1 << 16)            # 62209, im C-Code als -3327 (int16)
  
  def to_signed16(x):
      x &= 0xFFFF
      return x - 0x10000 if x >= 0x8000 else x
  
  def montgomery_reduce(a):
      t = to_signed16(a * QINV)
      return (a - t * Q) >> 16
  ```

Im Kyber-Referenzcode stehen deshalb in der Zeta-Tabelle Werte wie −758 statt 1729. Das ist ζ^bitrev · 2¹⁶ mod q, zentriert um 0.

### Barrett-Reduktion

Idee: Du schätzt den Quotienten ⌊a/q⌋ mit einer vorberechneten Konstante v ≈ 2²⁶/q und ziehst t·q ab.

```python
# TODO: BARRETT_V = 2^26 / Q, gerundet

def barrett_reduce(a):
    # TODO: t = geschätzter Quotient (v*a + 2^25) >> 26, dann r = a - t*Q
    ...
```

Test für beide Funktionen: `python3 ntt_uebungen.py 5`

- Musterlösung Barrett (erst nach eigenem Versuch öffnen)

  ```python
  BARRETT_V = ((1 << 26) + Q // 2) // Q   # 20159
  
  def barrett_reduce(a):
      t = (BARRETT_V * a + (1 << 25)) >> 26
      return a - t * Q
  ```

### Was du überprüfen solltest

- [ ] Teste beide Funktionen mit 100.000 Zufallswerten: (r · 2¹⁶ − a) mod q = 0 bei Montgomery und (r − a) mod q = 0 bei Barrett.
- [ ] Baue `mlkem_ntt` so um, dass die Zetas in Montgomery-Form vorliegen und jede Multiplikation `montgomery_reduce` nutzt. Das Ergebnis muss mit der einfachen Version übereinstimmen.
- [ ] Lies im [Kyber-Referenzcode](https://github.com/pq-crystals/kyber) `ref/reduce.c` und `ref/ntt.c` und finde deine Funktionen wieder.

### Videos und Webseiten

- Video (EN, 62 min): RISC Zero, [Finite Field Implementations: Barrett & Montgomery](https://www.youtube.com/watch?v=hUl8ZB6hpUM). Behandelt beide Verfahren, allerdings für viel größere Zahlen (256 Bit) als in ML-KEM. Die Idee ist dieselbe.
- **Wichtigste Texte** (EN): Nayuki, [Montgomery reduction algorithm](https://www.nayuki.io/page/montgomery-reduction-algorithm) und [Barrett reduction algorithm](https://www.nayuki.io/page/barrett-reduction-algorithm). Kurze Erklärungen der beiden Verfahren.
- Webseite (EN): cp-algorithms, [Montgomery Multiplication](https://cp-algorithms.com/algebra/montgomery_multiplication.html).
- Folien (EN): Yang und Kannwischer, [Modular Multiplication](https://kannwischer.eu/croatia2023/20230608_croatia_modmul.pdf) (PDF). Für Fortgeschrittene, mit Blick auf echte Prozessoren.
- Bo-Yin Yang, [Note on Number-Theoretic Transforms for Implementers](https://eprint.iacr.org/2026/1546) (ePrint 2026/1546). Die Arbeit behandelt Butterflies, Twisting, unvollständige NTTs und Good's Trick aus Sicht der Implementierung.

## Glossar

| Begriff | Bedeutung in einem Satz | Phase |
| --- | --- | --- |
| Koeffizient | Die Zahl vor einer Potenz von X, bei 3 + 7X also 3 und 7 | 0 |
| mod q, ≡ | Es zählt nur der Rest beim Teilen durch q, ≡ heißt „hat denselben Rest“ | 0 |
| ℤ\_q | Die Zahlen 0 bis q − 1 mit Rechnen mod q | 0 |
| R\_q | Polynome mit Koeffizienten in ℤ\_q, gerechnet mod Xⁿ + 1 | 0 |
| Inverses a⁻¹ | Die Zahl, die mit a multipliziert 1 ergibt, ersetzt das Teilen | 0 |
| Ordnung | Wie viele Schritte die Potenzen einer Zahl brauchen, bis wieder 1 herauskommt | 0 |
| Einheitswurzel | Eine Zahl, von der eine Potenz 1 ergibt | 0, 1 |
| Faltung | Das, was beim Multiplizieren von Polynomen mit den Koeffizienten passiert | 0, 1 |
| zyklisch / negazyklisch | Überstehende Terme wandern ohne / mit Vorzeichenwechsel nach vorne | 0, 2 |
| DFT, FFT | Auswerten an Einheitswurzeln, FFT ist die schnelle Variante | 1 |
| NTT | Dasselbe mit ganzen Zahlen mod q | 2 |
| â | Das Polynom a nach der NTT | 2 |
| ω, ψ | n-te bzw. 2n-te Einheitswurzel, ψ² = ω | 2 |
| ζ (Zeta) | Faktor in einer Butterfly, eine Potenz von ψ; in ML-KEM ist ζ auch der Name der Grundzahl 17 | 2, 4 |
| γ (Gamma) | Die Konstante in den letzten Faktoren X² − γ | 4 |
| Butterfly | Macht aus zwei Werten x, y die Werte x + ζy und x − ζy | 1–4 |
| Bit-Reversal | Bits eines Index umdrehen, 1 = 001₂ wird zu 100₂ = 4 | 2 |
| Ebene | Ein Durchlauf von Butterflies über das ganze Array | 2 |
| CRT | Chinesischer Restsatz: mit Resten rechnen statt mit dem großen Objekt | 3 |
| ⊙ | Komponentenweise Multiplikation, Wert mal Wert | 1 |

## Empfohlene Reihenfolge

Wenn du nicht alles ansehen willst, reicht dieser Weg:

1. Mini-Beispiel im Abschnitt „Der rote Faden“ nachrechnen.
2. [Reducible: FFT](https://www.youtube.com/watch?v=h7apO7q16V0) ansehen (28 min), danach Phase 1 programmieren.
3. Das komplette Beispiel mit n = 4 aus Phase 2 nachrechnen, danach `ntt_ct` und `intt_gs` programmieren.
4. [Weitz: Chinesischer Restsatz](https://www.youtube.com/watch?v=656IDQ2fooc) ansehen (14 min), danach Phase 3 mit dem Baum durchgehen.
5. [Menezes: Kyber-NTT](https://www.youtube.com/watch?v=pgNZFA3yj7M) ansehen (19 min), danach Phase 4 programmieren.
6. Phase 5 nur, wenn du später C oder Rust schreiben willst.

## Selbsttest und Quellen

Du hast das Thema verstanden, wenn du jede dieser Fragen ohne Nachschlagen beantworten kannst:

- [ ] Warum ist die Multiplikation in der Punktwert-Darstellung O(n)?
- [ ] Welche zwei Eigenschaften der Einheitswurzeln machen die FFT schnell?
- [ ] Warum braucht man für mod Xⁿ + 1 eine 2n-te statt einer n-ten Einheitswurzel?
- [ ] Welche Restbildung berechnet eine einzelne CT-Butterfly?
- [ ] Warum hat die ML-KEM-NTT 7 statt 8 Ebenen, und was kommt dabei heraus?
- [ ] Woher kommt die Formel γ = ζ^(2·BitRev₇(i)+1)?
- [ ] Warum skaliert die inverse NTT mit 3303?
- [ ] Was passiert in Montgomery-Reduktion mit dem Faktor 2⁻¹⁶?

### Quellen

- NIST, [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard](https://csrc.nist.gov/pubs/fips/203/final), Abschnitt 4.3 und Anhang A
- Satriawan, Mareta, Lee, [A Complete Beginner Guide to the Number Theoretic Transform (NTT)](https://eprint.iacr.org/2024/585), IACR ePrint 2024/585
- Sahil Sharma, ePrint-Report zur Herleitung der Kyber- und Dilithium-NTT aus Resten mod X^(2^d) + 1, [IACR News, 24.11.2023](https://iacr.org/news/item/22040)
- Bo-Yin Yang, [Note on Number-Theoretic Transforms for Implementers](https://eprint.iacr.org/2026/1546), IACR ePrint 2026/1546
- [Number Theoretic Transform and Its Applications in Lattice-based Cryptosystems: A Survey](https://arxiv.org/pdf/2211.13546), arXiv 2211.13546
- [CRYSTALS-Kyber Referenzimplementierung](https://github.com/pq-crystals/kyber), Dateien `ref/ntt.c` und `ref/reduce.c`
- Videos und weitere Webseiten: verlinkt im Abschnitt „Videos und Webseiten“ jeder Phase (Links geprüft am 13.12.2026)
