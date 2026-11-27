# Geplante Code-Zuordnung für ML-KEM

Referenz: [NIST FIPS 203, finale Ausgabe vom 13. August 2024](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf).
Die Zuordnung bezieht sich auf diese Pseudocode-Dokumentation. Die Dateiaufteilung ist ein Implementierungsvorschlag.
Alle folgenden Python-Dateien sind geplant und noch nicht angelegt; sie sollen unmittelbar in `src/` liegen.

| Geplante Datei | Zu implementierender Code | Referenz in FIPS 203 |
|---|---|---|
| `params.py` | `n`, `q`; Parametersätze ML-KEM-512, -768, -1024 mit `k`, `eta1`, `eta2`, `du`, `dv` | Abschnitt 8, Tabelle 2; Abschnitt 2.3 |
| `polynomial.py` | Modulare Koeffizientenrechnung; Polynomaddition/-subtraktion; Vektor-/Matrixoperationen | Abschnitte 2.4.3–2.4.8; mathematische Regeln, kein eigener nummerierter Algorithmus |
| `encoding.py` | `BitsToBytes`, `BytesToBits`, `ByteEncode`, `ByteDecode`; `Compress`, `Decompress` | Abschnitt 4.2.1; Algorithmen 3–6; Kompression durch Formeln definiert |
| `hashing.py` | Wrapper für `H`, `G`, `J`, `PRF`, `XOF` mit SHA3/SHAKE aus `hashlib` | Abschnitt 4.1; Algorithmus 2 illustriert die SHAKE-Verwendung |
| `sampling.py` | `SampleNTT`, `SamplePolyCBD` | Abschnitt 4.2.2; Algorithmen 7–8 |
| `ntt.py` | `NTT`, inverse NTT, `MultiplyNTTs`, `BaseCaseMultiply`; `BitRev7`, Zeta-Konstanten | Abschnitte 4.3 und 4.3.1; Algorithmen 9–12; Anhang A |
| `kpke.py` | `K-PKE.KeyGen`, `K-PKE.Encrypt`, `K-PKE.Decrypt` | Abschnitte 5.1–5.3; Algorithmen 13–15 |
| `kem.py` | Interne KeyGen/Encaps/Decaps; öffentliche Schnittstellen, Zufallsbytes, Eingabeprüfungen, implizite Zurückweisung | Abschnitte 6.1–6.3 und 7.1–7.3; Algorithmen 16–21; Prüfregeln auch im Begleittext |
| `__init__.py` | Paketexporte für KeyGen, Encaps, Decaps | Python-Paketorganisation; keine Pseudocode-Referenz |

Algorithmus 1 erklärt lediglich die Pseudocode-Syntax und benötigt keine eigene Implementierung.
