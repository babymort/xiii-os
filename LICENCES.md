# OS XIII — licences des composants

OS XIII est construit sur Debian 13 (trixie). Chaque paquet Debian garde sa propre licence, lisible dans
`/usr/share/doc/<paquet>/copyright` sur le système installé. Ce document liste ce que OS XIII ajoute par-dessus.

Application développée par Matthieu Lamotte.

## Code d'OS XIII
| Composant | Licence | Remarque |
|---|---|---|
| Applications XIII (`/usr/lib/xiii`, `/usr/local/bin/xiii-*`) | À choisir avant publication | Code de Matthieu Lamotte. Une licence libre (GPL-3.0 ou MIT) est conseillée pour une distribution. |
| Suite XIII hors ligne (`/usr/share/xiii/suite`) | À choisir avant publication | Copie du site public de la Suite XIII. |

## Polices
| Police | Licence | Usage |
|---|---|---|
| Space Grotesk (Florian Karsten) | SIL Open Font License 1.1 | Titres. Texte de licence : `/usr/share/fonts/truetype/xiii/SpaceGrotesk-OFL.txt` |
| IBM Plex Sans / Mono | SIL Open Font License 1.1 | Texte |
| Noto, DejaVu (paquets Debian) | OFL 1.1 / licence libre DejaVu | Repli, émojis |
| Selawik (Microsoft) | SIL Open Font License 1.1 | Thème « Façon Windows 11 » (remplaçant libre de Segoe UI, qui n'est pas redistribuable) |
| Inter (Rasmus Andersson) | SIL Open Font License 1.1 | Thème « Façon macOS » (San Francisco d'Apple n'est pas redistribuable) |

La police Astoria n'est plus utilisée (remplacée le 23/11/2026) : plus aucune question de droits sur les titres.

## Compétences de GUSTAVE
| Élément | Licence |
|---|---|
| Fiches en français (`/usr/share/xiii/competences/*.md`) | Matthieu Lamotte |
| 114 skills de référence (`depot.zip`) : obra/superpowers, DietrichGebert/ponytail, nextlevelbuilder/ui-ux-pro-max-skill, theclaymethod/unslop, hamen/material-3-skill, virgiliojr94/book-to-skill, morluto/rea | MIT |
| Boutique (`boutique.json.gz`) : nom, description courte, licence et adresse de 4 666 compétences publiques, aucun contenu. Chacune se télécharge chez son auteur quand la personne l'ajoute | Celle de chaque compétence, montrée avant l'ajout |
| gamedev-skills/awesome-gamedev-agent-skills, NVIDIA/SkillEvaluator | Apache-2.0 |
| D4Vinci/Scrapling | BSD-3-Clause |

Le texte de chaque licence est dans l'archive, à côté du skill. Seuls les textes sont repris, aucun script. Détail : `.claude/skills/SOURCES.md`.

## Icônes et images
| Élément | Licence |
|---|---|
| Icônes Tabler (Paweł Kuna) et Phosphor (Phosphor Icons) | MIT — bibliothèque d'Icônes XIII (`/usr/share/xiii/icones`), avec Lucide (ISC) |
| Icônes et curseurs Fluent, WhiteSur (vinceliuice) | GPL 3 — thèmes « Façon Windows 11 » et « Façon macOS ». Aucun logo, fond d'écran ni icône d'Apple ou de Microsoft : fonds dessinés par OS XIII, bouton Démarrer = icône générique à quatre carreaux |
| Icônes Lucide | ISC |
| Papirus (paquet Debian) | GPL-3.0 |
| Animations de démarrage adi1090x | GPL-3.0 |
| Logos XIII, fonds d'écran XIII | Matthieu Lamotte |

## Méthodes reprises d'autres projets dans GUSTAVE
Aucun fichier de ces projets n'est copié tel quel : la méthode est réécrite pour GUSTAVE, et son origine est dite ici et en tête du module.

| Projet | Licence | Ce qui en vient | Où |
|---|---|---|---|
| Hermes Agent, © 2025 Nous Research | MIT | La règle « on n'apprend que sur une preuve prise dans l'échange », ce qui ne compte pas comme une preuve, et deux signes : une correction, un échec suivi d'une réussite | `lecons.py` |
| claude-video (bradautomates) | MIT | Regarder une vidéo par des images réparties sur toute sa durée, avec ce qui s'y dit | `pieces.py` |

| T3 Code | MIT | Seize idées : IA gardées ouvertes, changements ligne par ligne, retour en arrière, copies, duel, déroulés, téléphone | `renfort.py`, `changements.py`, `copies.py`, `deroules.py`, `tunnel.py` |

Moteurs reconnus par `moteur_ici.py` quand la personne les a installés elle-même : Strata, Ollama, Jan (licences libres), Magnitude (Apache-2.0), LM Studio (fermé). GUSTAVE leur parle par leur adresse locale et n'en distribue aucun. Strata (MIT, Niko1221) peut s'installer depuis GUSTAVE : il lance alors l'installateur officiel de son auteur, après accord.

## Programmes téléchargés par GUSTAVE chez leur auteur
| Programme | Licence | Quand |
|---|---|---|
| llama.cpp | MIT | Au premier démarrage, sous Windows, Mac et Linux |
| Pocket TTS, français (Kyutai ; préparé pour sherpa-onnx par Duf-1), voix Estelle et Fabien | CC BY 4.0 ; voix CC0 | Si la personne télécharge la voix Pocket |
| KoboldCpp | AGPL-3.0 | Si la personne ajoute la création d'images. Programme à part, non modifié |
| python-build-standalone (Python 3.13) | PSF et licences de ses composants | Par l'installateur, sur Mac et Linux |

## Programmes libres ajoutés à l'OS
| Programme | Licence | Quand |
|---|---|---|
| Paperbat (TargetZero1) | MIT | Avec l'édition complète, depuis le dépôt de l'auteur, empreinte vérifiée |
| Applis pour Windows : Python, GTK et leurs bibliothèques (MSYS2) | PSF, LGPL 2.1 et licences de chaque paquet | Dans l'installateur, non modifiés, en bibliothèques séparées |
| Inter (Rasmus Andersson), avec ces mêmes applis | SIL Open Font License 1.1 | `windows/polices`, avec sa licence |
| Plugged (TriptoAfsin) | AGPL-3.0 | Seulement si la personne l'installe. Programme à part, non modifié. La page Branchements reprend l'idée, pas le code |

Récupérer une vidéo par son lien, au premier usage et seulement alors, chacun lancé comme un programme à part :

- yt-dlp (https://github.com/yt-dlp/yt-dlp), domaine public (Unlicense).
- ffmpeg 6.1.1, paquet ffmpeg-static (https://github.com/eugeneware/ffmpeg-static), GPL 3 ou suivante. Celui de ce PC est pris s'il existe.
- Deno (https://github.com/denoland/deno), licence MIT.

Boutique d'outils : chaque logiciel vient de son auteur, par winget, Flathub, Homebrew ou Debian. Sa licence est écrite sur sa fiche.

## Logiciels tiers non libres ou à conditions
| Logiciel | Conditions à respecter | État |
|---|---|---|
| NDI® (bibliothèque de NDI XIII, `/opt/ndi-xiii`) | SDK NDI gratuit, redistribution des binaires permise si l'EULA d'OS XIII reprend les conditions de l'EULA du SDK NDI ; mention « NDI® is a registered trademark of Vizrt NDI AB » dans l'« À propos » ; fichier `Processing.NDI.Lib.Licenses.txt` livré à côté des binaires. | Mention ajoutée dans Paramètres › Système › À propos. **À faire avant publication :** relire l'EULA du SDK fourni avec NDI XIII, l'ajouter à l'EULA d'OS XIII, vérifier la présence du fichier de licences. |
| Microcodes et firmwares non libres (paquets Debian `non-free-firmware`) | Redistribuables selon Debian | Inclus comme sur l'image officielle Debian. |
| Claude Desktop, Claude Code (édition complète) | Conditions d'Anthropic | Installés depuis les dépôts officiels d'Anthropic. |
| Tailscale, LocalSend, Parsec, Steam (à la demande) | Conditions de chaque éditeur | Téléchargés depuis les sources officielles. |

## Avant toute publication publique
1. Choisir la licence du code d'OS XIII et de la Suite XIII.
2. Relire l'EULA du SDK NDI et l'intégrer à l'EULA d'OS XIII.
3. Vérifier qu'aucun logo ou nom de marque tiers n'apparaît dans les captures du site de présentation.
