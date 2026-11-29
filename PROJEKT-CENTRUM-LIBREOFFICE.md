# Centrum dostępności LibreOffice dla NVDA

Projekt rozbudowy dodatku **libreoffice enchanced**. Punkt wyjścia to publiczne wydanie **1.0.2**. Dokument opisuje docelowe zachowanie, stan kodu i próby potrzebne do podjęcia dalszych decyzji. Wyniki uruchomień trafiają do [raportu z testów](evidence/centrum-20261129/RAPORT-TESTOW.md).

## Cel i zakres

Użytkownik NVDA ma móc samodzielnie otworzyć, przeczytać, poprawić, zapisać i oddać dokument. W arkuszu ma móc wpisać dane, użyć formuły, przefiltrować tabelę i odczytać wykres. W prezentacji ma móc przygotować slajdy, sprawdzić kolejność treści i poprowadzić pokaz z notatkami. To są pierwsze trzy obszary potrzebne do przesiadki z Worda, Excela i PowerPointa.

Jedna paczka dla NVDA ma obejmować Writer, Calc, Impress, Draw, Base i Math. Wspólne okno ustawień ma pozwolić włączać całe moduły i pojedyncze ułatwienia. Praca na dokumentach ma być możliwa offline. Funkcje czytania i edycji trzeba sprawdzać w LibreOffice instalowanym i przenośnym, z polskimi i angielskimi komunikatami, w układach desktop i laptop NVDA.

Punktem odniesienia jest przebieg pracy z klawiaturą i NVDA w Office 2024. Porównujemy zadanie, czas od klawisza do odpowiedzi, pozycję fokusu i to, co użytkownik musi usłyszeć. Scenariusze Microsoftu dają listę czynności, które trzeba umieć wykonać również w LibreOffice. [Word z czytnikiem](https://support.microsoft.com/en-us/accessibility/word/basic-tasks-using-a-screen-reader-with-word) · [Excel z czytnikiem](https://support.microsoft.com/en-us/accessibility/excel/basic-tasks-using-a-screen-reader-with-excel) · [PowerPoint z czytnikiem](https://support.microsoft.com/en-gb/accessibility/powerpoint/basic-tasks-to-create-a-presentation-in-powerpoint-with-a-screen-reader)

## Co mamy w 1.0.2

| Program | Funkcje dodatku udostępnione w 1.0.2 | Pierwsze obszary do zmierzenia |
| --- | --- | --- |
| Writer | Tryb przeglądania i fokusu, „Czytaj wszystko”, nagłówki, łącza ze skokiem do spisu, tabele, lista elementów i komunikaty o formatowaniu. | Wczytywanie dużego i właśnie edytowanego dokumentu, zmiana fokusu w trakcie odczytu, opóźnienia po strzałkach, powrót kursora do miejsca edycji. |
| Calc | Odczyt komórek, przejścia po siatce, nagłówki ustawiane na sesję, notatki i lista arkuszy, wykresów, formuł i pól. | Szybka zmiana komórki, dwie otwarte książki, duży arkusz, edycja komórki, lista elementów, filtry i wykresy. |
| Impress | Odczyt slajdów i notatek, lista slajdów i obiektów oraz skrót do przełączania notatek w pokazie. | Fokus w edytorze, miniatury, przejście do pokazu i powrót, pozycja po przejściu między slajdami, czytanie obiektów w kolejności. |
| Draw | Odczyt stron i obiektów. | Rozróżnianie obiektów tego samego typu, grupy, opis alternatywny, warstwy i powrót do zaznaczenia. |
| Base | Tryb czytania danych tabeli, ruch po komórkach i odczyt bieżącego wiersza. | Kolumny z poukrywanymi polami, puste dane, formularze, widoki wyników i potwierdzanie zapisu rekordu. |
| Math | Wyświetlenie źródła bieżącej formuły do odczytu. | Złożony wzór, rozróżnienie składni od mowy matematycznej i ruch po częściach wyrażenia. |

Zakres obecnych skrótów pochodzi z dokumentacji i kodu wydania. Wiersz w tabeli opisuje funkcję, a jej wynik na danej konfiguracji wynika z konkretnej próby. [Instrukcja 1.0.2](README.md#writer) · [Moduł aplikacji](addon/appModules/libreofficeEnchanced/__init__.py)

W 1.0.2 przenieśliśmy przygotowanie modelu Writera na osobny wątek i wybraliśmy prywatne połączenie UNO, gdy LibreOffice ma dołączonego Pythona. Z dotychczasowych pomiarów wynika, że na VM przygotowanie dużej próbki mogło zająć 38 s, a ponowne przełączenie po przygotowaniu 93 ms. Przy Calc i Impress w kodzie pozostały synchroniczne wywołania przez UNO na ścieżce obsługi fokusu. W Calc występują także podczas ruchu w trybie czytania, a w Impress podczas ogłaszania slajdu. To potencjalne źródła blokad do zmierzenia w aktualnej macierzy. [Stan prac 1.0.2](WORK_STATE.md#punkt-wznowienia-102) · [Obsługa fokusu i gestów](addon/appModules/libreofficeEnchanced/__init__.py#L90)

## Pierwsza paczka centrum 1.1.0

Lokalna paczka próbna zawiera kartę Ogólne oraz sześć kart aplikacji w menu **Narzędzia > libreoffice enchanced > Ustawienia dostępności…**. Dostępne przełączniki sterują ułatwieniami istniejącymi w projekcie. Stan jest zapisywany w profilu NVDA i wczytywany przy restarcie. To pozwala NVDA od nowa dobrać standardową lub rozszerzoną obsługę fokusu i tekstu dla otwartych dokumentów.

Aktualizacja przez instalator NVDA oznacza paczkę tylko wtedy, gdy zastępuje wcześniejszą wersję. Po restarcie otwiera się opis zawarty w paczce. Można go ponownie otworzyć w **Aktualizacjach > Pokaż opis zainstalowanej wersji**. Karta Ogólne pozwala wyłączyć wyświetlanie przy aktualizacji. Główne ustawienia dostępności działają niezależnie od Aktualizacji i Wsparcia.

## Poprawka połączenia w 1.1.1

Po próbach na zainstalowanym NVDA dodatek wykorzystuje prywatny transport UNO przy dostępności dołączonego Pythona. Dane Calc, Impress, Draw, Base i Math przechodzą przez wątek roboczy UNO. Okna NVDA dostają tekst i indeksy elementów. Obiekty UNO i operacja przejścia do elementu pozostają po stronie wątku roboczego. [Diagnoza połączenia](evidence/centrum-20261129/DIAGNOZA-POLACZENIA.md) · [Próby poprawki](evidence/centrum-20261129/RAPORT-1.1.1.md)

## Centrum ustawień

### Jak otworzyć i obsłużyć

Proponowana nazwa to **Centrum dostępności LibreOffice** po polsku i **LibreOffice Accessibility Center** po angielsku. Wejście z dotychczasowego menu NVDA, w **Narzędzia > libreoffice enchanced > Ustawienia dostępności…**. Drugi punkt dostępu można dodać do standardowych ustawień NVDA, jeśli obie drogi otwierają ten sam stan i NVDA pozwala to zrobić bez dwóch niezależnych formularzy.

Kategorie to **Ogólne**, **Writer**, **Calc**, **Impress**, **Draw**, **Base**, **Math** i **Diagnostyka**. W aktualizatorze zostają jego własne ustawienia. Standardowe kontrolki i dialog NVDA dają obsługę klawiatury, mowy i brajla. Tab przechodzi przez kontrolki, Spacja zmienia stan pola, Escape anuluje, Zastosuj zatwierdza zmiany bez zamykania, OK zatwierdza i wraca do poprzedniego okna. Po zmianie kategorii NVDA ogłasza jej nazwę. Każde pole ma samodzielną etykietę, np. „Odczytuj nagłówki przy zmianie komórki”, i krótką pomoc tylko gdy jest potrzebna. [Przewodnik programistyczny NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#plugins) · [Ustawienia NVDA](https://api.nvaccess.org/documentation/userGuide.html#NVDASettings)

### Co można włączyć i wyłączyć

| Kategoria | Proponowane przełączniki i wybory |
| --- | --- |
| Ogólne | Ulepszenia w całym pakiecie, odczyt komunikatów wspólnych okien, poziom szczegółowości, przywrócenie ustawień domyślnych. |
| Writer | Tryb przeglądania, przygotowanie w tle, rozszerzony odczyt ciągły, komunikaty formatowania, numery stron zgodnie z ustawieniami NVDA, przypisy i śledzone zmiany. |
| Calc | Tryb czytania, nagłówki, utrwalanie własnych nagłówków, ogłaszanie adresu komórki, szczegóły formuły i błędu, filtry i wykresy. |
| Impress | Odczyt przy zmianie slajdu, odczyt obiektów podczas edycji, oznajmianie numeru i tytułu slajdu, sposób czytania notatek podczas pokazu. |
| Draw | Lista stron i obiektów, czytanie grup, warstw i położenia, opisy alternatywne. |
| Base | Poruszanie się po siatce, czytanie nagłówków kolumn i wiersza, dodatkowe komunikaty formularzy i wyników. |
| Math | Czytanie składni źródłowej, mowa matematyczna, nawigacja po częściach wzoru i zgodność z dostępnym silnikiem matematycznym NVDA. |
| Diagnostyka | Wersje NVDA, dodatku i LibreOffice, rozpoznany tryb programu, sposób połączenia, liczba i czasy żądań, przycisk zapisania raportu na dysku. |

Każda aplikacja ma przełącznik „Włącz ulepszenia dla …”. Jej wyłączenie zwraca wydarzenia, skróty i fokus do standardowej obsługi NVDA i LibreOffice, także jeżeli okno jest już otwarte. Główny przełącznik powoduje ten sam efekt dla całego pakietu. Przy wyłączonym module jego ustawienia szczegółowe zachowują wartości. Przestawienie opcji w centrum nie modyfikuje zawartości dokumentu. Przywrócenie domyślnych ustawień modułu i wszystkich ustawień ma jawne, odrębne przyciski.

Migracja z 1.0.2 powinna zachować obecnie działające funkcje i preferencje aktualizatora. Nowe funkcje o niepotwierdzonym zachowaniu startują z ustawieniem umożliwiającym świadome włączenie. Każdy przełącznik działa przy następnym właściwym zdarzeniu po zatwierdzeniu. Jeżeli wyłącza bieżący tryb czytania, pozycja kursora i fokus mają przejść do właściwego miejsca edycji. Podczas wyłączania anulujemy oczekujące wyniki, żeby NVDA nie zaczął czytać starej komórki, slajdu czy okna.

Ustawienia zapisujemy z wersją schematu i rozsądną wartością domyślną przy braku pola. Bazowo preferencje obowiązują dla profilu użytkownika NVDA. Tryby specyficzne dla komponentów rozpoznaje kod dodatku, bo wiele okien LibreOffice współdzieli jeden proces. Skróty można przypisywać przez **Zdarzenia wejścia** NVDA. Należy sprawdzić gesty z Insertem, jego wariantem z klawiatury numerycznej i Caps Lockiem według ustawień użytkownika, a także kombinacje zajęte przez aplikację lub system. [Profile i zdarzenia wejścia NVDA](https://api.nvaccess.org/documentation/userGuide.html#ConfigurationProfiles) · [Publiczne API konfiguracji NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#definition-of-the-public-api)

## Writer

1. Po otwarciu dokumentu fokus trafia w tekst. Strzałki w trybie edycji dają bieżący wiersz i poziom nagłówka. Przy zmianie stylu lub wyrównania użytkownik słyszy wynik operacji jeden raz, według ustawień formatowania NVDA.
2. Można przełączać fokus i przeglądanie, przejść do nagłówka, tabeli lub łącza, uruchomić łącze spisu treści i wrócić do właściwego miejsca edycji. „Czytaj wszystko” działa od bieżącej pozycji i dociera do ostatniego akapitu. Przerwanie i kolejna próba korzystają z aktualnej pozycji.
3. Do listy elementów warto dołożyć przypisy, zakładki, listy i śledzone zmiany. Dla zmiany trzeba podać rodzaj, autora i tekst, jeśli dokument udostępnia te dane. Dla obrazu pomocne są podpis i tekst alternatywny. Komentarz i przypis mają prowadzić z powrotem do swojego miejsca w tekście.
4. Tabele wymagają dokładnego odczytu nagłówków, scalonych komórek i tabel zagnieżdżonych. Zapamiętywanie nagłówków w pliku powinno być osobną świadomą czynnością. W tabeli użytkownik ma móc zidentyfikować bieżący wiersz i kolumnę.
5. Najpierw pobieramy informacje potrzebne do pierwszej czynności, a pozostałe w tle. Wielkość indeksu i liczba zapytań UNO do zweryfikowania na plikach z wieloma akapitami, obrazami i złożonym formatowaniem. Zmiana, cofnięcie, ponowne wczytanie i przejście do innego dokumentu unieważniają odpowiednią wersję indeksu. [Model tekstu UNO](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Przypisy w UNO](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XFootnotesSupplier.html)

## Calc

1. Strzałki podają wartość i adres komórki oraz nagłówki według preferencji. Informacja „pusta”, typ wartości, formuła lub komunikat błędu muszą dać się rozróżnić. Format procentów, daty i waluty odpowiada temu, co wyświetla arkusz. Odczyt formuły jest dostępny osobnym gestem.
2. Podczas wpisywania tekstu lub formuły działają natywne strzałki edycji, zaznaczenie, Enter i Escape. Po zatwierdzeniu NVDA ogłasza poprawny wynik i nową komórkę. Przełączenie arkusza, pliku i okna resetuje dane przypisane do poprzedniej siatki.
3. Tabela z nagłówkiem, zakres filtrowany, ukryte wiersze, blokada edycji, dynamiczna formuła i komórka scalona potrzebują celowych prób. W filtrze użytkownik ma odczytać kolumnę, stan filtra i liczbę dopasowań, jeśli model ją udostępnia. Listę walidacji można przeszukać klawiaturą i potwierdzić wybór.
4. Z listy elementów można przejść do wykresu, a z wykresu do danych. Proponowany odczyt obejmuje tytuł, osie, jednostki, nazwy serii i kolejne punkty przy żądaniu. Przy dużych danych pobieramy tylko potrzebny zakres. Zaznaczenie dużego obszaru ogłasza adres zakresu, a podsumowanie i odczyt całej kolumny są na żądanie.
5. Ustawienia nagłówków z 1.0.2 są sesyjne. Dla trybu trwałego osobno oceniamy zapis lokalny i metadane w pliku. Lokalny zapis musi rozróżniać plik, kartę i widok oraz umożliwić usunięcie ustawienia. Dla plików udostępnianych testujemy zachowanie ODS i XLSX oraz otwarcie w Excelu na kopii. [Model arkusza UNO](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1sheet_1_1SpreadsheetDocument.html) · [Interfejs tabeli dostępności](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1accessibility_1_1XAccessibleTable.html)

## Impress

1. W edytorze przejście między slajdami podaje numer i tytuł. Właściwe skróty przechodzą między miniaturami, obszarem slajdu, konspektem i notatkami. Powrót z dialogu zachowuje slajd i zaznaczony obiekt.
2. Lista obiektów podaje typ, dostępną nazwę, krótki tekst i stan zaznaczenia. Obiekty obejmują tytuły, pola tekstowe, obrazy, kształty, tabele, wykresy i grupy. Z listy można skoczyć do obiektu i przejść do jego zwykłej edycji.
3. Zmianę kolejności odczytu rozpatrujemy na przykładzie prezentacji z nakładającymi się elementami i z grupą. Kolejność warstw, kolejność Tab i logiczna kolejność czytania wymagają osobnych prób. Dla brakującej kolejności trzeba przedstawić przewidywalną regułę i umożliwić sprawdzenie jej na syntetycznym slajdzie.
4. W pokazie użytkownik odczytuje treść i notatki, przechodzi w obie strony, wraca do edytora i może przewinąć do konkretnego slajdu. Zmiana kilku slajdów szybko po sobie powinna zostawić mowę aktualnego slajdu. Sprawdzamy przypadki z pustym slajdem, animacją, notatkami i oddzielnym widokiem prowadzącego. [Strony rysunku UNO](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1drawing_1_1XDrawPagesSupplier.html) · [Interfejs pokazu UNO](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1presentation_1_1XSlideShow.html)

## Draw

Strony, kształty i grupy mają być dostępne na liście pozwalającej nazwać i wybrać właściwy obiekt. Użytkownik powinien móc odczytać typ, opis, przybliżoną pozycję, warstwę i stan blokady. W grupie potrzebne są wejście, przechodzenie po elementach i powrót. Ułatwienia Impress do listy obiektów i wspólnego modelu rysunku można wykorzystać również tutaj. Dla typowej czynności sprawdzamy zaznaczenie, zmianę nazwy i położenia, zgrupowanie oraz cofnięcie na próbce ODG.

## Base

W siatce oprócz wartości istotne są nazwa kolumny, pozycja, pusta wartość, tryb odczytu lub edycji i ewentualne potwierdzenie. Wynik zapytania, formularz, podformularz i ekran listy tabel mają różne konteksty. Z klawiatury użytkownik powinien odnaleźć pole i związaną etykietę, przejść do kolejnego rekordu i rozpoznać błąd zapisu lub konflikt. Najpierw testujemy lokalną testową bazę, także wynik tylko do odczytu oraz pusty zbiór. Próbę edycji danych i usunięcia rekordu wykonujemy na kopii bazy. [Model wyniku zapytania UNO](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1sdbc_1_1XResultSet.html)

## Math

Źródło StarMath przydaje się przy edycji. Osobny tryb ma podawać strukturę wyrażenia. Przykładowe zadanie to odczyt całego ułamka, wejście do licznika i mianownika, odczyt indeksu oraz powrót do całego wzoru. Mowa i brajl matematyczny zależą od właściwości danych i obsługi zainstalowanego silnika. Do sprawdzenia jest uzyskanie poprawnego MathML z modelu i wywołanie zgodnego API NVDA. Zestaw prób obejmuje wzór samodzielny i osadzony w tekście lub slajdzie, macierz, pierwiastek, indeksy oraz składnię z błędem. [Matematyka w NVDA](https://api.nvaccess.org/documentation/userGuide.html#ReadingMath)

## Funkcje wspólne i zgodność plików

- Lista elementów powinna działać przewidywalnie po kartach, stronach, slajdach i obiektach. Enter przechodzi do miejsca, Escape wraca do poprzedniego fokusu. Pusta lista podaje czytelny komunikat.
- Audyt wspólnych okien obejmuje otwieranie, zapisywanie pod nową nazwą, import CSV, wyszukiwanie, eksport PDF i ostrzeżenie o formacie. Sprawdzamy nazwę i rolę kontrolki, stan, domyślną akcję, treść błędu oraz powrót do dokumentu. Wykorzystujemy standardowe komunikaty NVDA i odczyt kontekstu dostępny z aplikacji.
- Najpierw porównamy ODT i DOCX, ODS i XLSX, ODP i PPTX. Zadanie „otwórz, zmień, zapisz kopię, otwórz ponownie” sprawdza dane, odczyt, kolejność, strukturę i to, czy goły LibreOffice zachował ją na dysku. Makra, obiekty OLE, szczególne filtry importu i zgodność wyglądu są odrębnymi przypadkami zgodności dokumentów. Błąd formatu lub utratę danych po zapisie klasyfikujemy w konkretnej aplikacji i na konkretnej próbce.
- Język komunikatów dodatku odpowiada językowi wyświetlania Windows. Polski system używa polskiego, a inny język używa angielskiego. Komunikaty natywne zależą od ustawień NVDA i LibreOffice. Opis polski i angielski obejmuje każdą nową opcję, etykietę, podpowiedź i skrót.
- Brajl jest osobnym zakresem pomiaru. Wirtualny podgląd pozwala sprawdzić kolejność tekstu, a rzeczywisty monitor brajlowski i jego przyciski wymagają oddzielnej próby.

## Rozwiązanie techniczne

Przy szybkiej nawigacji korzystamy w pierwszej kolejności z aktualnych zdarzeń i obiektów dostępności Windows. IAccessible2 pozwala NVDA dostać fokus, rolę, stan i część danych tekstowych. UNO przydaje się do struktury dokumentu, danych arkusza, obiektów i bieżącego widoku. Gdy w obu źródłach brakuje potrzebnej informacji, trwała poprawka może wymagać zmiany po stronie LibreOffice lub NVDA. W takim przypadku warto zapisać minimalny plik odtwarzający problem, jego wersje i kroki z klawiatury. [Kod mostu dostępności LibreOffice](https://docs.libreoffice.org/winaccessibility.html) · [SDK LibreOffice](https://api.libreoffice.org/) · [Moduł soffice w NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)

Model dokumentu i cięższe żądania mają być poza głównym wątkiem NVDA. Ścieżka klawisza wybiera komendę i bieżący kontekst. Wątek połączenia zwraca proste dane, a główny wątek podejmuje decyzję o czytaniu i aktualizacji interfejsu. Po zmianie okna, komórki, slajdu, dokumentu lub opcji spóźniona odpowiedź jest odrzucana. Każda ścieżka ma obsłużyć utratę połączenia, poprawny powrót oraz ograniczoną kolejkę. Masa odczytów po szybkim strzałkowaniu nie może tworzyć kolejki starej mowy. Warto przenosić potwierdzone rozwiązania z Writera do wspólnego kodu po sprawdzeniu zależności pozostałych programów.

Rozpoznanie aktywnego procesu, profilu i dokumentu jest ważne przy wydaniu portable, dwóch otwartych oknach i jednoczesnej instalacji MSI. Test ma wykazać, że dane pochodzą z właściwego dokumentu. Proponowana diagnostyka zapisuje lokalnie czasy i typy zdarzeń oraz wersje. Zrzut treści i nazw dokumentów użytkownika wymaga osobnej, świadomej decyzji. Model konfiguracji ma rozwiązać zmianę ustawień na żywo, ponowne uruchomienie NVDA oraz powrót do ustawień domyślnych.

## Macierz prób i sposób pomiaru

| Obszar | Jak sprawdzać |
| --- | --- |
| Środowiska | VM z ustalonymi wersjami MSI i PortableApps, następnie rzeczywista instalacja na komputerze Roberta. Zapisujemy wersję NVDA, LibreOffice, dodatku, układ, język i SHA-256 testowanej paczki. |
| Tryb odniesienia | Czysty NVDA z LibreOffice, aktualny dodatek z LibreOffice i NVDA z Office 2024 na plikach próbnych. Porównujemy te same czynności, podobny etap otwarcia pliku i ustawienia czytnika. |
| Nawigacja | Skróty przez wirtualną klawiaturę lub klawiaturę hosta, a w próbach instrumentowanych przez mechanizm gestów NVDA. Zapisujemy metodę i kontrolujemy pozycję, treść mowy oraz powrót fokusu. |
| Czas | Oddzielnie pierwsze użycie, gotowy dokument, reakcja na pojedynczy klawisz, seria ruchów i zmiana dokumentu. Zapisujemy czas do zakolejkowania oczekiwanego tekstu i najdłuższy odstęp pracy pętli NVDA. Czas dźwięku z głośnika wymaga osobnego pomiaru. |
| Dane | Mały, duży i edytowany dokument. Testy formatów z zachowaniem kopii. Tabele, nagłówki, łącza, filtrowanie, wykres, tytuł i notatki slajdu, kształty, formularze, formuły. |
| Zdarzenia trudne | Szybkie strzałki, druga instancja dokumentu, cofnięcie, anulowanie, zamknięcie i ponowne otwarcie, zmiana arkusza i utrata połączenia. |
| Centrum | Klawiatura i mowa przy przechodzeniu po kategoriach, wyłączenie konkretnej funkcji, całego modułu i całego dodatku, zapis po restarcie, cofnięcie zmian przez Escape, migracja i ustawienia domyślne. Te próby są kryterium odbioru po implementacji. |
| Komunikaty | PL i EN, oba układy klawiatury, ustawienia raportowania NVDA, język dokumentu i dane zapisane w pliku. |

Wynik jednej reakcji nie opisuje powtarzalności. Dla etapu porównawczego należy zebrać kilkadziesiąt powtórzeń prostych ruchów i podać medianę, 95. percentyl oraz największe opóźnienie z liczbą prób. Dla obecnego rozpoznania każda instrumentowana wartość dostaje opis pomiaru i liczbę obserwacji. Skrypt uruchomiony na prawdziwym NVDA może potwierdzić poprawny gest, stan i mowę w kolejce. Fizyczny dźwięk, brajl i pomiar sprzętowy zapisujemy jako osobne próby.

Proponowany cel roboczy dla prostej nawigacji po gotowej treści to odpowiedź w kolejce mowy poniżej 150 ms w co najmniej 95% ruchów na komputerze użytkownika. Cel wymaga porównania z bazą Office i z natywnym NVDA. Czas pierwszego przygotowania i wielkość dokumentu raportujemy oddzielnie. Najważniejszy warunek to działające strzałki, przerwanie i zmiana okna także wtedy, gdy model wciąż się przygotowuje.

## Kolejność następnych prac

1. Zmierzyć obecne ścieżki i wyciągnąć blokujące żądania z obsługi fokusu i strzałek. Powtórzyć regresje Writera, zwłaszcza czytanie do końca i przerwanie przy zmianie okna.
2. Dodać dostępne centrum z przełącznikiem globalnym, przełącznikami sześciu komponentów i kilkoma rzeczywistymi opcjami już działających funkcji. Zweryfikować zapis, użycie podczas edycji i powrót do obsługi natywnej.
3. Uzupełnić codzienną pracę w Calc i Impress o wyniki z audytu. W Calc zacząć od odczytu komórki i nagłówków, w Impress od fokusu i obiektów w edycji. Po każdej zmianie powtarzać scenariusz od otwarcia do zapisu kopii.
4. Rozwinąć brakujące funkcje Writera oraz obsługę Draw, Base i Math według odtworzonych przypadków. Audyt okien wspólnych prowadzić na tych samych zadaniach. Ustalić przypadki wymagające zmiany w LibreOffice lub NVDA.
5. Przed wydaniem powtórzyć kluczową macierz z gotowej paczki, sprawdzić oba języki i aktualizację oraz zapisać wyniki przy stanie projektu.
