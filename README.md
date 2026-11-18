# Centro

Un media center de salon pour Linux, extensible, piloté depuis le navigateur d'un smartphone.
Centro gère une médiathèque (films, séries, musique) en local ou sur un partage réseau SMB,
l'enrichit automatiquement (affiches, résumés, casting) et lit les médias avec libmpv.
L'interface « 10 pieds » est en Qt/QML. La télécommande est une page web servie par
Centro : on l'ouvre en scannant un QR code, sans rien installer.

Projet Epitech PGE3 (sujet « EpiKodi »), 2026-2027.

## Fonctionnalités

- **Lecture** : vidéo (MP4, MKV, WebM) et musique via libmpv, choix de la piste audio,
  sous-titres SRT, reprise là où on s'était arrêté, épisode suivant automatique.
- **Médiathèque** : dossiers locaux et partages SMB, scan incrémental, reconnaissance des noms
  de fichiers (`Serie.S01E02.mkv`, `1x02`, `Film (2008)`), enrichissement via TMDB et MusicBrainz,
  correction manuelle, cache hors connexion.
- **Interface de salon** : lisible à 3 mètres, entièrement navigable avec les flèches, Entrée et Retour.
- **Télécommande** : page web avec appairage par code, pavé directionnel, navigation dans la
  médiathèque, suivi de la lecture en temps réel.
- **Extensions** : paquets avec manifeste et permissions, exécutés dans un processus séparé,
  installables sans redémarrer.
- **Accessibilité** : compatible Orca, contrastes WCAG 2.2 AA, focus toujours visible.

| Jalon | Contenu | État |
| --- | --- | --- |
| Suivi 1 | Stack, moteur de lecture, ADR, dépôt, CI | 🟡 en cours |
| Suivi 2 | Médiathèque et lecture, paquet Linux | ⚪ prévu |
| Suivi 3 | Télécommande, appairage, extensions, charte graphique | ⚪ prévu |
| Suivi 4 | Deux extensions, audit d'accessibilité, documentation complète | ⚪ prévu |

## Prérequis

| | Linux (testé sur Ubuntu 24.04) |
| --- | --- |
| Python | 3.12 ou plus |
| [uv](https://docs.astral.sh/uv/) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| libmpv | `sudo apt install libmpv2` (Debian/Ubuntu), `sudo dnf install mpv-libs` (Fedora) |

uv installe les dépendances Python (PySide6, python-mpv…) aux versions verrouillées dans `uv.lock`.

## Installation

```sh
git clone <url-du-depot> centro
cd centro
uv sync
cp .env.example .env
uv run pre-commit install
```

- `uv sync` crée l'environnement virtuel `.venv/` et installe tout. Pas besoin de `pip` ni de `venv`.
- Si le lancement affiche `OSError: cannot load library 'libmpv.so'`, c'est que libmpv n'est pas installé.

## Lancement

```sh
uv run centro                       # interface de salon en plein écran
uv run centro --windowed            # en fenêtre, pour développer
uv run centro --play video.mp4      # lit directement un fichier (test du moteur de lecture)
```

Les commandes `uv run` se lancent depuis la racine du dépôt.

## Commandes

| Action | Touche |
| --- | --- |
| Se déplacer | Flèches |
| Valider | Entrée |
| Revenir | Échap |
| Lecture / pause | Espace |
| Avancer / reculer de 10 s | Droite / Gauche (pendant la lecture) |
| Volume | `9` / `0` |
| Quitter la lecture | `q` |

## Configuration

La configuration se fait dans `.env` (modèle documenté : `.env.example`). Le fichier `.env` n'est jamais commité.

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `CENTRO_DATA_DIR` | dossier de la base SQLite et du cache d'images | `~/.local/share/centro` |
| `CENTRO_DEMO_FILE` | média lu par la tuile « Reprendre » (démo du Suivi 1) | aucun |
| `TMDB_API_KEY` | clé de l'API TheMovieDB pour l'enrichissement | aucun (enrichissement désactivé) |

## Architecture

```txt
src/centro/
  core/         médiathèque : sources, scan, reconnaissance, enrichissement, base SQLite
  player/       lecture (encapsule libmpv)
  ui/           interface de salon (Python + QML)
  api/          API de contrôle HTTP / WebSocket et appairage
  remote/       télécommande web (HTML/CSS/JS servis par l'API)
  extensions/   chargement, permissions et isolation des extensions
tests/          tests pytest
docs/           documentation (utilisateur, technique, extensions, ADR)
```

La règle : `core` et `player` ne dépendent jamais de `ui` ni de `api`. L'interface et la
télécommande sont deux clients du même cœur. Les extensions n'accèdent au produit que par
l'API qui leur est exposée, dans les limites des permissions de leur manifeste.

Les choix techniques sont justifiés dans les [ADR](docs/adr/).

## Tests

```sh
uv run pytest               # tous les tests, avec la couverture
uv run ruff check .         # lint
uv run ruff format .        # formatage
```

Les tests n'ont besoin ni d'écran ni de libmpv : le moteur de lecture et les API externes
(TMDB, MusicBrainz) sont simulés. Ils passent sans connexion internet.

## Documentation

- [Documentation utilisateur](docs/utilisateur/) : installer, ajouter ses sources, utiliser la télécommande
- [Guide du développeur d'extensions](docs/extensions/) : API, manifeste, permissions, tutoriel
- [Documentation technique](docs/technique/) : architecture, modèle de données, API de contrôle, CI/CD
- [Décisions d'architecture (ADR)](docs/adr/)

## Contribuer

Chaque tâche est une issue du tableau GitHub Projects lié au dépôt.
Une branche par issue (`feat/12-scan-incremental`), des commits au format
[Conventional Commits](https://www.conventionalcommits.org/fr/) (`feat: ajoute le scan incrémental`)
et une pull request reliée à l'issue (`Closes #12`), relue par l'autre membre avant le merge.
La branche `main` est protégée. À chaque pull request, la CI (GitHub Actions) lance le lint,
les tests et le build : une PR dont la CI échoue ne peut pas être mergée.
Le détail est dans [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence et crédits

- Code sous licence [GPL-3.0](LICENSE).
- Médias de démonstration : œuvres libres (Blender Foundation, domaine public, Creative Commons),
  licences détaillées dans la médiathèque de démo.
- Ce produit utilise l'API TMDB mais n'est ni approuvé ni certifié par TMDB.

## Équipe

- **Romain Bourreau** (médiathèque et lecture) : <romain.bourreau@epitech.eu>
- **Alaric Fiou** (interface, télécommande et extensions) : <alaric.fiou@epitech.eu>