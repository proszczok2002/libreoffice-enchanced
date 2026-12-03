# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Download the latest release](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Release notes](CHANGELOG.md)

An NVDA add-on for reading and editing in LibreOffice on Windows. Writer gains web-style browse mode, focus mode for editing, formatting announcements and continuous reading from the caret. The add-on also supports Calc, Impress, Draw, Base and Math.

## Installation

Version 1.1.14 can be installed on NVDA 2023.3 or later. Interactive tests used NVDA 2026.3.1 with LibreOffice 26.8.3.1. The add-on supports LibreOffice MSI installations and PortableApps distributions with working bundled UNO support.

If the add-on is already installed, open **NVDA Tools → libreoffice enchanced → Updates → Check now…**. Confirm the download and restart NVDA when prompted.

1. Download the `.nvda-addon` package from [GitHub Releases](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest).
2. In NVDA, open **Tools → Add-on store → Install from external source** and select the package. You can also open the downloaded file in Windows.
3. Restart NVDA when prompted. The new package upgrades an earlier installation of the add-on.

The add-on uses the Windows display language. It supports English, Polish, German, Croatian, French, Russian and Spanish, with English for any other language. Restart NVDA after updating to load the appropriate language in the menus, guide and release notes. Standard NVDA announcements and system buttons use the language settings of NVDA or Windows.

### Visual C++ for LibreOffice

Open NVDA Tools, libreoffice enchanced and the Visual C++ for LibreOffice submenu. Check the registered installation or select `LibreOfficePortable.exe` or `soffice.exe`. The add-on checks the registered installation in the background after startup. If required libraries are missing, it reports their names and the program's architecture. Confirm to download and open the official Microsoft-signed installer. [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Command | Action |
| --- | --- |
| `NVDA+Space` | Switches between focus and browse modes. Returning to focus moves the edit caret to the reading position. |
| `H` and `1`–`6` | In browse mode, jump to a heading or to a specified heading level. Add `Shift` to go backwards. |
| `K` or `Tab`, then `Enter` | Finds and activates a link, including links to the table of contents and from the contents to sections. |
| `T`, then `Ctrl+Alt+Arrow keys` | Finds a table and moves between cells, including merged cells. NVDA reports text, cell position and available headers. |
| `NVDA+F7` | Opens the list of links, headings, tables and comments. |
| `NVDA+F5` | Forces a fresh read of the document in browse mode. |
| `NVDA+Down Arrow` with desktop layout, `NVDA+A` with laptop layout | Reads from the current position to the end. In focus mode, the edit caret follows the reading position. |
| `NVDA+F` | Reports formatting at the review cursor. |

When a saved document from a local drive first receives focus, the add-on prepares its contents in the background. It reuses the prepared contents as long as the document is unchanged. After editing, opening browse mode again or starting Say All reads the current contents.

For a longer scan, NVDA says “Preparing the Writer document.” Wait for the mode or refresh confirmation, or for reading to start. If you interrupt preparation, repeat the command when you return to the document.

Use the NVDA modifier configured in NVDA, such as regular `Insert` or numpad `Insert` with Num Lock off. In focus mode, arrows read the current text and heading levels. NVDA's document formatting settings control formatting announcements. When page reporting is enabled, the page number is spoken as it changes.

Writer handles the usual editing gestures. The add-on reports the result of `Ctrl+E`, `Ctrl+L`, `Ctrl+R` and `Ctrl+J` for alignment, `Ctrl+B`, `Ctrl+I`, `Ctrl+U` and `Ctrl+D` for character formatting, `Ctrl+Shift+P` and `Ctrl+Shift+B` for superscript and subscript, and `Ctrl+0`–`Ctrl+5` for paragraph styles. It also reads the new font size after a supported font-size gesture. A subsequent key press suppresses an outdated announcement.

## Other applications

| Application | Features |
| --- | --- |
| Calc | `NVDA+Space` enters or leaves cell review. Use arrows or `Ctrl+Alt+Arrow keys`. `NVDA+F7` lists sheets, charts, formulas, notes and form fields. `NVDA+Alt+C` reads a cell note. Press twice to open its text. `NVDA+Shift+C` and `NVDA+Shift+R` set column and row headers for the session. Press twice to clear the corresponding header. |
| Impress and Draw | `NVDA+Space` opens slide or page contents for reading, and `Escape` returns to the document. `NVDA+F7` opens an elements list for slides, pages and objects where applicable. During an Impress slide show, arrow keys move between slides and `Ctrl+Shift+S` switches between content and speaker notes. |
| Base | In a table data view, `NVDA+Space` toggles grid review, `Ctrl+Alt+Arrow keys` move through cells and `NVDA+F7` opens the current row for reading. |
| Math | `NVDA+Space` or `NVDA+F7` opens the source of the current formula as text. |

In the text editors of all six applications, `Ctrl+A` reports the selected character count. In Writer it works in focus and browse mode. Use `Ctrl+C` to copy the selection. In the Calc grid, `Ctrl+A` selects cells according to the spreadsheet's usual rules.

## Accessibility Center

Open **NVDA > Tools > libreoffice enchanced > Accessibility settings…**. The General tab controls all enhancements and automatic release notes. The Writer, Calc, Impress, Draw, Base and Math tabs let you disable individual application modules and choose the features you use. Choose OK and restart NVDA to apply the changes.

After an update and restart, NVDA opens the bundled release notes for the installed version once. Focus starts in the read-only text field. Press Tab to reach the Copy to clipboard and Close buttons. Read the notes again under **Updates > Show notes for the installed version**.

## Updates, website and support

Press `NVDA+N` and open **Tools → libreoffice enchanced**.

- **Updates** offers **Check now…**, **Update settings…** and **Open latest release on GitHub**. That command opens the release in your browser. By default, the add-on checks about 10 seconds after NVDA starts and every 60 minutes. The startup option is separate. An interval of `0` disables periodic checks. A manual check is always available. The Windows warning sound accompanies the update offer and restart messages. A manual check with no update plays one sound with the message “No updates available. You have the latest version.”. The information sound also accompanies a download starting or a message about an operation already running.
- When a new version is available, NVDA reports the version and asks before downloading and installing. After confirmation, the add-on downloads the package, checks its size and SHA-256, and hands it to NVDA. NVDA offers to restart after staging the update.
- **Add-on website** opens this repository. The same URL is in the metadata used by **Open add-on website** in the NVDA Add-on Store. **User guide** opens the bundled help.
- **Support and contact** offers PayPal, Revolut, the author website and the repository issue tracker. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Proszczok's website](https://proszczok.pl/) · [Report an issue](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## How it works

UNO commands are processed on a worker thread. This covers Writer document preparation, Calc and Base grids, presentation and drawing content, element lists, and formula source. When bundled Python is available, the worker uses a private UNO connection to the focused LibreOffice instance.

- The application module extends NVDA's built-in LibreOffice support. Native IAccessible2 objects and Writer's physical caret handle normal editing. Browse mode builds text ranges from the UNO document model, exposes document structure to NVDA and maps the reading position back to the edit caret. [NVDA Developer Guide](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [LibreOffice module in NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- Writer’s UNO document scan and UNO caret operations run in the background. This keeps a long scan off NVDA’s main thread. The add-on fetches properties in groups where UNO supports it and uses a range index to locate the caret.
- UNO supplies document structure, numbering, styles, tables, hyperlinks and the models of the other LibreOffice applications. The add-on connects through a local Windows pipe for the current user when LibreOffice includes its bundled Python. This connection also supports portable builds and separate profiles. When bundled Python is unavailable, a single registered installation can expose UNO through COM. That request also runs in the background. The process owning the active window determines which LibreOffice instance receives the request. Establishing the first pipe connection can take a few seconds. [LibreOffice SDK](https://api.libreoffice.org/) · [Document model](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [View cursor](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [LibreOffice UNO interface source](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [UNO COM registration](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- The updater requests the public `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest` endpoint. It uses stable releases, compares versions numerically and checks the package against the SHA-256 in GitHub's release asset metadata. It also verifies the add-on ID and release version in the manifest. NVDA's installer checks NVDA API compatibility. [GitHub Latest Release](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Release assets](https://docs.github.com/en/rest/releases/assets)
- Document contents and formatting are read locally. The updater makes HTTPS requests for release metadata and the package. Update settings are stored in the NVDA configuration directory. Support links open the selected page in the default browser.

## Building and development

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.14.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

The build uses the Python standard library. It creates the package, SHA-256 file and language catalogs from `translations/*.json`. `addon/appModules/libreofficeEnchanced` contains the NVDA integration with LibreOffice. `addon/globalPlugins/libreofficeEnchanced` contains the menu and updater. `tools/make_fixtures.py` creates sample documents for testing.

For the next stable release, bump the version in `addon/manifest.ini`, build the package and publish tag `v<version>` with the exact asset `libreoffice-enchanced-<version>.nvda-addon`. Attach the SHA-256 file for manual downloads. Mark the release as latest after checking the asset and GitHub's SHA-256 metadata.

The source code and package are licensed under GNU GPL version 2 or later (`GPL-2.0-or-later`). [Full license text](LICENSE)
