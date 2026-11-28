# Zmiany / Changelog

## 1.0.1

### Polski

- Writer przygotowuje dokument do przeglądania, odświeżania i polecenia „Czytaj wszystko” w tle. Dzięki temu długi odczyt przez UNO nie blokuje głównego wątku NVDA.
- Przejścia kursora związane z odczytem, powrotem do fokusu i otwieraniem odnośników również są wykonywane w tle.
- Zapisane dokumenty lokalne są przygotowywane w tle od wejścia fokusu. Dodatek korzysta z gotowego odczytu, dopóki dokument się nie zmieni. NVDA+F5 wymusza ponowny odczyt w trybie przeglądania.
- Dodatek pobiera właściwości UNO grupami tam, gdzie są dostępne. Indeks zakresów przyspiesza odnajdywanie kursora w tekście i komórkach tabel.
- Gdy przygotowanie trwa dłużej, NVDA mówi „Przygotowywanie dokumentu Writera”.

### English

- Writer prepares the document for browse mode, a refresh or Say All in the background. Long UNO scans leave NVDA’s main thread available.
- UNO caret operations for reading, returning to focus mode and opening links also run in the background.
- Saved local documents are prepared in the background when they receive focus. The add-on reuses the prepared contents as long as the document is unchanged. NVDA+F5 forces a fresh read in browse mode.
- The add-on fetches UNO properties in groups where supported. A range index speeds up locating the caret in text and table cells.
- NVDA says “Preparing the Writer document” when preparation takes longer.

## 1.0

### Polski

- Publiczny kod źródłowy i instrukcja po polsku i angielsku.
- Aktualizator pobiera najnowsze stabilne wydanie z GitHub Releases. Pyta o zgodę, sprawdza SHA-256 i przekazuje instalację do NVDA.
- Podmenu w Narzędziach NVDA zawiera aktualizacje, instrukcję, stronę dodatku, PayPal, Revolut i stronę autora.
- Writer, Calc, Impress, Draw, Base i Math zachowują funkcje czytania i nawigacji dla wydań instalacyjnych i PortableApps.

Pobierz plik `libreoffice-enchanced-1.0.nvda-addon`, zainstaluj go przez Sklep z dodatkami NVDA i uruchom ponownie NVDA. Wymaga NVDA 2026.3.

### English

- Public source code and documentation in English and Polish.
- The updater downloads the latest stable release from GitHub Releases. It asks for confirmation, verifies SHA-256 and hands installation to NVDA.
- The NVDA Tools submenu provides updates, the user guide, the add-on website, PayPal, Revolut and the author website.
- Writer, Calc, Impress, Draw, Base and Math retain their reading and navigation features for installed and PortableApps distributions.

Download `libreoffice-enchanced-1.0.nvda-addon`, install it from the NVDA Add-on Store and restart NVDA. NVDA 2026.3 is required.
