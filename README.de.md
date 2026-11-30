# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Neueste Version herunterladen](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Versionshinweise](CHANGELOG.md)

Mit dieser NVDA-Erweiterung können Sie unter Windows in LibreOffice lesen und Texte bearbeiten. In Writer navigieren Sie im Lesemodus wie auf einer Webseite. Im Interaktionsmodus bearbeiten Sie den Text und hören, wie sich die Formatierung ändert. Sie können sich das Dokument ab der Cursorposition fortlaufend vorlesen lassen. Die Erweiterung unterstützt auch Calc, Impress, Draw, Base und Math.

## Installation

Version 1.1.12 lässt sich mit NVDA ab Version 2023.3 installieren. Die bisherigen interaktiven Tests erfolgten mit NVDA 2026.3.1 und LibreOffice 26.8.3.1. Unterstützt werden MSI-Installationen von LibreOffice und PortableApps-Ausgaben mit funktionsfähiger, mitgelieferter UNO-Unterstützung.

Wenn die Erweiterung bereits installiert ist, wählen Sie im NVDA-Menü **Werkzeuge → libreoffice enchanced → Updates → Jetzt prüfen…**. Bestätigen Sie den Download. Starten Sie NVDA neu, sobald Sie dazu aufgefordert werden.

1. Laden Sie das Paket mit der Endung `.nvda-addon` von der [GitHub-Veröffentlichungsseite](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) herunter.
2. Öffnen Sie im NVDA-Menü **Werkzeuge → Store für NVDA-Erweiterungen → Aus externer Quelle installieren**. Wählen Sie das heruntergeladene Paket aus. Sie können die Datei auch direkt in Windows öffnen.
3. Starten Sie NVDA nach Aufforderung neu. Das Paket aktualisiert eine bereits installierte Version der Erweiterung.

Die Erweiterung übernimmt beim Start von NVDA die Windows-Anzeigesprache. Sie unterstützt Englisch, Polnisch, Deutsch, Kroatisch, Französisch, Russisch und Spanisch. Für andere Anzeigesprachen verwendet sie Englisch. Standardmeldungen von NVDA und Systemschaltflächen richten sich nach der Spracheinstellung von NVDA bzw. Windows.

### Visual C++ für LibreOffice

Öffnen Sie im NVDA-Menü **Werkzeuge → libreoffice enchanced → Visual C++ für LibreOffice**. Hier können Sie die registrierte Installation prüfen oder für eine portable Version `LibreOfficePortable.exe` bzw. `soffice.exe` auswählen. Nach dem Start prüft die Erweiterung die registrierte Installation im Hintergrund. Fehlen erforderliche Bibliotheken, zeigt sie die Dateinamen und die Architektur des Programms an. Nach Ihrer Bestätigung lädt sie das offizielle, von Microsoft signierte Installationsprogramm herunter und öffnet es. [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Tastenkombination | Funktion |
| --- | --- |
| `NVDA+Leertaste` | Wechselt zwischen Interaktions- und Lesemodus. Beim Wechsel in den Interaktionsmodus springt der Textcursor an die Leseposition. |
| `H` oder `1`–`6` | Springt im Lesemodus zur nächsten Überschrift bzw. zur nächsten Überschrift der gewählten Ebene. Mit `Umschalt` springen Sie rückwärts. |
| `K` oder `Tab`, dann `Eingabe` | Springt zum nächsten Link und öffnet ihn. Das gilt auch für Links zum Inhaltsverzeichnis und von dort zu einzelnen Abschnitten. |
| `T`, dann `Strg+Alt+Pfeiltasten` | Springt zur nächsten Tabelle und bewegt sich zwischen den Zellen, auch bei verbundenen Zellen. NVDA liest den Text, die Zellposition und vorhandene Überschriften vor. |
| `NVDA+F7` | Öffnet die Liste der Links, Überschriften, Tabellen und Kommentare. |
| `NVDA+F5` | Lädt das Dokument im Lesemodus neu. |
| `NVDA+Pfeil nach unten` im Desktop-Layout, `NVDA+A` im Laptop-Layout | Liest von der aktuellen Position bis zum Ende. Im Interaktionsmodus folgt der Textcursor der Leseposition. |
| `NVDA+F` | Gibt die Formatierung an der Position des NVDA-Cursors aus. |

Sobald ein auf einem lokalen Laufwerk gespeichertes Dokument zum ersten Mal den Fokus erhält, bereitet die Erweiterung seinen Inhalt im Hintergrund auf. Solange der Inhalt unverändert bleibt, verwendet sie diese Fassung weiter. Nach einer Bearbeitung liest NVDA die aktuelle Fassung, wenn Sie erneut den Lesemodus einschalten oder „Alles lesen“ starten.

Bei längeren Dokumenten hören Sie „Das Writer-Dokument wird vorbereitet.“ Warten Sie, bis NVDA den Moduswechsel oder das Neuladen meldet oder mit dem Lesen beginnt. Wenn Sie die Vorbereitung unterbrechen, rufen Sie den Befehl erneut auf, sobald Sie zum Dokument zurückkehren.

Verwenden Sie die in NVDA eingestellte NVDA-Taste, etwa `Einfügen` oder `Einfügen` auf dem Nummernblock bei ausgeschaltetem Num-Lock. Im Interaktionsmodus lesen Sie mit den Pfeiltasten den Text und hören die Überschriftenebenen. Welche Formatierungen NVDA meldet, legen Sie in den Einstellungen zur Dokumentformatierung fest. Bei aktivierter Ansage der Seitenzahlen hören Sie bei jedem Seitenwechsel die neue Seitenzahl.

Writer verarbeitet die gewohnten Tastenkombinationen zur Bearbeitung. Die Erweiterung meldet das Ergebnis von `Strg+E`, `Strg+L`, `Strg+R` und `Strg+J` für die Absatzausrichtung, von `Strg+B`, `Strg+I`, `Strg+U` und `Strg+D` für die Zeichenformatierung, von `Strg+Umschalt+P` und `Strg+Umschalt+B` für Hoch- und Tiefstellung sowie von `Strg+0` bis `Strg+5` für Absatzvorlagen. Nach einem unterstützten Tastenkürzel für die Schriftgröße liest NVDA den neuen Wert vor. Drücken Sie inzwischen eine andere Taste, entfällt die überholte Ansage.

## Weitere Anwendungen

| Anwendung | Funktionen |
| --- | --- |
| Calc | Mit `NVDA+Leertaste` schalten Sie das Lesen von Zellen ein oder aus. Navigieren Sie mit den Pfeiltasten oder `Strg+Alt+Pfeiltasten`. `NVDA+F7` listet Tabellenblätter, Diagramme, Formeln, Notizen und Formularfelder auf. `NVDA+Alt+C` liest die Zellnotiz vor. Zweimaliges Drücken öffnet den Text. `NVDA+Umschalt+C` und `NVDA+Umschalt+R` legen die Spalten- bzw. Zeilenüberschriften für die aktuelle Sitzung fest. Drücken Sie das jeweilige Kürzel zweimal, um die Festlegung aufzuheben. |
| Impress und Draw | `NVDA+Leertaste` öffnet den Folien- oder Seiteninhalt zum Lesen. Mit `Escape` kehren Sie zum Dokument zurück. `NVDA+F7` listet je nach Anwendung Folien, Seiten und Objekte auf. Während einer Bildschirmpräsentation in Impress wechseln Sie mit den Pfeiltasten die Folie und mit `Strg+Umschalt+S` zwischen Folieninhalt und Vortragsnotizen. |
| Base | In der Datenansicht einer Tabelle schaltet `NVDA+Leertaste` das Lesen des Datenrasters ein oder aus. Mit `Strg+Alt+Pfeiltasten` wechseln Sie die Zelle, mit `NVDA+F7` öffnen Sie die aktuelle Zeile zum Lesen. |
| Math | `NVDA+Leertaste` oder `NVDA+F7` öffnet den Quelltext der aktuellen Formel. |

In den Texteditoren aller sechs Anwendungen meldet `Strg+A` die Anzahl der markierten Zeichen. In Writer funktioniert das im Interaktions- und im Lesemodus. Mit `Strg+C` kopieren Sie die Markierung. Im Zellraster von Calc markiert `Strg+A` die Zellen nach den üblichen Regeln der Tabellenkalkulation.

## Einstellungen zur Barrierefreiheit in LibreOffice

Öffnen Sie im NVDA-Menü **Werkzeuge → libreoffice enchanced → Einstellungen zur Barrierefreiheit…**. Unter **Allgemein** können Sie sämtliche Verbesserungen ein- oder ausschalten und festlegen, ob die Versionshinweise automatisch erscheinen. Auf den Registerkarten Writer, Calc, Impress, Draw, Base und Math können Sie ein Anwendungsmodul deaktivieren oder einzelne Funktionen auswählen. Bestätigen Sie mit **OK** und starten Sie NVDA neu, um die Änderungen zu übernehmen.

Nach einem Update und dem Neustart öffnet NVDA einmalig die mitgelieferten Hinweise zur installierten Version. Der Fokus liegt im schreibgeschützten Textfeld. Mit der Tabulatortaste erreichen Sie **In die Zwischenablage kopieren** und **Schließen**. Unter **Updates → Hinweise zur installierten Version anzeigen** können Sie die Hinweise erneut lesen.

## Updates, Website und Unterstützung

Drücken Sie `NVDA+N` und wählen Sie **Werkzeuge → libreoffice enchanced**.

- Unter **Updates** finden Sie **Jetzt prüfen…**, **Update-Einstellungen…** und **Neueste Version auf GitHub öffnen**. Der letzte Befehl öffnet die Veröffentlichung im Browser. Standardmäßig sucht die Erweiterung etwa zehn Sekunden nach dem Start von NVDA und anschließend alle 60 Minuten nach Updates. Die Suche beim Start lässt sich separat einstellen. Mit dem Intervall `0` schalten Sie die regelmäßige Suche aus. Eine manuelle Prüfung ist jederzeit möglich. Bei einem Update-Angebot und bei der Aufforderung zum Neustart ertönt der Windows-Warnton. Ist nach manueller Prüfung kein Update verfügbar, hören Sie einmal einen Ton und die Meldung „Keine Updates verfügbar. Sie haben die neueste Version.“ Der Hinweiston ertönt auch beim Start eines Downloads oder wenn bereits ein Update-Vorgang läuft.
- Ist eine neue Version verfügbar, nennt NVDA deren Nummer und bittet um Bestätigung. Erst dann lädt die Erweiterung das Paket herunter, prüft seine Größe und seine SHA-256-Prüfsumme und übergibt es an NVDA. Sobald das Update für die Installation vorbereitet ist, bietet NVDA einen Neustart an.
- **Website der Erweiterung** öffnet dieses Repository. Dieselbe Adresse ist für die entsprechende Schaltfläche im Store für NVDA-Erweiterungen hinterlegt. **Benutzerhandbuch** öffnet die mitgelieferte Hilfe.
- **Unterstützung und Kontakt** enthält Links zu PayPal, Revolut, der Website des Autors und den Problemmeldungen des Repositorys. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Website von Proszczok](https://proszczok.pl/) · [Problem melden](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## Funktionsweise

Ein Hintergrundthread verarbeitet die UNO-Befehle zur Vorbereitung von Writer-Dokumenten, zum Lesen von Zellrastern in Calc und Base, von Präsentationen und Zeichnungen, von Elementlisten und von Formelquelltext. Wenn LibreOffice eine eigene Python-Laufzeitumgebung mitbringt, verwendet der Hintergrundthread eine private UNO-Verbindung zur LibreOffice-Instanz, die den Fokus hat.

- Das Anwendungsmodul erweitert die in NVDA integrierte Unterstützung für LibreOffice. Bei der normalen Textbearbeitung kommen native IAccessible2-Objekte und der Textcursor von Writer zum Einsatz. Im Lesemodus bildet die Erweiterung Textbereiche aus dem UNO-Dokumentmodell, macht die Dokumentstruktur für NVDA zugänglich und setzt den Textcursor an die Leseposition zurück. [Entwicklerhandbuch für NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [LibreOffice-Modul in NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- Das Auslesen des Writer-Dokuments über UNO und das Positionieren des Textcursors laufen im Hintergrund. So blockieren umfangreiche Dokumente den Hauptthread von NVDA nicht. Wo UNO es unterstützt, liest die Erweiterung Eigenschaften gebündelt aus. Die Cursorposition ermittelt sie über einen Index der Textbereiche.
- UNO liefert Dokumentstruktur, Nummerierung, Vorlagen, Tabellen, Hyperlinks und die Modelle der übrigen LibreOffice-Anwendungen. Bei mitgeliefertem Python verbindet sich die Erweiterung über eine lokale Windows-Pipe für den aktuellen Benutzer. Dies funktioniert auch mit portablen Ausgaben und getrennten Profilen. Fehlt das mitgelieferte Python, kann bei einer einzelnen registrierten Installation UNO über COM erreicht werden. Auch diese Anfrage läuft im Hintergrund. Der Prozess, dem das aktive Fenster gehört, bestimmt die angesprochene Instanz. Der erste Verbindungsaufbau über die Pipe kann einige Sekunden dauern. [LibreOffice SDK](https://api.libreoffice.org/) · [Dokumentmodell](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Ansichtscursor](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [Quelltext der UNO-Schnittstelle](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [UNO-Registrierung für COM](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- Die Update-Funktion ruft den öffentlichen Endpunkt `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest` auf. Sie berücksichtigt stabile Versionen, vergleicht die Versionsnummern numerisch und prüft das Paket anhand der SHA-256-Prüfsumme in den Metadaten der veröffentlichten GitHub-Datei. Außerdem prüft sie die Kennung der Erweiterung und die Versionsnummer im Manifest. Das Installationsprogramm von NVDA prüft die Kompatibilität mit der NVDA-API. [Neueste Veröffentlichung auf GitHub](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Veröffentlichte Dateien](https://docs.github.com/en/rest/releases/assets)
- Inhalte und Formatierung der Dokumente werden lokal gelesen. Die Update-Funktion ruft die Versionsinformationen und das Paket über HTTPS ab. Die Update-Einstellungen liegen im NVDA-Konfigurationsverzeichnis. Supportlinks öffnen die gewählte Seite im Standardbrowser.

## Paketbau und Entwicklung

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.12.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

Zum Erstellen des Pakets genügt die Python-Standardbibliothek. Das Build-Skript erzeugt das Paket, die SHA-256-Datei und die Sprachkataloge aus den Dateien `translations/*.json`. In `addon/appModules/libreofficeEnchanced` liegt die LibreOffice-Integration für NVDA, in `addon/globalPlugins/libreofficeEnchanced` das Menü und die Update-Funktion. Mit `tools/make_fixtures.py` lassen sich Beispieldokumente für Tests erzeugen.

Für die nächste stabile Veröffentlichung erhöhen Sie die Versionsnummer in `addon/manifest.ini`, erstellen das Paket und veröffentlichen das Tag `v<version>` mit der Datei `libreoffice-enchanced-<version>.nvda-addon`. Fügen Sie die SHA-256-Datei für manuelle Downloads bei. Kennzeichnen Sie die Veröffentlichung als neueste Version, sobald Sie die Datei und die SHA-256-Angabe von GitHub geprüft haben.

Quellcode und Paket stehen unter der GNU GPL Version 2 oder höher (`GPL-2.0-or-later`). [Vollständiger Lizenztext](LICENSE)
