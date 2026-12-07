# CSV-Import

Bestehende Einsätze, etwa aus einer alten Tabelle, übernimmst du unter
**Einsätze → CSV-Import**. Die erste Zeile der Datei muss genau so lauten:

```
nummer,start,ende,ort,art,funktion,eingesetzt,alarmierung,bemerkungen,einsatzmittel,angeschnauft,agt
```

- `start` und `ende` mit Zeitzone, z.B. `2021-05-22 13:05:00+02`
- `art`: `TH`, `Brand`, `Dienstleistung` oder `Gefahrstoffe`
- `funktion`: `TM`, `AGT`, `MA`, `FEZ`, `GF`, `EL` oder `In Bereitstellung`
- `eingesetzt` und `angeschnauft`: `true` oder `false` (`angeschnauft` darf leer sein)
- `agt`: `PA`, `Filter`, `CSA` oder leer
- Fahrzeuge, die es noch nicht gibt, werden automatisch angelegt.

Bei einem Fehler wird **nichts** importiert, und du siehst, in welcher Zeile das Problem
liegt. Auch schon vorhandene Einsatznummern brechen den Import ab.

!!! tip
    Der CSV-Export unter Einsätze liefert genau dieses Format. Am einfachsten exportierst du
    einmal und nimmst die Datei als Vorlage.
