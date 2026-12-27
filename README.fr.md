# sims4-mousectl

Contrôlez sous Linux l'éclairage RGB, la sensibilité (CPI) et la fréquence de rapport de la
**souris SteelSeries « The Sims 4 Gaming Mouse »** (USB `1038:1386`) : outil en ligne de commande
`sims4-mousectl`, panneau graphique `sims4-mouse-panel` inspiré de l'écran « The Sims 4 Config »
de SteelSeries Engine 3.2.6, et icône de barre d'état résidente `sims4-mouse-tray`.
Ni Wine, ni logiciel constructeur, ni dépendance Python tierce.

**Langues :** [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · **Français** · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)

![Sims 4 Mouse Panel](docs/images/panel-main.png)

## Fonctionnalités

* **Panneau graphique `sims4-mouse-panel`** (ou `sims4-mousectl gui`) — interface web locale sur
  `127.0.0.1`, calquée sur la [page de configuration de la souris de SteelSeries Engine 3.2.6](https://techblog.steelseries.com/2014/07/28/new-in-3.2.6.html) :
  * colonne **CONFIGURATIONS** (profils : créer, basculer, supprimer ; enregistrés dans
    `~/.config/sims4-mousectl/panel.json`) ;
  * **ACTIONS** et schéma SVG original de la souris (**B1–B5** / **LED**, vues `TOP / LEFT`) ;
  * clic sur la LED → boîte **Lighting** : sélecteur de couleur (saturation/valeur + teinte), champs
    R/G/B et hexadécimal, 9 couleurs récentes, luminosité (basse/moyenne/haute, mise à l'échelle
    logicielle), effets **Steady** (fixe), **Color Shift** (5 préréglages : Aurora, Ember, Ocean,
    Spectrum, Custom) et **Off** ;
  * cadran **CPI** (400 / 800 / 1200 / 1600 — anneau, flèches ou touches directionnelles) et
    **POLLING RATE** (graphique en créneaux + curseur 3 positions : 125 / 250 / 500 Hz) ;
  * barre inférieure : **CONFIGS**, **LIVE PREVIEW ON/OFF** (modifications en attente), **RECONNECT**,
    **REVERT**, **SAVE** (écrit la couleur actuelle dans la mémoire flash de la souris ; REVERT revient
    au dernier état enregistré).
* **Icône de barre d'état `sims4-mouse-tray`** (GTK3 + Ayatana AppIndicator) : ouvrir le panneau,
  ligne d'état (`Connecté · firmware 1.50` / `Appareil hors ligne`), **Quick Lighting** (rouge / vert
  Sims / bleu fixes, préréglages Color Shift, LED éteinte), **Start on Login** (crée
  `~/.config/autostart/sims4-mouse-tray.desktop`), **Quit** (arrête le serveur et l'animation).
  Un second lancement réutilise l'instance en cours.
* **CLI `sims4-mousectl`** : `color`, `off`, `preset` (`aurora`/`ember`/`ocean`/`spectrum`), `shift`,
  `breathe`, `rainbow`, `save`, `info`, `list`, `gui` ; règle udev et `install.sh` inclus.
* **Multilingue** : l'interface et la barre d'état parlent English, 简体中文, 繁體中文 et 日本語
  (détection automatique du navigateur/système, menu de langue dans la barre de titre, `?lang=fr` ou
  `--lang fr` pour forcer). Les README existent en 9 langues (voir les liens ci-dessus).

> Le firmware de la souris ne gère que « couleur fixe » : toutes les animations sont donc diffusées par
> l'hôte à 10 images/s (comme SteelSeries Engine sous Windows) et s'arrêtent quand le panneau/CLI se
> termine (la LED garde la dernière couleur). Le remappage des boutons et les macros relèvent du pilote
> Windows et ne sont **pas implémentés** ici (sous Linux, utilisez `input-remapper` ou équivalent).

## Installation

Prérequis : Linux avec `hidraw` (toute distribution récente) et Python ≥ 3.10 (bibliothèque standard uniquement).

**Option 1 : paquet `.deb`** (depuis [GitHub Releases](https://github.com/purplepalmdash/sim4-mousectl/releases)) :

```sh
sudo apt install ./sims4-mousectl_1.4.0_all.deb
```

Le paquet installe `/usr/bin/sims4-mousectl`, `sims4-mouse-panel`, `sims4-mouse-tray`, le module Python
(`/usr/lib/sims4-mousectl`), la règle udev, deux entrées de menu (Sims 4 Mouse Panel / Sims 4 Mouse Tray),
l'icône et la documentation (`Recommends: python3-gi, gir1.2-ayatanaappindicator3-0.1` pour la barre d'état).
Désinstallation : `sudo apt remove sims4-mousectl`.

**Option 2 : depuis les sources**

```sh
git clone https://github.com/purplepalmdash/sim4-mousectl.git
cd sims4-mousectl
sudo ./install.sh            # règle udev + 3 lanceurs + 2 entrées de menu et icône
sims4-mousectl info
```

Utilisable aussi directement depuis le dépôt : `./bin/sims4-mousectl --help`, `./bin/sims4-mouse-panel`,
`./bin/sims4-mouse-tray`. Rebranchez la souris une fois si elle était déjà connectée. Désinstallation :
`sudo ./install.sh --uninstall`.

## Lancement

Après l'installation, deux entrées apparaissent dans le menu des applications (cherchez « Sims 4 »,
clic droit pour épingler au dock/à la barre des tâches) :

* **Sims 4 Mouse Panel** : ouvre le panneau dans le navigateur et garde une icône de barre d'état ;
* **Sims 4 Mouse Tray** : démarre uniquement l'icône de barre d'état.

```sh
sims4-mouse-panel                   # panneau dans le navigateur (--tray pour l'icône résidente)
sims4-mouse-tray                    # icône de barre d'état seule (langue du système)
sims4-mouse-panel --lang fr         # forcer la langue de l'interface
sims4-mousectl --help               # aide de la CLI
```

## Exemples en ligne de commande

```sh
sims4-mousectl color '#19ff00'           # vert Sims fixe
sims4-mousectl color red --save          # enregistre aussi dans la mémoire flash
sims4-mousectl preset spectrum           # pulsation arc-en-ciel (Ctrl-C pour arrêter)
sims4-mousectl shift red,orange,yellow --period 4 --repeat 3
sims4-mousectl breathe cyan --period 2.5 --duration 10
sims4-mousectl rainbow --period 8
sims4-mousectl off
sims4-mousectl info
```

Un accès en écriture au nœud hidraw de la souris est nécessaire. En cas de `permission denied`,
rebranchez la souris, exécutez `install.sh` (ou installez le .deb), ou lancez ponctuellement avec `sudo`.

## Documentation

* README : [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · **Français** · [Español](README.es.md) · [Português](README.pt.md) · [Русский](README.ru.md) · [العربية](README.ar.md)
* Notes d'implémentation : [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md)
* Référence technique (protocole, threads, sécurité HTTP, paquetage) : [docs/TECHNICAL.md](docs/TECHNICAL.md)
* Tests (106 tests unitaires, 42 contrôles UI, 11 contrôles matériels usbmon) : [docs/TESTING.md](docs/TESTING.md)
* Rétro-ingénierie du protocole : [docs/protocol.md](docs/protocol.md)
* Publication et paquetage : [docs/RELEASE.md](docs/RELEASE.md) · Journal : [CHANGELOG.md](CHANGELOG.md) · Avancement : [PROGRESS.md](PROGRESS.md) · Contribution : [CONTRIBUTING.md](CONTRIBUTING.md)

Vérifié sur matériel réel (firmware 1.50) : couleurs fixes, démonstration visuelle de 27 s validée par le
propriétaire, persistance de `--save` après rebranchement, flux Color Shift à 100 ms, trame `09 00` de
sauvegarde. Fréquence 125 Hz mesurée à 124,4 Hz (les CPI et 250/500 Hz restent dérivés du descripteur,
mesures indépendantes à venir). Interface en English / 简体中文 / 繁體中文 / 日本語 ; README en 9 langues.

## Limites

* Remappage des boutons et macros non implémentés (liste ACTIONS et zones B1–B5 : parité visuelle uniquement).
* Animations diffusées par l'hôte à 10 fps, arrêtées à la fermeture ; luminosité = mise à l'échelle RGB logicielle.
* La barre d'état requiert un StatusNotifierWatcher (extension AppIndicator de GNOME, KDE, etc.) ; si les
  bibliothèques GTK manquent, le panneau navigateur est utilisé automatiquement.
* Périphérique cible unique : `1038:1386`.

## Licence et avertissement

Projet communautaire non officiel, sans affiliation ni approbation de SteelSeries ou d'EA. « SteelSeries » et
« The Sims 4 » sont des marques de leurs propriétaires respectifs. Aucun binaire, firmware ou élément
graphique du constructeur n'est inclus ; le dessin de la souris et l'icône sont des SVG originaux.
Licence [MIT](LICENSE).

> AI生成