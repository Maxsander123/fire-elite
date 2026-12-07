# Footer: Impressum, Datenschutz, Freitext

Wer Fire Elite öffentlich erreichbar betreibt, braucht in Deutschland in der Regel ein
Impressum und eine Datenschutzerklärung. Beides pflegst du unter **Footer**. Die Links
erscheinen unten auf jeder Seite, für alle Mandanten und auch auf der Anmeldeseite.

## Text oder Link

Jedes der Felder **Impressum** und **Datenschutzerklärung** kann zwei Dinge enthalten:

- **Nur eine Webadresse**, z.B. `https://feuerwehr-beispiel.de/impressum`: Der Footer
  verlinkt direkt dorthin. Praktisch, wenn es die Texte schon auf einer anderen Website gibt.
- **Einen Text**: Elite zeigt ihn als eigene Seite unter `/impressum` bzw. `/datenschutz`.
  Diese Seiten sind ohne Anmeldung erreichbar.

Ein leeres Feld blendet den Link aus.

## Format der Texte

```
# Angaben gemäß § 5 DDG
Max Mustermann
Musterstraße 1
12345 Musterstadt

# Kontakt
E-Mail: max@beispiel.de

- Aufzählungen mit Bindestrich
- **fett** mit zwei Sternchen
```

- Leerzeile = neuer Absatz, einfacher Zeilenumbruch bleibt erhalten.
- `#` oder `##` am Zeilenanfang = Überschrift.
- Web- und E-Mail-Adressen werden automatisch zu Links.
- HTML wird nicht übernommen, sondern als Text angezeigt.

## Freitext

Ein kurzer Text, der direkt im Footer steht, z.B. „Betrieben von der Feuerwehr
Musterstadt“ oder ein Kontakt bei Problemen. Links und **fett** gehen auch hier.

!!! note "Was in die Datenschutzerklärung gehört"
    Elite speichert Benutzerkonten, Einsatzdaten, Bilder und, je nach Einrichtung, Mail-Adressen
    und Handynummern für Benachrichtigungen. Fremde Dienste sind nur beteiligt, wenn sie genutzt
    werden: OpenStreetMap (Kartenkacheln im Browser, Adresssuche über Nominatim vom Server),
    GitHub (Update-Prüfung vom Server), Telegram oder Signal (Benachrichtigungen) und dein
    E-Mail-Server. Die Doku selbst lädt keine fremden Schriften oder Skripte.
