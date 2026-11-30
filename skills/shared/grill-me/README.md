# `grill-me`

**Compatibilité : Claude Code et Codex.** Aucun prérequis au-delà de l'agent
lui-même.

Une interrogation sans complaisance sur un plan, une décision ou une conception,
jusqu'à ce qu'une compréhension partagée soit atteinte. L'agent représente le
sujet comme un arbre de décision et pose **une seule question à la fois**,
puis attend la réponse. La question suivante est choisie dans la
**frontière** — les décisions dont les prérequis sont déjà tranchés — en
privilégiant celle qui en débloque le plus. Une décision que l'utilisateur ne
sait pas encore prendre est **différée** : elle sort de la frontière et les
questions qui en dépendent sont suspendues pour la session.

Chaque question est numérotée. Quand la décision admet plusieurs réponses
sensées — y compris des valeurs concurrentes, comme 30 ou 90 jours —, elle
propose deux à quatre options (A, B, C…) avec leurs conséquences, puis une
**recommandation**. Un simple **« ok »** valide la recommandation ; une lettre
choisit une autre option ; toute autre réponse est prise comme réponse libre.

```text
❓ Q3 - Stockage des sessions

- A - En mémoire : simple, perdu au redémarrage
- B - Redis : partagé entre instances, un service de plus
- C - Base SQL existante : aucun service ajouté, plus lent

➡️ Recommandation : C - la charge prévue ne justifie pas Redis.

Réponds ok pour valider, ou choisis une autre option.
```

Le principe : les *faits* se cherchent dans l'environnement — si possible par un
sous-agent, sans bloquer les questions qui n'en dépendent pas — et les
*décisions* reviennent à l'utilisateur. La session se termine quand la frontière
est vide et qu'aucune recherche n'est en cours : toutes les branches visitées ou
suspendues, rien de supposé en silence.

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
| `sujets` | Liste exhaustive des sujets que la session doit couvrir |
| `verrouille` | Décisions déjà actées, à ne jamais rouvrir |
| `vocabulaire` | Impose de définir ou d'éviter tout terme technique |

Le rythme d'une question à la fois est fixe : aucun cadrage ne l'élargit, et
l'ancienne clé `max_questions_par_salve` est ignorée. Sans bloc de cadrage, le
skill se comporte comme une interrogation libre.

## Origine

Dérivé des skills `grill-me` et `grilling` de
[mattpocock/skills](https://github.com/mattpocock/skills), sous licence MIT :
voir [LICENSE](LICENSE), qui accompagne le skill lorsqu'il est copié. Les
modifications sont détaillées dans le `NOTICE.md` à la racine du dépôt source.
