# Centro

Centro est un media center pour Linux. Il range vos films, séries et musiques, récupère
automatiquement leurs affiches et résumés, et les lit sur la télé. On le pilote depuis son
téléphone, sans application à installer : il suffit de scanner un QR code.

Projet Epitech PGE3, 2026-2027.

## Fonctionnalités

- **Médiathèque** : vos médias sur l'ordinateur ou sur le réseau, reconnus et classés automatiquement.
- **Lecture** : vidéos et musique, sous-titres, reprise là où vous vous étiez arrêté.
- **Interface télé** : lisible de loin, utilisable uniquement avec les flèches du clavier.
- **Télécommande** : votre téléphone sert de télécommande.
- **Extensions** : ajoutez des fonctionnalités sans toucher au code.
- **Accessibilité** : compatible avec les lecteurs d'écran, contrastes adaptés.

## Prérequis

- Linux
- Python 3.12 ou plus
- [uv](https://docs.astral.sh/uv/) : `curl -LsSf https://astral.sh/uv/install.sh | sh`
- mpv : `sudo apt install libmpv2`

## Installation

```sh
git clone <url-du-depot> centro
cd centro
uv sync
cp .env.example .env
```

## Lancement

```sh
uv run centro               # plein écran
uv run centro --windowed    # en fenêtre
```

Flèches pour se déplacer, Entrée pour valider, Échap pour revenir.

## Tests

```sh
uv run pytest
```

## Documentation

- [Documentation utilisateur](docs/utilisateur/)
- [Créer une extension](docs/extensions/)
- [Documentation technique](docs/technique/)
- [Nos choix techniques (ADR)](docs/adr/)

## Contribuer

Une issue par tâche, une branche par issue, et une pull request relue par l'autre membre
avant d'être fusionnée. Le détail est dans [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

Code sous licence [GPL-3.0](LICENSE). Les médias de démonstration sont libres de droits.

## Équipe

- **Romain Bourreau** (médiathèque et lecture) : <romain.bourreau@epitech.eu>
- **Alaric Fiou** (interface, télécommande et extensions) : <alaric.fiou@epitech.eu>