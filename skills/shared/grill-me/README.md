# `grill-me`

**Compatibilité : Claude Code et Codex.** Aucun prérequis au-delà de l'agent
lui-même.

Une interrogation sans complaisance sur un plan, une décision ou une conception,
jusqu'à ce qu'une compréhension partagée soit atteinte. L'agent représente le
sujet comme un arbre de décision et l'interroge par **salves** : chaque salve
pose toute la **frontière**, c'est-à-dire toutes les questions dont les
prérequis sont déjà tranchés. Une question qui dépend d'une autre encore ouverte
attend la salve suivante.

Chaque question est numérotée et accompagnée de la réponse recommandée, formulée
pour qu'un « oui » l'accepte.

Le principe : les *faits* se cherchent dans l'environnement — si possible par un
sous-agent, sans bloquer les questions qui n'en dépendent pas — et les
*décisions* reviennent à l'utilisateur. La session se termine quand la frontière
est vide : toutes les branches visitées, rien de supposé en silence.

## Utilisation

```text
grill me sur ce plan de migration
```

L'agent n'agit pas tant que l'utilisateur n'a pas confirmé que la compréhension
est partagée.

## Invocation par un autre skill

Contrairement à la version amont, ce skill est **invocable par un agent** et
accepte un bloc de cadrage. Un skill appelant peut restreindre l'interrogation :

| Clé | Effet |
|---|---|
| `profil` | Toute décision hors de portée de l'utilisateur est tranchée pour lui et expliquée, au lieu de lui être posée |
| `max_questions_par_salve` | Plafonne la taille d'une salve (par défaut : toute la frontière). `1` donne une question à la fois |
| `sujets` | Liste exhaustive des sujets que la session doit couvrir |
| `verrouille` | Décisions déjà actées, à ne jamais rouvrir |
| `vocabulaire` | Impose de définir ou d'éviter tout terme technique |

Sans bloc de cadrage, le skill se comporte comme une interrogation libre.

## Origine

Dérivé des skills `grill-me` et `grilling` de
[mattpocock/skills](https://github.com/mattpocock/skills), sous licence MIT :
voir [LICENSE](LICENSE), qui accompagne le skill lorsqu'il est copié. Les
modifications sont détaillées dans le `NOTICE.md` à la racine du dépôt source.
