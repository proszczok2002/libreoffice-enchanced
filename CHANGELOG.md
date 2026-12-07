# Zmiany / Changelog

## 1.1.15

### English

- Fixed a startup error on NVDA alpha builds that no longer provide `config.isAppX`.
- Automatic updates remain disabled in secure mode and in older AppX versions of NVDA. The minimum NVDA version remains 2023.3.
- Thanks to [serrebidev](https://github.com/proszczok2002/libreoffice-enchanced/pull/1) for the fix.

### Polski

- Naprawiono błąd uruchamiania dodatku na kompilacjach NVDA alpha, w których usunięto `config.isAppX`.
- Automatyczne aktualizacje są nadal wyłączone w trybie bezpiecznym oraz w starszych wydaniach NVDA w formacie AppX. Minimalna wersja NVDA to nadal 2023.3.
- Dziękujemy [serrebidev](https://github.com/proszczok2002/libreoffice-enchanced/pull/1) za poprawkę.

## 1.1.14

### English

- In Writer, NVDA announces the number of selected characters even when you press Ctrl+C immediately after Ctrl+A.
- Ctrl+A uses the mode that is active when the command runs. This also applies when switching between focus and browse mode.
- Counting is more reliable when Writer delivers selection information late or when focus briefly moves within the document. Fallback counting can include empty paragraphs within the selection.

### Polski

- W Writerze NVDA podaje liczbę zaznaczonych znaków także wtedy, gdy od razu po Ctrl+A naciśniesz Ctrl+C.
- Ctrl+A korzysta z trybu aktywnego w chwili wykonania skrótu. Dotyczy to również przejść między trybem fokusu i trybem przeglądania.
- Poprawiono liczenie, gdy Writer zgłasza zaznaczenie z opóźnieniem lub fokus chwilowo zmienia się w dokumencie. Liczenie awaryjne może uwzględnić puste akapity wewnątrz zaznaczenia.

## 1.1.13

### English

- In Writer's focus mode, NVDA announces a heading's level and text together.
- When the Left or Right Arrow moves the caret to a different paragraph, NVDA reads the character at the new position. This also applies when moving across an empty line.
- Improved the character count announced after Ctrl+A when focus moves within the document or Writer takes longer to report the selection.

### Polski

- W trybie fokusu Writera NVDA czyta poziom nagłówka i jego tekst w jednym komunikacie.
- Gdy lewa lub prawa strzałka przenosi kursor do innego akapitu, NVDA czyta znak w nowym miejscu. Dotyczy to także przejść przez pusty wiersz.
- Poprawiono podawanie liczby zaznaczonych znaków po Ctrl+A, także gdy fokus przechodzi w inne miejsce dokumentu lub Writer z opóźnieniem zgłasza zaznaczenie.

## 1.1.12

### English

- Added German, Croatian, French, Russian and Spanish translations for the add-on interface, bundled guide and update notes.
- The add-on uses the Windows display language when NVDA starts and falls back to English for other languages.

### Polski

- Dodano niemiecki, chorwacki, francuski, rosyjski i hiszpański w menu, oknach, instrukcji oraz opisie zmian.
- Przy uruchomieniu NVDA dodatek wybiera język wyświetlania Windows. Przy pozostałych językach używa angielskiego.

## 1.1.11

### Polski

- Podgląd do czytania w Impressie i Draw otwiera się z fokusem w treści, żeby od razu można było nawigować po nagłówkach. Escape zamyka podgląd i wraca do dokumentu.
- Math używa tego samego okna do odczytu źródła formuły pod NVDA+Spacja.
- Dodatek zachowuje kontrolę Visual C++ i poprawki odczytu Writera z wersji 1.1.10.

### English

- Reading previews in Impress and Draw open with focus in the document, ready for heading navigation. Escape closes the preview and returns to LibreOffice.
- Math uses the same accessible window to read formula source with NVDA+Space.
- The Visual C++ check and Writer reading changes from 1.1.10 carry forward.

## 1.1.10 (robocza / local candidate)

### Polski

- W Narzędziach NVDA, w menu dodatku, jest podmenu „Visual C++ dla LibreOffice”. Można sprawdzić zarejestrowane LibreOffice albo wskazać launcher kopii portable.
- Gdy brakuje bibliotek, dodatek wymienia je i po potwierdzeniu pobiera podpisany instalator Microsoftu dla wybranej architektury. Następnie otwiera zwykłe okno instalatora Windows.
- Wersja zawiera również poprawki Ctrl+A i położenia kursora Writera z roboczej wersji 1.1.9.

### English

- The add-on submenu under NVDA Tools now includes Visual C++ for LibreOffice. It can check a registered installation or a selected portable launcher.
- When required libraries are missing, the add-on lists them. After confirmation, it downloads the Microsoft-signed installer for the selected architecture and opens the standard Windows installer window.
- This build also includes the Writer Ctrl+A and caret position fixes from local build 1.1.9.

## 1.1.9 (robocza / local candidate)

### Polski

- W trybie fokusu Writer liczy zaznaczony tekst na podstawie zakresów dokumentu. Zaznaczenie całej tabeli zachowuje obsługę natywną.
- Dodatek odświeża fokus, gdy LibreOffice było już otwarte przy starcie NVDA.
- Przy powrocie do edycji w Writerze kursor trafia we właściwe miejsce także w tekście zawierającym emoji i znaki spoza podstawowego zakresu Unicode.
- Robocza zgodność ze starszym NVDA obejmuje anulowanie odczytu, okna aktualizacji i instalator dodatków.

### English

- In focus mode, Writer counts selected text from the document's selection ranges. Selecting the whole table keeps native handling.
- The add-on refreshes focus when LibreOffice is already open as NVDA starts.
- When returning to editing in Writer, the caret lands at the correct position in text containing emoji and characters outside the basic Unicode range.
- Compatibility work for older NVDA versions covers stopping reading, update dialogs, and the add-on installer.

## 1.1.8

### Polski

- Ręczne sprawdzenie bez nowej wersji kończy się jednym sygnałem i komunikatem „Brak dostępnych aktualizacji. Masz najnowszą wersję.”.

### English

- A manual check with no update ends with one sound and the message “No updates available. You have the latest version.”.

## 1.1.7

### Polski

- Dźwięk informacji Windows sygnalizuje ręczne sprawdzanie, wynik bez aktualizacji, rozpoczęcie pobierania i komunikat o trwającej operacji.
- Przypomnienie o potrzebnym restarcie ma dźwięk ostrzeżenia Windows.

### English

- The Windows information sound accompanies manual checks, up-to-date results, download starts and messages about operations already running.
- The Windows warning sound accompanies reminders to restart.

## 1.1.6

### Polski

- „Pokaż opis zainstalowanej wersji” otwiera okno NVDA. „Otwórz najnowsze wydanie na GitHubie” otwiera stronę w przeglądarce.
- Dźwięk ostrzeżenia Windows sygnalizuje ofertę nowej wersji i pytanie o restart po instalacji.

### English

- Show notes for the installed version opens an NVDA dialog. Open latest release on GitHub opens the release in the browser.
- The Windows warning sound accompanies the update offer and the restart prompt after installation.

## 1.1.5

### Polski

- Wydanie kontrolne do sprawdzenia aktualizacji z 1.1.4 na 1.1.5.

### English

- Control release for testing the update from 1.1.4 to 1.1.5.

## 1.1.4

### Polski

- Po błędzie limitu GitHuba lub problemie z połączeniem z API aktualizator sprawdza numer wydania na stronie GitHuba. Paczka z tej ścieżki przechodzi weryfikację SHA-256 i manifestu.

### English

- When GitHub rate limits a check or its release API is temporarily unavailable, the updater checks the latest release page. Packages downloaded through this path are checked against SHA-256 and the add-on manifest.

## 1.1.3

### Polski

- Ctrl+A podaje samą liczbę zaznaczonych znaków w polach edycji tekstu wszystkich sześciu aplikacji. W Writerze działa w trybie fokusu i przeglądania.
- Okno „Co nowego” otwiera opis zmian w polu tekstowym tylko do odczytu. Ma przyciski „Skopiuj do schowka” i „Zamknij”.

### English

- Ctrl+A announces only the character count in text editors across all six applications, including Writer focus and browse modes.
- The What's New dialog opens the release notes in a read-only text field with Copy to clipboard and Close buttons.

## 1.1.2

### Polski

- Odczyt faktycznie usuniętego znaku lub słowa w polach tekstowych Writer, Calc, Impress, Draw, Base i Math.
- Zaznaczenie wielu akapitów w Writerze podaje całkowitą liczbę znaków, gdy tekst jest długi.
- Przełącznik tych komunikatów na karcie Ogólne w Centrum dostępności.

### English

- Announce the character or word that was actually removed in text editors across Writer, Calc, Impress, Draw, Base and Math.
- Long selections spanning multiple Writer paragraphs report the complete character count.
- The General tab in Accessibility Center controls these announcements.

## 1.1.1

### Polski

- Dodatek używa prywatnego kanału UNO dla kopii LibreOffice z dołączonym Pythonem. Na komputerze testowym usuwa to dziesięciosekundową blokadę aktywacji COM w Calc i Impress z normalnym NVDA i UIAccess.
- Polecenia i listy elementów pobierają dane poza głównym wątkiem NVDA. Zmiana fokusu unieważnia oczekujące komunikaty z poprzedniego widoku. Listę można zamknąć podczas wczytywania.
- Calc sprawdza, czy żądanie w tle dotyczy właściwego okna skoroszytu. Po przerwanym odczycie pozostaje na poprzedniej komórce, dzięki czemu można ponowić polecenie.
- Impress zapamiętuje slajd po odczytaniu treści lub notatek. Nieudana próba pozwala ponowić odczyt i przełączenie notatek.

### English

- The add-on uses a private UNO channel when LibreOffice bundles Python. On the test computer this resolves the ten-second COM activation stall in Calc and Impress when NVDA runs with UIAccess.
- Commands and element lists load data outside the NVDA main thread. A focus change invalidates queued announcements from the old view. Element lists can be closed while loading.
- Calc checks that a background request targets the correct workbook window. If a cell read fails, it preserves the previous position so the command can be retried.
- Impress records a slide after reading its content or speaker notes. A failed read can be retried, including when switching to notes.

## 1.1.0

### Polski

- Dodano Centrum dostępności w menu Narzędzia, libreoffice enchanced, Ustawienia dostępności. Można włączyć lub wyłączyć ulepszenia całego pakietu, każdego z sześciu programów i wybrane funkcje. Zapisane ustawienia działają po ponownym uruchomieniu NVDA.
- Po aktualizacji i restarcie NVDA otwiera pełny opis zmian z paczki w języku dodatku. Opis można ponownie odczytać w Aktualizacjach. Automatyczne otwieranie można wyłączyć na karcie Ogólne.

### English

- Added Accessibility Center under Tools, libreoffice enchanced, Accessibility settings. Switch enhancements on or off for the entire suite, for any of the six applications, or for individual features. Saved settings take effect after restarting NVDA.
- After an update and restart, NVDA opens the full bundled release notes in the add-on language. The notes can be reopened from Updates. The General tab controls whether the notes open automatically.

## 1.0.2

### Polski

- Naprawiono zawieszenie poleceń Czytaj wszystko i NVDA+Spacja na komunikacie „Przygotowywanie dokumentu Writera”. Writer korzysta z prywatnego połączenia UNO, jeśli LibreOffice ma dołączonego Pythona.
- Awaria pojedynczego zadania UNO zwraca błąd do NVDA. Następne żądanie nadal może zostać obsłużone.
- W układzie desktop polecenie Czytaj wszystko to NVDA+Strzałka w dół. W układzie laptop to NVDA+A. W obu działa NVDA+Spacja.
- W Writerze sprawdzono oba układy NVDA na LibreOffice MSI 26.8.3.1 i PortableApps 26.2.4.2. W VM przygotowanie próbki 1819 bloków trwało w tle około 38 s. Przełączenie gotowego dokumentu zajęło 93 ms.

### English

- Fixes Say All and NVDA+Space getting stuck at “Preparing the Writer document”. Writer uses a private UNO connection when LibreOffice's bundled Python is available.
- A failed UNO job reports failure to NVDA. The worker can still handle subsequent requests.
- Say All uses NVDA+Down Arrow in the desktop layout and NVDA+A in the laptop layout. NVDA+Space works in both layouts.
- Both NVDA keyboard layouts were tested in Writer on LibreOffice MSI 26.8.3.1 and PortableApps 26.2.4.2. In the VM, background preparation of a 1,819-block sample took about 38 seconds. Switching the prepared document took 93 ms.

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
