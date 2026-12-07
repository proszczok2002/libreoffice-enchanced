# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Preuzmite najnovije izdanje](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Bilješke o izdanjima](CHANGELOG.md)

Ovaj dodatak za NVDA omogućuje čitanje i uređivanje dokumenata u LibreOfficeu za Windows. U Writeru se možete kretati dokumentom kao po web-stranici u modusu pregleda, uređivati tekst u modusu fokusa, čuti promjene oblikovanja i neprekidno čitati od položaja kursora. Dodatak podržava i Calc, Impress, Draw, Base i Math.

## Instalacija

Verziju 1.1.15 možete instalirati ako imate NVDA 2023.3 ili noviji. Dosadašnje interaktivne provjere provedene su uz NVDA 2026.3.1 i LibreOffice 26.8.3.1. Dodatak podržava LibreOffice instaliran putem paketa MSI i izdanja PortableApps s ispravnom ugrađenom podrškom za UNO.

Ako je dodatak već instaliran, u izborniku NVDA odaberite **Alati → libreoffice enchanced → Ažuriranja → Provjeri sada…**. Potvrdite preuzimanje i ponovno pokrenite NVDA kada se pojavi upit.

1. Preuzmite paket s nastavkom `.nvda-addon` sa [stranice izdanja na GitHubu](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest).
2. U izborniku NVDA odaberite **Alati → Upravitelj dodataka → Instaliraj iz vanjskog izvora** i pronađite preuzeti paket. Datoteku možete otvoriti i izravno u sustavu Windows.
3. Ponovno pokrenite NVDA kada se pojavi upit. Ako je prethodna verzija dodatka već instalirana, novi će je paket ažurirati.

Pri pokretanju NVDA dodatak odabire jezik prema jeziku prikaza sustava Windows. Podržani su engleski, poljski, njemački, hrvatski, francuski, ruski i španjolski. Za ostale jezike prikaza upotrebljava se engleski. Jezik standardnih govornih poruka čitača NVDA i sistemskih gumba ovisi o jeziku čitača odnosno sustava Windows.

### Visual C++ za LibreOffice

U izborniku NVDA odaberite **Alati → libreoffice enchanced → Visual C++ za LibreOffice**. Možete provjeriti registriranu instalaciju ili odabrati `LibreOfficePortable.exe` ili `soffice.exe` za prijenosnu kopiju. Nakon pokretanja dodatak u pozadini provjerava registriranu instalaciju. Ako nedostaju potrebne biblioteke, prikazat će njihove nazive i arhitekturu programa. Nakon vaše potvrde preuzet će i otvoriti službeni instalacijski program s Microsoftovim digitalnim potpisom. [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Naredba | Radnja |
| --- | --- |
| `NVDA+razmaknica` | Prebacuje između modusa fokusa i modusa pregleda. Pri povratku u modus fokusa kursor za uređivanje premješta se na mjesto čitanja. |
| `H` ili `1`–`6` | U modusu pregleda prelazi na sljedeći naslov ili na naslov odabrane razine. Držite `Shift` za kretanje unatrag. |
| `K` ili `Tab`, zatim `Enter` | Pronalazi i aktivira vezu. To vrijedi i za veze koje vode na sadržaj dokumenta te iz sadržaja na pojedine odjeljke. |
| `T`, zatim `Ctrl+Alt+strelice` | Pronalazi tablicu, a zatim se kreće po ćelijama, uključujući spojene ćelije. NVDA čita tekst, položaj ćelije i dostupna zaglavlja. |
| `NVDA+F7` | Otvara popis veza, naslova, tablica i komentara. |
| `NVDA+F5` | Ponovno učitava dokument u modusu pregleda. |
| `NVDA+strelica dolje` na rasporedu za stolna računala, `NVDA+A` na rasporedu za prijenosna računala | Čita od trenutačnog položaja do kraja. U modusu fokusa kursor za uređivanje prati mjesto čitanja. |
| `NVDA+F` | Čita podatke o oblikovanju na položaju preglednog kursora. |

Kada dokument spremljen na lokalnom disku prvi put dobije fokus, dodatak priprema njegov sadržaj u pozadini. Tako pripremljen sadržaj koristi se dok se dokument ne promijeni. Nakon uređivanja NVDA čita novi sadržaj čim ponovno uključite modus pregleda ili pokrenete naredbu za čitanje svega.

Ako priprema potraje, čut ćete „Priprema dokumenta Writera.“ Pričekajte da NVDA potvrdi promjenu modusa ili ponovno učitavanje, odnosno da započne čitati. Ako prekinete pripremu, ponovite naredbu kada se vratite u dokument.

Upotrijebite tipku NVDA koju ste postavili u čitaču, primjerice tipku `Insert` na glavnoj tipkovnici ili `Insert` na brojčanom dijelu tipkovnice s isključenim Num Lockom. U modusu fokusa strelicama čitate tekst i razine naslova. U postavkama oblikovanja dokumenta u čitaču NVDA možete odabrati koje će atribute čitač izgovarati. Ako uključite izgovor brojeva stranica, čut ćete broj svake nove stranice.

Za uređivanje služe uobičajeni prečaci Writera. Dodatak najavljuje učinak prečaca `Ctrl+E`, `Ctrl+L`, `Ctrl+R` i `Ctrl+J` za poravnanje, `Ctrl+B`, `Ctrl+I`, `Ctrl+U` i `Ctrl+D` za oblikovanje znakova, `Ctrl+Shift+P` i `Ctrl+Shift+B` za eksponent i indeks te `Ctrl+0` do `Ctrl+5` za stilove odlomaka. Nakon podržanog prečaca za promjenu veličine fonta čut ćete novu veličinu. Ako u međuvremenu pritisnete drugu tipku, NVDA preskače zastarjelu najavu.

## Ostale aplikacije

| Aplikacija | Mogućnosti |
| --- | --- |
| Calc | `NVDA+razmaknica` uključuje ili isključuje pregled ćelija. Krećite se strelicama ili prečacem `Ctrl+Alt+strelice`. `NVDA+F7` prikazuje listove, grafikone, formule, bilješke i polja obrasca. `NVDA+Alt+C` čita bilješku ćelije. Dvaput pritisnite isti prečac da biste otvorili tekst bilješke. `NVDA+Shift+C` postavlja zaglavlja stupaca, a `NVDA+Shift+R` zaglavlja redaka za trenutačnu sesiju. Dvostrukim pritiskom uklanjate odgovarajuću oznaku zaglavlja. |
| Impress i Draw | `NVDA+razmaknica` otvara sadržaj slajda ili stranice za čitanje, a `Escape` vas vraća u dokument. `NVDA+F7` otvara popis slajdova ili stranica te njihovih objekata, ovisno o aplikaciji. Tijekom projekcije u Impressu strelicama prelazite sa slajda na slajd, a prečacem `Ctrl+Shift+S` prebacujete se između sadržaja slajda i bilježaka za izlagača. |
| Base | U podatkovnom prikazu tablice prečacem `NVDA+razmaknica` uključujete ili isključujete pregled mreže, s `Ctrl+Alt+strelice` prelazite iz ćelije u ćeliju, a s `NVDA+F7` otvarate trenutačni redak za čitanje. |
| Math | `NVDA+razmaknica` ili `NVDA+F7` otvara izvorni zapis trenutačne formule kao tekst. |

U uređivačima teksta svih šest aplikacija `Ctrl+A` najavljuje broj označenih znakova. U Writeru to radi u modusu fokusa i u modusu pregleda. Označeni tekst možete kopirati prečacem `Ctrl+C`. U mreži ćelija Calca prečac `Ctrl+A` označava ćelije prema uobičajenim pravilima proračunske tablice.

## Centar za pristupačnost LibreOfficea

U izborniku NVDA odaberite **Alati → libreoffice enchanced → Postavke pristupačnosti…**. Na kartici **Općenito** možete uključiti ili isključiti sva poboljšanja te odabrati hoće li se bilješke o izdanju automatski prikazivati. Na karticama Writer, Calc, Impress, Draw, Base i Math možete isključiti pojedini modul ili odabrati njegove značajke. Odaberite **U redu** i ponovno pokrenite NVDA kako bi se promjene primijenile.

Nakon ažuriranja i ponovnog pokretanja NVDA jednom otvara priložene bilješke za instaliranu verziju. Fokus je na tekstnom polju koje služi samo za čitanje. Tipkom Tab možete prijeći na gumbe **Kopiraj u međuspremnik** i **Zatvori**. Bilješke možete ponovno otvoriti pod **Ažuriranja → Prikaži bilješke za instaliranu verziju**.

## Ažuriranja, web-stranica i podrška

Pritisnite `NVDA+N` i odaberite **Alati → libreoffice enchanced**.

- U podizborniku **Ažuriranja** dostupne su naredbe **Provjeri sada…**, **Postavke ažuriranja…** i **Otvori najnovije izdanje na GitHubu**. Posljednja naredba otvara izdanje u pregledniku. Prema zadanim postavkama dodatak provjerava ažuriranja desetak sekundi nakon pokretanja NVDA i zatim svakih 60 minuta. Provjeru pri pokretanju možete postaviti zasebno. Razmak od `0` isključuje periodične provjere. Ručna provjera uvijek je dostupna. Windows reproducira zvuk upozorenja kada je ponuđeno ažuriranje ili ponovno pokretanje. Ako ručno pokrenete provjeru i već imate najnoviju verziju, čut ćete jedan ton i poruku „Nema dostupnih ažuriranja. Imate najnoviju verziju.“ Zvuk obavijesti oglasit će se i kada započne preuzimanje ili ako je postupak ažuriranja već u tijeku.
- Kada je dostupna nova verzija, NVDA će pročitati njezin broj i zatražiti potvrdu prije preuzimanja i instalacije. Nakon potvrde dodatak preuzima paket, provjerava njegovu veličinu i kontrolni zbroj SHA-256 te ga predaje čitaču NVDA. Nakon pripreme ažuriranja NVDA nudi ponovno pokretanje.
- **Web-stranica dodatka** otvara ovaj repozitorij. Ista je adresa navedena u podacima kojima se služi naredba za otvaranje web-stranice dodatka u Upravitelju dodataka čitača NVDA. **Korisnički priručnik** otvara pomoć priloženu uz dodatak.
- Pod **Podrška i kontakt** pronaći ćete PayPal, Revolut, web-stranicu autora i prijavu problema u repozitoriju. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Proszczokova web-stranica](https://proszczok.pl/) · [Prijavi problem](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## Kako dodatak radi

Naredbe UNO obrađuju se u pozadinskoj dretvi. Tako se pripremaju dokumenti Writera, čitaju ćelije u Calcu i Baseu, sadržaj prezentacija i crteža, popisi elemenata i izvorni zapisi formula. Kada LibreOffice ima vlastiti Python, dretva uspostavlja zasebnu vezu putem sučelja UNO s instancom LibreOfficea koja ima fokus.

- Aplikacijski modul proširuje ugrađenu podršku čitača NVDA za LibreOffice. Pri uobičajenom uređivanju upotrebljavaju se izvorni objekti IAccessible2 i tekstni kursor Writera. U modusu pregleda dodatak iz modela dokumenta UNO gradi raspone teksta, daje čitaču NVDA pristup strukturi dokumenta i premješta kursor za uređivanje na mjesto čitanja. [Priručnik za razvoj dodataka za NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [Modul za LibreOffice u čitaču NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- Čitanje dokumenta Writera i rad s kursorom putem sučelja UNO odvijaju se u pozadini. Tako dugotrajno čitanje strukture dokumenta ne blokira glavnu dretvu čitača NVDA. Gdje god UNO to dopušta, dodatak dohvaća svojstva u skupinama. Za pronalaženje kursora koristi indeks raspona teksta.
- UNO daje pristup strukturi dokumenta, numeriranju, stilovima, tablicama, hipervezama i modelima dokumenata ostalih aplikacija LibreOfficea. Ako LibreOffice ima vlastiti Python, dodatak se povezuje lokalnom imenovanom cijevi sustava Windows za trenutačnog korisnika. Ta veza podržava i prijenosna izdanja i odvojene profile. Ako nema priloženog Pythona, jedna registrirana instalacija može omogućiti pristup sučelju UNO putem COM-a. I taj se zahtjev izvršava u pozadini. Zahtjev prima ona instanca LibreOfficea čijem procesu pripada aktivni prozor. Prvo povezivanje putem imenovane cijevi može trajati nekoliko sekundi. [LibreOffice SDK](https://api.libreoffice.org/) · [Model dokumenta](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Kursor prikaza](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [Izvorni kod sučelja UNO](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [Registracija sučelja UNO za COM](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- Dodatak provjerava ažuriranja putem javne krajnje točke `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest`. Uzima u obzir stabilna izdanja, numerički uspoređuje brojeve verzija i uspoređuje kontrolni zbroj SHA-256 paketa s vrijednošću u metapodacima datoteke izdanja na GitHubu. U manifestu provjerava i identifikator dodatka te broj verzije. Instalacijski program čitača NVDA provjerava kompatibilnost s API-jem čitača. [Najnovije izdanje na GitHubu](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Datoteke izdanja](https://docs.github.com/en/rest/releases/assets)
- Sadržaj i oblikovanje dokumenata čitaju se lokalno. Pri provjeri i preuzimanju ažuriranja dodatak dohvaća metapodatke o izdanju i paket putem HTTPS-a. Postavke ažuriranja spremaju se u konfiguracijsku mapu čitača NVDA. Poveznice za podršku otvaraju se u zadanom pregledniku.

## Izrada paketa i razvoj

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.15.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

Za izradu paketa dovoljna je standardna biblioteka Pythona. Skripta izrađuje paket, datoteku s kontrolnim zbrojem SHA-256 i jezične kataloge na temelju datoteka `translations/*.json`. Integracija čitača NVDA s LibreOfficeom nalazi se u mapi `addon/appModules/libreofficeEnchanced`, a izbornik i provjera ažuriranja u mapi `addon/globalPlugins/libreofficeEnchanced`. Skripta `tools/make_fixtures.py` izrađuje primjere dokumenata za testiranje.

Za sljedeće stabilno izdanje povećajte broj verzije u datoteci `addon/manifest.ini`, izradite paket i objavite oznaku `v<version>` s datotekom točnog naziva `libreoffice-enchanced-<version>.nvda-addon`. Za ručna preuzimanja priložite datoteku s kontrolnim zbrojem SHA-256. Označite izdanje kao najnovije nakon provjere datoteke i vrijednosti SHA-256 u metapodacima na GitHubu.

Izvorni kod i paket dostupni su pod licencijom GNU GPL, verzijom 2 ili novijom (`GPL-2.0-or-later`). [Cijeli tekst licencije](LICENSE)
