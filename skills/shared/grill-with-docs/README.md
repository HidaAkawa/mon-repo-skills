# `grill-with-docs`

**Compatibilité : Claude Code et Codex.** Aucun prérequis au-delà de l'agent
lui-même et d'un dépôt dans lequel écrire.

Le même interrogatoire que [`grill-me`](../grill-me/) — arbre de décision,
salves posant toute la frontière, recommandation pour chaque question — mais
pointé sur un dépôt, et qui **écrit au fil de l'eau** tout ce qui est tranché
dans la documentation **arc42** du projet. Rien de ce qui est décidé ne reste
seulement dans la conversation.

Le skill est autonome : il embarque sa propre logique d'interrogation et ne
dépend d'aucun autre skill.

## Utilisation

```text
grill with docs sur la refonte de la facturation
```

```text
grill with docs : aide-moi à documenter ce dépôt
```

Le skill ne se déclenche que sur une demande explicite. Pour un interrogatoire
sans fichier, utiliser `grill-me`.

## Ce qui est écrit, et où

Après chaque salve, avant la suivante, sans demander d'accord. Rien n'est
commité.

| Ce qui est tranché | Destination |
|---|---|
| Un terme du domaine | Glossaire, chapitre 12 (`Terme \| Définition \| À éviter`) |
| Une décision difficile à défaire, surprenante sans contexte et issue d'un vrai compromis | ADR au statut *Accepté*, indexé au chapitre 9 |
| Une décision de ce type que l'utilisateur ne sait pas encore prendre | ADR au statut *Proposé*, avec toutes les options |
| Toute autre décision | Le chapitre arc42 correspondant (2, 3, 4, 10, 11…), avec sa valeur exacte |
| Une autre question restée sans réponse | Chapitre 11, rubrique *Questions ouvertes* |

Par défaut, la documentation vit dans `docs/arc42/`, en Markdown, un fichier par
chapitre, créé seulement quand il reçoit du contenu. Si le projet a déjà une
documentation arc42, le skill suit son emplacement, son découpage et son format,
AsciiDoc compris. Elle est écrite dans la langue du projet. Les formats détaillés
sont dans [ARC42-FORMAT.md](ARC42-FORMAT.md).

Les ADR déjà acceptés sont verrouillés : le skill ne les rouvre que sur demande
explicite, et le nouvel ADR remplace alors l'ancien.

Si le dépôt contient plusieurs systèmes documentés en arc42, le skill déduit
celui que vise la discussion, ou pose la question.

## Clôture

Quand la frontière est vide, le skill :

1. vérifie la trace écrite : liste des fichiers créés ou modifiés, et écriture
   de tout élément tranché qui n'aurait pas été consigné ;
2. récapitule ce qui a été tranché et où chaque élément a été écrit, avec à part
   les ADR *Proposés* et les questions ouvertes ;
3. propose une prochaine étape.

## Invocation par un autre skill

Comme `grill-me`, ce skill est invocable par un agent et accepte un bloc de
cadrage :

| Clé | Effet |
|---|---|
| `profil` | Toute décision hors de portée de l'utilisateur est tranchée pour lui, expliquée et écrite |
| `max_questions_par_salve` | Plafonne la taille d'une salve (par défaut : toute la frontière) |
| `sujets` | Liste exhaustive des sujets que la session doit couvrir |
| `verrouille` | Décisions déjà actées, à ne jamais rouvrir ; les ADR acceptés s'y ajoutent d'eux-mêmes |
| `vocabulaire` | Impose de définir ou d'éviter tout terme technique |
| `ecriture` | `ecrire` (défaut), `proposer` (chaque écriture est soumise à un « oui ») ou `rien` (tout part dans le récapitulatif) |
| `contexte` | Le système, donc le jeu arc42, que la session documente |

## Origine

Inspiré des skills `grill-with-docs` et `domain-modeling` de
[mattpocock/skills](https://github.com/mattpocock/skills), sous licence MIT. Les
modifications sont détaillées dans [NOTICE.md](../../../NOTICE.md) à la racine
du dépôt.
