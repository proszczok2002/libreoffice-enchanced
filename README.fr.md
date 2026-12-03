# libreoffice enchanced

[English](README.md) · [Polski](README.pl.md) · [Deutsch](README.de.md) · [Hrvatski](README.hr.md) · [Français](README.fr.md) · [Русский](README.ru.md) · [Español](README.es.md)

[Télécharger la dernière version](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest) · [Historique des versions](CHANGELOG.md)

Cette extension NVDA permet de lire et de modifier des documents LibreOffice sous Windows. Dans Writer, elle ajoute un mode navigation comparable à celui du Web, un mode formulaire pour la saisie, l’annonce de la mise en forme et la lecture continue à partir du curseur d’édition. Elle prend aussi en charge Calc, Impress, Draw, Base et Math.

## Installation

La version 1.1.14 s’installe avec NVDA 2023.3 ou ultérieur. Les essais interactifs ont été réalisés avec NVDA 2026.3.1 et LibreOffice 26.8.3.1. L’extension prend en charge les installations MSI de LibreOffice et les distributions PortableApps dont l’environnement UNO intégré fonctionne.

Si vous utilisez déjà l’extension, choisissez **Outils → libreoffice enchanced → Mises à jour → Rechercher maintenant…** dans le menu de NVDA. Confirmez le téléchargement et redémarrez NVDA lorsqu’il vous le propose.

1. Téléchargez le paquet `.nvda-addon` depuis [la page des versions sur GitHub](https://github.com/proszczok2002/libreoffice-enchanced/releases/latest).
2. Dans NVDA, ouvrez **Outils → Add-on store → Installer depuis une source externe**, puis sélectionnez le paquet. Vous pouvez également ouvrir le fichier téléchargé dans Windows.
3. Redémarrez NVDA lorsqu’il vous le propose. Si une version antérieure de l’extension est installée, le nouveau paquet la met à jour.

L’extension utilise la langue d’affichage de Windows pour ses messages et ses boîtes de dialogue. Elle prend en charge l’anglais, le polonais, l’allemand, le croate, le français, le russe et l’espagnol. Pour toute autre langue, elle utilise l’anglais. Les annonces standard de NVDA et les boutons système suivent respectivement les paramètres linguistiques de NVDA ou de Windows.

### Visual C++ pour LibreOffice

Dans le menu Outils de NVDA, choisissez **libreoffice enchanced → Visual C++ pour LibreOffice**. Vérifiez l’installation enregistrée ou sélectionnez `LibreOfficePortable.exe` ou `soffice.exe`. Après le démarrage, l’extension vérifie l’installation enregistrée en arrière-plan. Si des bibliothèques manquent, elle indique leur nom et l’architecture du programme. Confirmez pour télécharger et ouvrir le programme d’installation officiel signé par Microsoft. [Redistribuable Microsoft Visual C++](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)

## Writer

| Commande | Action |
| --- | --- |
| `NVDA+Espace` | Bascule entre le mode formulaire et le mode navigation. Au retour en mode formulaire, le curseur d’édition rejoint la position de lecture. |
| `H` et `1` à `6` | En mode navigation, atteint le titre suivant ou le titre suivant du niveau indiqué. Ajoutez `Maj` pour revenir en arrière. |
| `K` ou `Tab`, puis `Entrée` | Atteint puis active un lien, y compris les liens vers la table des matières et ceux qui mènent de celle-ci aux sections. |
| `T`, puis `Ctrl+Alt+flèches` | Atteint un tableau puis permet d’en parcourir les cellules, y compris les cellules fusionnées. NVDA annonce le texte, la position de la cellule et les en-têtes disponibles. |
| `NVDA+F7` | Ouvre la liste des liens, titres, tableaux et commentaires. |
| `NVDA+F5` | Relit le document pour en actualiser le contenu en mode navigation. |
| `NVDA+flèche bas` en configuration ordinateur de bureau, `NVDA+A` en configuration ordinateur portable | Lit de la position courante à la fin. En mode formulaire, le curseur d’édition suit la lecture. |
| `NVDA+F` | Annonce la mise en forme à la position du curseur de revue. |

Lorsqu’un document enregistré sur un disque local reçoit le focus pour la première fois, l’extension prépare son contenu en arrière-plan. Elle le réutilise tant que le document reste inchangé. Après une modification, repassez en mode navigation ou lancez « Dire tout » pour lire le contenu à jour.

Si la préparation prend du temps, NVDA annonce « Préparation du document Writer. » Attendez l’annonce du mode, la confirmation de l’actualisation ou le début de la lecture. Si vous interrompez la préparation, répétez la commande à votre retour dans le document.

Utilisez la touche NVDA configurée dans vos paramètres, par exemple `Insertion` sur le clavier principal ou `Insertion` sur le pavé numérique avec le verrouillage numérique désactivé. En mode formulaire, les flèches lisent le texte et le niveau des titres. Les paramètres de mise en forme des documents de NVDA déterminent les attributs annoncés. Si l’annonce des pages est activée, NVDA indique le numéro de la nouvelle page à chaque changement.

Writer conserve ses raccourcis de modification habituels. L’extension annonce le résultat de `Ctrl+E`, `Ctrl+L`, `Ctrl+R` et `Ctrl+J` pour l’alignement, de `Ctrl+B`, `Ctrl+I`, `Ctrl+U` et `Ctrl+D` pour la mise en forme des caractères, de `Ctrl+Maj+P` et `Ctrl+Maj+B` pour l’exposant et l’indice, et de `Ctrl+0` à `Ctrl+5` pour les styles de paragraphe. Elle annonce également la nouvelle taille de police après un raccourci de taille pris en charge. Si vous appuyez entre-temps sur une autre touche, l’annonce devenue obsolète est annulée.

## Autres applications

| Application | Fonctions |
| --- | --- |
| Calc | `NVDA+Espace` active ou quitte la lecture des cellules. Déplacez-vous avec les flèches ou `Ctrl+Alt+flèches`. `NVDA+F7` liste les feuilles, diagrammes, formules, notes et champs de formulaire. `NVDA+Alt+C` lit la note d’une cellule. Appuyez deux fois pour ouvrir son texte. `NVDA+Maj+C` définit les en-têtes de colonnes et `NVDA+Maj+R` les en-têtes de lignes pour la session en cours. Appuyez deux fois pour effacer le réglage correspondant. |
| Impress et Draw | `NVDA+Espace` ouvre la diapositive ou la page en lecture. `Échap` revient au document. `NVDA+F7` ouvre la liste des diapositives, des pages ou des objets, selon l’application. Pendant un diaporama Impress, les flèches changent de diapositive et `Ctrl+Maj+S` bascule entre le contenu et les notes de présentation. |
| Base | Dans la vue des données d’une table, `NVDA+Espace` active ou quitte la lecture de la grille. `Ctrl+Alt+flèches` parcourt les cellules et `NVDA+F7` ouvre la ligne active en lecture. |
| Math | `NVDA+Espace` ou `NVDA+F7` ouvre le code source de la formule active sous forme de texte. |

Dans les éditeurs de texte des six applications, `Ctrl+A` annonce le nombre de caractères sélectionnés. Dans Writer, cela fonctionne en mode formulaire et en mode navigation. `Ctrl+C` copie la sélection. Dans la grille de Calc, `Ctrl+A` sélectionne les cellules selon les règles habituelles du tableur.

## Centre d’accessibilité

Dans le menu de NVDA, ouvrez **Outils → libreoffice enchanced → Paramètres d’accessibilité…**. L’onglet Général permet d’activer toutes les améliorations et de choisir si les nouveautés s’affichent automatiquement. Les onglets Writer, Calc, Impress, Draw, Base et Math permettent de désactiver le module d’une application ou d’en choisir les fonctions. Sélectionnez OK et redémarrez NVDA pour appliquer les changements.

Après une mise à jour, au redémarrage de NVDA, les notes de la version installée s’ouvrent automatiquement une fois. Le focus se place dans le champ de texte en lecture seule. Appuyez sur Tab pour atteindre les boutons Copier dans le presse-papiers et Fermer. Pour relire les notes, choisissez **Mises à jour → Afficher les notes de la version installée**.

## Mises à jour, site web et soutien

Appuyez sur `NVDA+N` et choisissez **Outils → libreoffice enchanced**.

- Le sous-menu **Mises à jour** propose **Rechercher maintenant…**, **Paramètres de mise à jour…** et **Ouvrir la dernière version sur GitHub**. Cette dernière commande ouvre la version dans votre navigateur. Par défaut, l’extension recherche les mises à jour environ 10 secondes après le démarrage de NVDA, puis toutes les 60 minutes. La vérification au démarrage se règle séparément. Un intervalle de `0` désactive les vérifications périodiques. Une vérification manuelle reste toujours possible. Le son d’avertissement de Windows accompagne les propositions de mise à jour et les demandes de redémarrage. Si une vérification manuelle ne trouve aucune mise à jour, un seul son accompagne le message « Aucune mise à jour disponible. Vous disposez de la dernière version. » Le son d’information signale aussi le début d’un téléchargement ou une opération déjà en cours.
- Si une nouvelle version est disponible, NVDA annonce son numéro et demande votre accord avant le téléchargement et l’installation. Après confirmation, l’extension télécharge le paquet, vérifie sa taille et sa somme SHA-256, puis le transmet à NVDA. Une fois l’installation préparée, NVDA propose de redémarrer.
- **Site web de l’extension** ouvre ce dépôt. Ses métadonnées contiennent la même adresse pour la commande qui ouvre le site de l’extension depuis l’Add-on store de NVDA. **Guide d’utilisation** ouvre l’aide fournie avec l’extension.
- **Soutien et contact** donne accès à PayPal, à Revolut, au site de l’auteur et au suivi des problèmes du dépôt. [PayPal](https://paypal.me/proszczok) · [Revolut](https://revolut.me/r_rosiejka) · [Site de Proszczok](https://proszczok.pl/) · [Signaler un problème](https://github.com/proszczok2002/libreoffice-enchanced/issues)

## Fonctionnement

Un fil d’exécution en arrière-plan traite les commandes UNO pour préparer les documents Writer, lire les grilles de Calc et Base, les présentations, les dessins, les listes d’éléments et le code des formules. Si LibreOffice inclut Python, ce fil utilise une connexion UNO privée vers l’instance qui a le focus.

- Le module applicatif étend la prise en charge de LibreOffice intégrée à NVDA. Les objets IAccessible2 natifs et le curseur d’édition de Writer gèrent l’édition courante. Le mode navigation construit des plages de texte à partir du modèle de document UNO, expose la structure du document à NVDA et retrouve la position correspondante du curseur d’édition. [Guide de développement de NVDA](https://api.nvaccess.org/releases/2026.2/documentation/developerGuide.html#packaging-code-as-nvda-add-ons) · [Module LibreOffice de NVDA](https://github.com/nvaccess/nvda/blob/master/source/appModules/soffice.py)
- L’analyse du document Writer et les opérations sur le curseur via UNO s’exécutent en arrière-plan. Une longue analyse laisse ainsi le fil principal de NVDA disponible. L’extension récupère les propriétés par groupes lorsque UNO le permet et localise le curseur grâce à un index des plages de texte.
- UNO fournit la structure du document, la numérotation, les styles, les tableaux, les hyperliens et les modèles des autres applications LibreOffice. Si LibreOffice inclut Python, l’extension se connecte au moyen d’un tube nommé local de Windows propre à l’utilisateur courant. Cette connexion fonctionne aussi avec les versions portables et les profils distincts. Si Python n’est pas fourni, une installation unique enregistrée dans Windows peut exposer UNO via COM. Cette requête s’exécute également en arrière-plan. Le processus propriétaire de la fenêtre active détermine l’instance de LibreOffice à laquelle la requête est destinée. La première connexion au tube peut prendre quelques secondes. [SDK de LibreOffice](https://api.libreoffice.org/) · [Modèle de document](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextDocument.html) · [Curseur de vue](https://api.libreoffice.org/docs/idl/ref/interfacecom_1_1sun_1_1star_1_1text_1_1XTextViewCursor.html) · [Code source de l’interface UNO de LibreOffice](https://github.com/LibreOffice/core/blob/master/offapi/com/sun/star/text/XTextDocument.idl) · [Enregistrement UNO auprès de COM](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1bridge_1_1OleApplicationRegistration.html)
- Le module de mise à jour interroge le point d’accès public `GET /repos/proszczok2002/libreoffice-enchanced/releases/latest`. Il utilise les versions stables, compare numériquement les numéros de version et vérifie le paquet à l’aide de la somme SHA-256 que GitHub fournit dans les métadonnées du fichier publié. Il vérifie aussi l’identifiant de l’extension et sa version dans le manifeste. Le programme d’installation de NVDA contrôle la compatibilité avec son API. [Dernière version sur GitHub](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [Fichiers des versions](https://docs.github.com/en/rest/releases/assets)
- L’extension lit le contenu des documents et la mise en forme localement. Le module de mise à jour envoie des requêtes HTTPS pour obtenir les métadonnées de la version et le paquet. Les paramètres de mise à jour sont enregistrés dans le dossier de configuration de NVDA. Les liens de soutien ouvrent la page choisie dans le navigateur par défaut.

## Construction et développement

```powershell
python -X utf8 -B tools/build.py
python -X utf8 -B tools/check_localization.py dist/libreoffice-enchanced-1.1.14.nvda-addon
python -X utf8 -B -m unittest discover -s tests
```

La construction utilise la bibliothèque standard de Python. Elle génère le paquet, le fichier de somme SHA-256 et les catalogues linguistiques à partir de `translations/*.json`. Le dossier `addon/appModules/libreofficeEnchanced` contient l’intégration de LibreOffice dans NVDA. Le dossier `addon/globalPlugins/libreofficeEnchanced` contient le menu et le module de mise à jour. Le script `tools/make_fixtures.py` crée les documents de test.

Pour publier la prochaine version stable, augmentez le numéro dans `addon/manifest.ini`, construisez le paquet et publiez l’étiquette `v<version>` en joignant le fichier nommé exactement `libreoffice-enchanced-<version>.nvda-addon`. Joignez le fichier de somme SHA-256 pour les téléchargements manuels. Après avoir vérifié le paquet et la somme SHA-256 dans les métadonnées de GitHub, marquez cette version comme la plus récente.

Le code source et le paquet sont distribués sous la licence GNU GPL version 2 ou ultérieure (`GPL-2.0-or-later`). [Texte intégral de la licence](LICENSE)
