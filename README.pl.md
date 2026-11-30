# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Pobierz najnowsze wydanie](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Zmiany](CHANGELOG.md)

Dodatek NVDA do czytania i edycji w LibreOffice dla Windows. W Writerze zapewnia tryb przeglądania z nawigacją jak po stronie internetowej, zwykły tryb fokusu do pisania, odczyt formatowania i czytanie od kursora do końca dokumentu. Obsługuje także Calc, Impress, Draw, Base i Math.

## Instalacja

Wersja 1.1.12 instaluje się od NVDA 2023.3. Próby interaktywne wykonano na NVDA 2026.3.1 i LibreOffice 26.8.3.1. Dodatek obsługuje LibreOffice z instalatora MSI i wydania PortableApps z dołączonym, działającym UNO.

Jeśli dodatek jest już zainstalowany, w NVDA otwórz **Narzędzia → libreoffice enchanced → Aktualizacje → Sprawdź teraz…**. Potwierdź pobranie i uruchom ponownie NVDA, gdy pojawi się pytanie.

1. Pobierz paczkę z rozszerzeniem `.nvda-addon` z [GitHub Releases](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest).
2. W NVDA otwórz **Narzędzia → Add-on store → Zainstaluj z pliku** i wskaż paczkę. Możesz też otworzyć pobrany plik w systemie Windows.
3. Uruchom ponownie NVDA, gdy zaproponuje to instalator. Nowa paczka aktualizuje wcześniejszą instalację dodatku.

Dodatek używa języka wyświetlania Windows. Obsługuje angielski, polski, niemiecki, chorwacki, francuski, rosyjski i hiszpański. Przy pozostałych językach używa angielskiego. Po aktualizacji uruchom ponownie NVDA, żeby wczytać menu, instrukcję i opis zmian we właściwym języku. Standardowe komunikaty NVDA i przyciski systemowe używają ustawień NVDA lub Windows.

### Visual C++ dla LibreOffice

Otwórz Narzędzia NVDA, menu libreoffice enchanced i podmenu „Visual C++ dla LibreOffice”. Możesz sprawdzić zarejestrowane LibreOffice albo wskazać plik `LibreOfficePortable.exe` lub `soffice.exe`. Po starcie dodatek sprawdza zarejestrowane wydanie w tle. Gdy wykryje brak, podaje nazwy bibliotek i architekturę programu. Pobranie i otwarcie oficjalnego, podpisanego instalatora Microsoftu wymaga potwierdzenia. [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Polecenie | Działanie |
| --- | --- |
| `NVDA+Spacja` | Przełącza tryb fokusu i przeglądania. Po powrocie do fokusu kursor edycji przechodzi do czytanego miejsca. |
| `H` i `1`–`6` | W przeglądaniu skaczą do nagłówka lub do nagłówka wskazanego poziomu. `Shift` odwraca kierunek. |
| `K` lub `Tab`, potem `Enter` | Przechodzi do łącza i je aktywuje. Obsługuje łącza do spisu treści i z powrotem do rozdziałów. |
| `T`, potem `Ctrl+Alt+strzałki` | Przechodzi do tabeli i po jej komórkach, w tym scalonych. NVDA odczytuje tekst, pozycję i dostępne nagłówki. |
| `NVDA+F7` | Otwiera listę łączy, nagłówków, tabel i komentarzy. |
| `NVDA+F5` | Wymusza ponowny odczyt dokumentu w trybie przeglądania. |
| `NVDA+Strzałka w dół` w układzie desktop, `NVDA+A` w układzie laptop | Czyta od bieżącej pozycji do końca. W fokusie kursor edycji podąża za odczytem. |
| `NVDA+F` | Odczytuje formatowanie przy kursorze przeglądu. |

Po otwarciu zapisanego dokumentu z lokalnego dysku dodatek zaczyna przygotowywać jego treść w tle, gdy dokument dostaje fokus. Gotowy odczyt jest ponownie używany, dopóki dokument się nie zmieni. Po edycji nowe przeglądanie lub „Czytaj wszystko” odczytuje aktualną treść.

Przy dłuższym odczycie NVDA mówi „Przygotowywanie dokumentu Writera”. Poczekaj na potwierdzenie trybu, odświeżenia lub rozpoczęcie czytania. Jeśli przerwiesz przygotowanie, wydaj polecenie ponownie po powrocie do dokumentu.

Użyj klawisza NVDA skonfigurowanego w czytniku, na przykład zwykłego `Insert` lub `Insert` z klawiatury numerycznej przy wyłączonym Num Lock. W fokusie strzałki czytają bieżący tekst oraz poziomy nagłówków. Ustawienia formatowania dokumentu w NVDA sterują odczytem atrybutów. Włączone zgłaszanie numerów stron podaje numer przy zmianie strony.

Writer wykonuje zwykłe skróty edycji. Dodatek odczytuje wynik `Ctrl+E`, `Ctrl+L`, `Ctrl+R` i `Ctrl+J` dla wyrównania, `Ctrl+B`, `Ctrl+I`, `Ctrl+U` i `Ctrl+D` dla formatowania znaków, `Ctrl+Shift+P` i `Ctrl+Shift+B` dla indeksów oraz `Ctrl+0`–`Ctrl+5` dla stylów akapitów. Odczytuje też nowy rozmiar czcionki po jej zmianie obsługiwanym skrótem. Przy następnym naciśnięciu klawisza rezygnuje ze spóźnionego komunikatu.

## Pozostałe aplikacje

| Aplikacja | Funkcje |
| --- | --- |
| Calc | `NVDA+Spacja` włącza lub wyłącza czytanie komórek. Użyj strzałek albo `Ctrl+Alt+strzałki`. `NVDA+F7` otwiera listę arkuszy, wykresów, formuł, notatek i pól. `NVDA+Alt+C` czyta notatkę, powtórzenie otwiera jej tekst. `NVDA+Shift+C` i `NVDA+Shift+R` ustawiają na bieżącą sesję kolumnę i wiersz nagłówków. Powtórzenie usuwa wybrany nagłówek. |
| Impress i Draw | `NVDA+Spacja` otwiera treść slajdów lub stron, `Escape` wraca do dokumentu. `NVDA+F7` pokazuje slajdy, strony i obiekty w odpowiednim kontekście. W pokazie Impress strzałki zmieniają slajd, a `Ctrl+Shift+S` przełącza treść i notatki prelegenta. |
| Base | W widoku danych tabeli `NVDA+Spacja` przełącza czytanie siatki, `Ctrl+Alt+strzałki` przechodzą po komórkach, a `NVDA+F7` otwiera bieżący wiersz do odczytu. |
| Math | `NVDA+Spacja` lub `NVDA+F7` otwiera tekst źródłowy bieżącej formuły. |

W edytorach tekstu wszystkich sześciu aplikacji `Ctrl+A` podaje liczbę zaznaczonych znaków. W Writerze działa w trybie fokusu i przeglądania. Zaznaczenie można skopiować przez `Ctrl+C`. W siatce Calc `Ctrl+A` zaznacza komórki według zasad arkusza.

## Centrum dostępności

W menu **NVDA > Narzędzia > libreoffice enchanced > Ustawienia dostępności…** jest karta Ogólne oraz karty Writer, Calc, Impress, Draw, Base i Math. Każdą aplikację można wyłączyć osobno. Na kartach wybierasz także ułatwienia, z których korzystasz. Potwierdź przyciskiem OK i uruchom ponownie NVDA, żeby zastosować zmiany.

Po aktualizacji i restarcie NVDA otwiera opis zmian z dołączonej dokumentacji w języku dodatku. Fokus od razu trafia do pola tylko do odczytu. Klawiszem Tab przejdziesz do przycisków „Skopiuj do schowka” i „Zamknij”. Możesz wrócić do niego przez **Aktualizacje > Pokaż opis zainstalowanej wersji**. Przełącznik automatycznego otwierania opisu jest w karcie Ogólne.

## Aktualizacje, strona i wsparcie

Naciśnij `NVDA+N` i wejdź w **Narzędzia → libreoffice enchanced**.

- W **Aktualizacje** są **Sprawdź teraz…**, **Ustawienia aktualizacji…** oraz **Otwórz najnowsze wydanie na GitHubie**. Ta pozycja otwiera GitHuba w przeglądarce. Domyślnie dodatek sprawdza około 10 sekund po starcie NVDA i co 60 minut. Pole startu działa osobno, a odstęp `0` wyłącza sprawdzanie okresowe. Ręczne sprawdzanie jest dostępne cały czas.
- Przy nowszej wersji NVDA podaje numer wydania i pyta o pobranie oraz instalację. Dźwięk ostrzeżenia Windows towarzyszy ofercie i komunikatom o restarcie. Ręczne sprawdzenie bez nowej wersji daje jeden dźwięk oraz komunikat „Brak dostępnych aktualizacji. Masz najnowszą wersję.”. Dźwięk informacji sygnalizuje też rozpoczęcie pobierania i trwającą operację. Po zaakceptowaniu pobiera pakiet, sprawdza rozmiar i SHA-256, a instalator NVDA proponuje restart po przygotowaniu aktualizacji.
- **Strona dodatku** prowadzi do tego repozytorium. Ten sam adres jest zapisany w metadanych używanych przez opcję **Otwórz stronę dodatku** w Sklepie NVDA. **Instrukcja** otwiera pomoc dołączoną do paczki.
- W **Wsparcie i kontakt** są PayPal, Revolut, strona autora i zgłoszenia w repozytorium. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Strona Proszczoka](https://proszczok.pl/) · [Zgłoś problem](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## Jak to działa

- Moduł aplikacji rozszerza obsługę LibreOffice wbudowaną w NVDA. Do zwykłej edycji pozostawia obsługę IAccessible2 i rzeczywisty kursor Writera. Tryb przeglądania buduje zakresy tekstu z modelu UNO, dostarcza NVDA strukturę dokumentu i mapuje czytane miejsce na kursor edycji. [Przewodnik dla deweloperów NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [Kod modułu LibreOffice w NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- Żądania UNO są wykonywane na osobnym wątku. Obejmuje to strukturę i ruchy kursora Writera, odczyt komórek, rozpoznanie pokazu, dane slajdów, listy elementów, wiersze bazy i źródło wzoru. NVDA przetwarza fokus i gesty podczas oczekiwania. Writer pobiera właściwości grupami i używa indeksu zakresów do odszukania kursora.
- UNO dostarcza strukturę tekstu, numerację, style, tabele, hiperłącza i model pozostałych programów pakietu. Dodatek łączy się przez lokalny potok Windows bieżącego użytkownika, gdy LibreOffice ma dołączonego Pythona. Ta sama droga obsługuje wydania przenośne i osobne profile. Przy braku dołączonego Pythona pojedyncza zarejestrowana instalacja może udostępniać UNO przez COM. To żądanie również odbywa się w tle. Proces powiązany z oknem określa, do której kopii LibreOffice dodatek wysyła żądanie. Pierwsze połączenie przez potok może potrwać kilka sekund. [LibreOffice SDK](https://api.libreoffice.org/) · [Model dokumentu](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Kursor widoku](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [Kod interfejsu UNO w LibreOffice](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [Rejestracja UNO w COM](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- Aktualizator sprawdza publiczne `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest`. Używa wyłącznie stabilnych wydań, porównuje wersje numerycznie i przyjmuje paczkę tego wydania z SHA-256 podaną w metadanych zasobu GitHuba. Po pobraniu sprawdza też identyfikator i wersję w manifeście. Wbudowany instalator NVDA sprawdza zgodność z API NVDA. [GitHub Latest Release](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Zasoby wydania](https://docs.github.com/en/rest/releases/assets)
- Dokumenty i formatowanie dodatku są odczytywane lokalnie. Zapytania aktualizatora pobierają metadane i plik wydania po HTTPS. Ustawienia aktualizacji są zapisywane w profilu NVDA. Odnośniki wsparcia otwierają wybraną stronę w domyślnej przeglądarce.

## Budowanie i rozwój

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.12.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

Skrypt budowania używa biblioteki standardowej Pythona. Tworzy paczkę, sumę SHA-256 i katalogi językowe z `translations/*.json`. `addon/appModules/libreofficeEnchanced` zawiera integrację NVDA z LibreOffice, a `addon/globalPlugins/libreofficeEnchanced` menu i aktualizator. `tools/make_fixtures.py` tworzy przykładowe dokumenty do testów.

Do następnego stabilnego wydania zwiększ numer w `addon/manifest.ini`, zbuduj paczkę i opublikuj tag `v<wersja>` z plikiem `libreoffice-enchanced-<wersja>.nvda-addon`. Dodaj sumę SHA-256 dla pobierania ręcznego. Oznacz wydanie jako najnowsze po sprawdzeniu zasobu i SHA-256 zwracanej przez GitHub.

Kod źródłowy i paczka są na licencji GNU GPL 2.0 lub nowszej (`GPL-2.0-or-later`). [Pełny tekst licencji](LICENSE)
