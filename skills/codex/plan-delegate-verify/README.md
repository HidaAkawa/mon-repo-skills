# `plan-delegate-verify`

**Compatibilité : Codex uniquement.** Aucun prérequis externe : le skill utilise
les outils de collaboration multi-agent fournis par Codex lorsqu'ils sont
disponibles dans la session.

Orchestre les travaux substantiels et décomposables selon une boucle persistante :
évaluer le travail restant, planifier un horizon borné, déléguer des lots à des
agents calibrés, vérifier les résultats, intégrer les preuves puis replanifier
jusqu'à la résolution de l'objectif global.

## Utilisation

Le skill ne se déclenche que sur une demande explicite d'orchestration
multi-agent, par exemple :

```text
Planifie, délègue et vérifie cette migration avec des sous-agents.
```

```text
Utilise des agents en parallèle pour réaliser cette tâche et vérifier le résultat.
```

L'activation doit être explicite. Une fois déclenché, le skill reste actif après
chaque vague, jalon ou compaction de contexte jusqu'à ce que l'objectif soit
`DONE`, `BLOCKED`, `CANCELLED` ou redirigé par l'utilisateur.

## Workflow

1. **Évaluer** — comparer l'objectif global aux progrès déjà vérifiés.
2. **Planifier** — définir le prochain horizon utile et ses critères observables.
3. **Router** — choisir par lot le modèle et l'effort minimisant le coût total
   attendu.
4. **Déléguer** — exécuter en vagues les lots indépendants, dans la limite de la
   capacité réelle.
5. **Vérifier** — contrôler chaque résultat sur des preuves déterministes, puis
   sémantiques lorsque nécessaire.
6. **Intégrer et replanifier** — mettre à jour l'état vérifié et recommencer tant
   que tous les critères globaux ne sont pas satisfaits.

Chaque lot précise sa mission, ses entrées, son périmètre d'écriture, ses
critères de fin, ses dépendances, sa catégorie d'opération, la conséquence de
l'action, la difficulté concrète éventuelle et son routage. Deux agents ne
modifient jamais simultanément les mêmes fichiers.

## Budget, routage et télémétrie

Les budgets de tours d'agents sont définis par cycle, afin qu'un objectif long ne
retombe pas silencieusement en exécution locale après une première vague. Le
skill privilégie le coût total attendu — exécution, vérification, risque de
reprise et conséquence d'une erreur non détectée — plutôt que le modèle le moins
cher à chaque appel.

Il ne contient aucun identifiant de modèle figé. Les modèles, niveaux d'effort
et limites de concurrence sont découverts dans le contrat d'outils actif. Une
capacité absente ou impossible à classer est héritée de la session et signalée.

Le routage porte sur l'opération réellement déléguée, pas sur le prestige ou la
complexité du domaine étudié. Le volume documentaire, un dépôt d'infrastructure
ou un sujet de sécurité ne suffisent pas à monter de niveau. Une difficulté
d'exécution concrète ou une conséquence critique peut en revanche justifier
immédiatement un modèle plus puissant.

Le classement selon une grille explicite reste au niveau économique. L'analyse
contradictoire — remettre en cause des regroupements, déduire des prérequis ou
distinguer des contrats — dispose d'une catégorie `analytical_review`, dont le
point de départ est `balanced/medium`, ajustable selon la difficulté réelle.
Une couverture exhaustive ne suffit pas à valider ces jugements : les preuves
structurelles et sémantiques sont suivies séparément.

Avant chaque lancement, une décision compacte consigne l'opération, les critères
de réussite, la route initiale résolue, le modèle et l'effort retenus, ainsi que
la justification du niveau. Ce choix opérationnel ne déclenche pas à lui seul
une demande d'approbation utilisateur.

Le script `scripts/telemetry.py` enregistre hors du dépôt cette décision avant le
lancement, puis son résultat, sous le même identifiant de tentative. Son rapport
agrégé permet de détecter le sous-routage, le sur-routage ou un abandon progressif
de la délégation sans imprimer un journal verbeux. Les tokens et crédits ne sont
consignés que si la plateforme les expose réellement.

Les missions `verifier` comptent dans les missions déléguées et la continuité.
Leur réussite décrit la qualité de la revue ; un verdict distinct, facultatif,
décrit l'artefact examiné. Les anciens journaux sans ce verdict restent lisibles
avec une valeur inconnue. Une action externe entièrement préparée et déjà
autorisée peut exceptionnellement être exécutée par l'orchestrateur sous contrôle
des préconditions, de la cible, de la version et des doublons ; elle est tracée
séparément et ne compte pas comme délégation.

Les nouvelles décisions exigent un cycle, un statut matériel et un plan de
vérification explicites. Les reprises conservent l'identifiant de mission et
référencent la tentative précédente ; le script en déduit le compteur de reprise
et les transitions. Les anciens journaux restent lisibles, mais les taux dont
les informations de filiation manquent sont déclarés indisponibles.

## Garanties

- Aucun agent ne remplace la responsabilité de l'orchestrateur.
- Toute vague matérielle est suivie d'une vérification et d'une replanification.
- Les prompts délégués sont autonomes et bornent précisément les écritures.
- Les résultats sont vérifiés critère par critère avec `PASS`, `FAIL` ou
  `BLOCKED`.
- Les reprises sont ciblées et diagnostiquées ; après deux reprises du même mode
  d'échec concret, le lot est replanifié.
- Les problèmes d'entrée, d'effort et de capacité sont distingués avant toute
  hausse de modèle ou d'effort.
- Toute route supérieure à la route initiale cite une difficulté d'exécution
  concrète ou une conséquence critique.
- Aucun résultat n'est déclaré terminé tant qu'un critère requis reste non
  vérifié ou bloqué sans explication.
- La restitution commence par le résultat compréhensible et indique une action
  utilisateur précise seulement si elle est nécessaire ; les preuves techniques
  restent dans une section distincte.

## Contenu

```text
plan-delegate-verify/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── routing.md
│   ├── telemetry.md
│   ├── verification.md
│   └── evaluation.md
├── scripts/
│   └── telemetry.py
└── tests/
    └── test_telemetry.py
```
