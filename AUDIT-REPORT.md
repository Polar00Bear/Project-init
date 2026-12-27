# Audit technique — Project-Init V1 (rapport historique)

> **Note (décembre 2026)** : ce rapport est un instantané du 19/08/2026, conservé
> pour mémoire. Les 4 bugs corrigés depuis (#1 `--templates-dir` fullstack,
> #2 nettoyage en cas d'échec, #3 validation des métadonnées, #4 script `npm test`
> sans dossier `tests/`) ont été résolus et couverts par des tests de
> non-régression. La liste de code mort ci-dessous reste d'actualité (voir P3).

Date : 19/08/2026 · Environnement : Linux, Python 3.14.7 (unique interpréteur disponible)
Périmètre : `/data/hs/Documents/HS-Project/Gen-app` — 11 modules Python (~1100 lignes), 7 templates, 105 tests.

---

## Executive Summary

Project-Init V1 est **fonctionnel et bien structuré** : les 105 tests passent, ruff est propre, le packaging wheel/sdist est valide, les 7 templates génèrent des projets **réellement exécutables** (Express testé au serveur HTTP, FastAPI testé via pytest, Spring compilé, React buildé, fullstack Express+React validé de bout en bout avec proxy Vite opérationnel). La sécurité est sérieuse : aucun `shell=True`, aucune injection possible via le nom de projet, path traversal bloqué, symlinks résolus proprement.

Cependant l'audit révèle **5 bugs réels** (dont 2 bloquants pour des cas d'usage annoncés par la spec) et un volume notable de **code mort** (10 symboles définis et jamais utilisés). Le plus grave : `--templates-dir` **ne fonctionne pas avec les templates fullstack externes** (le flag est ignoré dans le chemin de génération), ce qui casse la fonctionnalité d'extensibilité sans code pour la moitié des catégories. Le second bug impactant : un échec en cours de génération **laisse un dossier partiel sur disque** sans message explicite.

Note globale : **7.4/10** — solide, testé, sécurisé ; à consolider sur la robustesse des chemins d'erreur et l'hygiène du code mort.

---

## Architecture (score : 8/10)

- Séparation claire : `cli/` (typer + questionary) → `core/` (registry, engine, generator) → `models/` (dataclasses) → `services/` (subprocess, filesystem, git) → `utils/` (validation, paths).
- **Tout subprocess est centralisé** dans `command_runner.py` (seul fichier avec `subprocess.*`), en listes d'arguments, `check=False` explicite, outils résolus via `shutil.which` avant exécution. Aucun `shell=True`, aucun `os.system`.
- Modules de taille saine (130–272 lignes), aucun import circulaire.
- Points faibles :
  - `Generator.__init__` accepte `verbose` mais ne l'utilise jamais ; `CommandRunner.verbose` est dupliqué dans la pile.
  - La logique de résolution du dossier de templates est dupliquée/mal appliquée : `get_templates_dir(override)` existe, mais `cli/app.py:_generate()` reconstruit un `Registry(get_templates_dir(None))`, **ignorant le flag `--templates-dir`** → les templates fullstack externes échouent (bug #1).
  - `CATEGORY_LABELS` dupliqué entre `cli/app.py` et `cli/menu.py`.

## Code quality (score : 6.5/10)

- Typage cohérent (`from __future__ import annotations`, `Path | None`, `list[str]`), docstrings présentes, style uniforme, ruff clean.
- **Dead code confirmé** (chaque symbole n'a qu'une référence = sa définition) :
  - `Filesystem.create_dir`, `Filesystem.copy_template`, `Filesystem.ensure_executable`
  - `CommandRunner.run_async`, `CommandResult.duration_ms` (champ jamais rempli)
  - `GitService.available`
  - `GenerationOptions.as_dict`, `GenerationOptions.merge`
  - `Template.needs_component_lookup`
  - `TemplateEngine.BUILTIN_VARIABLES`
  - `Generator.DEFAULT_GITIGNORE` → **conséquence : le fallback `.gitignore` prévu n'est JAMAIS écrit** (dépendance non documentée : les 7 templates fournissent leur propre `.gitignore`).
- `import os` local dans `CommandRunner.run` (style), `menu.py` refait la validation du nom déjà faite par `prompts.py` avec une règle partielle (regex seule) — incohérent : le prompt accepte `x` (1 caractère) puis échoue après toutes les questions.
- Pas de logging structuré (prints rich) — acceptable pour un CLI mais limite le diagnostic.

## Registry (score : 7/10)

- Découverte `templates/<category>/<name>/template.yaml`, skip des invalides avec raison stockée, `get()` avec erreur informative, cache par instance.
- **Extensibilité zero-code-change : PROUVÉE par test réel** — un template `backend/django/` créé dans /tmp est découvert et chargeable sans toucher au code Python.
- Problèmes :
  - **Validation métadonnées quasi inexistante** : `requires: "npm"` (string) devient silencieusement `('n','p','m')`, `install: ["npm","install"]` devient `(('n','p','m'),('i','n','s','t','a','l','l'))` (bug #3) — aucune erreur au chargement, erreur cryptique « Missing required tools: n, p, m » à la génération.
  - Noms dupliqués entre catégories : le dernier gagne silencieusement (`index[name] = template`).
  - Découverte limitée à 2 niveaux (`<category>/<name>`) — un template à plat ou plus profond est invisible (cohérent avec la doc, mais à documenter).

## Template Engine (score : 8.5/10)

- Probes réels exécutés : JSX `{ count }`, `` `${}` ``, `$HOME`, `{{ user.name }}`, f-strings Python, `"{}"` Java, CSS, regex — **tout survit au rendu** (seule la forme exacte `{{ ident }}` est substituée). JSON/YAML/`.env` sont templés correctement. Noms de fichiers dynamiques (`{{ project_name }}.js`), dotfiles et permissions (0o751) préservés.
- Variable inconnue → `TemplateContextError` explicite. Binaire détecté via NUL byte (copie verbatim).
- Risques de conception à documenter : un fichier Vue utilisant `{{ author }}` en interpolation légitime serait substitué (par design, atténué par `no_render`/échappement) ; les auteurs de templates sont « trustés » (un dossier `..` codé en dur dans un template sortirait de la cible).
- `BUILTIN_VARIABLES` : constante morte.

## Generator (score : 6/10)

- Flux complet : validation → rendu → options (git, .env, README, tests, docker, install) → résultats. Fullstack via `components` résolus dans le registry (backend/ + frontend/).
- **Bug #2 confirmé** : sur `GenerationError` (variable inconnue), le dossier cible **partiel reste sur disque** (`halfdone/a.txt`) — aucun cleanup, pas de message « partiellement créé ».
- `_apply_env_file` : pour les fullstack, seul le `.env.example` racine est copié — les `.env.example` des composants backend/frontend sont ignorés (incohérence avec l'option annoncée).
- `_install_dependencies` appelle `self.registry.get(name)` **deux fois** par composant.
- `MissingToolError` (outil absent) n'est pas dans le tuple `except (OSError, ValidationError, TemplateRenderError)` → il remonte jusqu'au dernier `except Exception` de la CLI (message moins précis que prévu).
- `generate()` ne valide pas `config.destination` (seul le nom l'est) — le CLI le fait, mais l'API publique ne protège pas l'usage programmatique.
- `--force` = suppression + régénération : fonctionne (testé), mais destruction explicite sans demande de confirmation dans ce mode.

## CLI / UX (score : 7.5/10)

- `--version` 0.1.0, `--help`, `--list` (tableau rich) : exit 0. Génération non interactive OK. stdin fermé → **exit 1 propre sans traceback** (« Input is not a terminal »).
- Erreurs utilisateur toujours propres (banner + ✖ message, exit 1) : nom invalide, `..`, réservé `con`, destination fichier, template inconnu, conflit sans `--force`.
- Défauts :
  - **Bug #1** : `--templates-dir` + fullstack → « Template 'mybe' was not found » (exit 1) : la customisation externe, fonctionnalité centrale de la spec, est cassée pour les fullstack.
  - `--type` ne pré-sélectionne pas la catégorie en mode interactif.
  - Prompt nom : accepte 1 caractère, échec après tout le wizard.
  - `_generate()` sans TTY : le message « Warning: Input is not a terminal » s'affiche même quand tous les arguments sont fournis (utile mais bavard).

## Security (score : 9/10)

- **Injection : impossible** — aucune exécution par shell, le nom de projet ne peut pas atteindre une ligne de commande (tests grep + revue).
- **Path traversal bloqué** : `../evil`, `..`, `con` → erreurs propres. `safe_project_path` (resolve + is_relative_to) est une défense en profondeur correcte.
- **Symlink destination** : résolu puis contenu dans le répertoire réel (pas d'escape).
- Destination fichier, overwrite sans `--force`, conflit : erreurs propres.
- Résidus mineurs : `os.access(W_OK)` peut être trompé par des ACL/exécution root (validation de surface), mais l'échec ultérieur est propre.

## Packaging (score : 9/10)

- `pip install build` → **wheel + sdist OK** (`project_init-0.1.0-py3-none-any.whl`), venv vierge : install OK, `project-init --version/--list` OK, génération OK.
- **13 dotfiles embarqués** (`.env.example`, `.gitignore`, Dockerfile, docker-compose.yml) — package-data `templates/**/*` + `templates/**/.*` fonctionne.
- Entry point `project-init` fonctionnel. `python -m project_init` également.
- `requires-python = ">=3.12"` ; scan statique : API 3.10+ uniquement → compatible 3.12, **mais non testé sur 3.12/3.13** (indisponibles dans l'environnement). À tester en CI.

## Templates (score : 7.5/10)

- Métadonnées des 7 templates cohérentes (requires/install/env_file/components/descriptions).
- **Bug #4 confirmé** : express-mvc + `--no-tests` → le dossier `tests/` est supprimé mais `"test": "node --test tests/"` reste dans package.json → `npm test` casse (« Could not find .../tests »). Même risque pour tout template dont les scripts référencent un répertoire supprimé.
- `install` fastapi-layered : `pip install -r requirements.txt` **sans venv** (installe dans l'environnement global) — à documenter ou créer un venv.
- springboot : `install` = `mvn dependency:resolve` (warm cache) — cohérent.
- vanilla : `requires: []`, pas d'install — cohérent.

## Tests (score : 8/10)

- **105 tests, 0 échec** ; ruff clean. Couverture des modules cœur (registry, engine, generator, validation, filesystem, command_runner, cli).
- Manques : pas de test pour `--templates-dir` + fullstack (le bug #1 a traversé la suite), pas de test de cleanup après échec (bug #2), pas de test de validation métadonnées malformées (bug #3), pas de test du mode interactif (questionary non mocké), pas de tests d'intégration npm/mvn/pip en CI.

## End-to-End (score : 8.5/10) — tous exécutés réellement dans /tmp

| Template | Résultat |
|---|---|
| express-mvc | npm install OK ; `npm test` 1 pass/0 fail ; serveur up ; `GET /api/health` → **200** `{"status":"ok",...}` |
| fastapi-layered | venv + pip install OK ; `pytest` **2 passed** |
| springboot-layered | `mvn dependency:resolve` OK ; `mvn compile` OK |
| react | `npm install` + `npm run build` ✓ (dist généré) |
| vanilla | structure correcte (index.html, src, README, .gitignore) |
| express-react (fullstack) | backend 1 pass/0 fail ; `:3000/api/health` 200 ; **via proxy Vite `:5173/api/health` 200** ; SPA `:5173/` 200 |
| fastapi-react (fullstack) | génération correcte (backend/ + frontend/) |

## Bugs found (confirmés par repro)

1. **`--templates-dir` ignoré pour la génération fullstack** — `cli/app.py:_generate()` reconstruit `Registry(get_templates_dir(None))` ; les composants custom sont cherchés dans le registry embarqué → « Template 'mybe' was not found ». Repro : `/tmp/opencode/audit/custom-tpl` + `custom.log`.
2. **Aucun cleanup sur échec de génération** — variable inconnue → `GenerationError` mais dossier cible partiel laissé sur disque. Repro : `/tmp/opencode/audit/partial-tpl` (`partial-out/halfdone/a.txt`).
3. **Métadonnées malformées parsées sans erreur** — `requires: "npm"` → `('n','p','m')` ; `install: ["npm","install"]` → `(('n','p','m'),('i','n','s','t','a','l','l'))`. Repro : `badmeta`.
4. **`--no-tests` casse `npm test` (express-mvc)** — `tests/` supprimé, script `node --test tests/` conservé → erreur. Repro : `e2e-express/express-app`.
5. Mineurs (statique) : `--type` sans effet interactif ; prompt nom accepte 1 caractère ; fullstack ne copie que le `.env.example` racine ; `MissingToolError` remonte en erreur générique ; double `registry.get()` dans `_install_dependencies` ; `verbose` de Generator inutilisé.

## Risks

- **Extensibilité annoncée incomplète** : tout utilisateur d'un fullstack custom via `--templates-dir`/`PROJECT_INIT_TEMPLATES_DIR` est bloqué (bug #1) — feature « différentiator » de la spec.
- Échec partiel silencieux : un utilisateur peut croire la génération réussie (le CLI affiche une erreur, mais un répertoire orphelin reste, pouvant contenir des fichiers sensibles types `.env`).
- Erreurs cryptiques pour métadonnées invalides → adoption des templates custom freinée.
- Templates « scripts cassés » sous `--no-tests` : dégradation non détectée par les tests unitaires.
- Compat Python 3.12 non vérifiée en pratique (3.14 uniquement) ; dépendances de la spec (typer/rich/questionary) à éprouver sur 3.12.
- `--force` supprime sans confirmation : risque d'écrasement involontaire (atténué par l'exigence d'un flag explicite).

## Recommended fixes (non appliqués — audit read-only)

1. `cli/app.py:_generate()` : passer `templates_dir` au `Registry` (une seule source de vérité) + test CLI avec fullstack custom.
2. `Generator.generate()` : `try/except` autour du rendu avec `shutil.rmtree` du dossier cible en cas d'échec (ou message explicite « partiellement créé »).
3. `Registry._load` : valider les types (`requires`/`components`/`no_render` : séquence de str ; `install` : séquence de séquences) → `TemplateMetadataError` au chargement.
4. Génération conditionnelle des scripts : express-mvc doit retirer `test` de package.json quand `--no-tests` (ou template fournir les deux variantes) + test.
5. Cleanup code mort (10 symboles), `Generator.verbose` branché sur le runner, single `registry.get()`.
6. Copier les `.env.example` des composants pour les fullstack.
7. CI multi-version Python 3.12–3.14 + intégration npm/mvn/pip.

## Final score

| Axe | Note /10 |
|---|---|
| Architecture | 8.0 |
| Code quality | 6.5 |
| Security | 9.0 |
| CLI/UX | 7.5 |
| Extensibility | 7.0 |
| Testing | 8.0 |
| Packaging | 9.0 |
| Templates | 7.5 |
| **Overall** | **7.4** |

Verdict : **V1 valide en l'état** pour l'usage nominal (7 templates embarqués, flags simples). **Ne pas exposer en public/annoncer l'extensibilité custom tant que les bugs #1–#4 ne sont pas corrigés.** Le socle (engine, sécurité, packaging, e2e) est de bonne qualité et justifie une passe de consolidation plutôt qu'une réécriture.