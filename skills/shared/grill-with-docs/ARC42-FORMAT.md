# arc42 format

How `grill-with-docs` lays out and writes the arc42 documentation. When the
project already has an arc42 set, its location, file split and format win over
everything below; keep its conventions and only add to it.

Write headings, labels and content in the project's language. The examples below
are given in French and English.

## Layout

One arc42 set per system, by default in `docs/arc42/`, one Markdown file per
chapter, named `NN-<chapter title in the project's language>.md`:

```
docs/arc42/
├── 02-contraintes.md
├── 03-contexte-et-perimetre.md
├── 09-decisions-architecture.md
├── 10-exigences-qualite.md
├── 11-risques-et-dette-technique.md
├── 12-glossaire.md
└── adr/
    ├── 0001-evenements-entre-commande-et-facturation.md
    └── 0002-postgres-pour-le-modele-ecriture.md
```

Create a chapter file only when it receives its first entry, and the `adr/`
folder only with the first ADR. Never create empty chapters.

If the existing arc42 set is in AsciiDoc, write AsciiDoc (`.adoc`) with the same
structure.

## Where a decision goes

Route each decision that is neither a term nor an ADR to the chapter it belongs
to:

| Chapter | FR file name | EN file name | Typical content |
|---|---|---|---|
| 1 | `01-introduction-et-objectifs.md` | `01-introduction-and-goals.md` | Goals, main requirements, stakeholders |
| 2 | `02-contraintes.md` | `02-constraints.md` | Technical, organisational or legal constraints imposed from outside |
| 3 | `03-contexte-et-perimetre.md` | `03-context-and-scope.md` | Scope, what is explicitly out of scope, external systems and interfaces |
| 4 | `04-strategie-de-solution.md` | `04-solution-strategy.md` | Fundamental approach and key technology choices that are not ADRs |
| 5 | `05-vue-des-briques.md` | `05-building-block-view.md` | Decomposition into components and their responsibilities |
| 6 | `06-vue-execution.md` | `06-runtime-view.md` | Important scenarios and their sequence |
| 7 | `07-vue-deploiement.md` | `07-deployment-view.md` | Infrastructure and deployment |
| 8 | `08-concepts-transverses.md` | `08-crosscutting-concepts.md` | Rules that apply across the system (errors, security, logging, persistence…) |
| 9 | `09-decisions-architecture.md` | `09-architecture-decisions.md` | Index of ADRs only |
| 10 | `10-exigences-qualite.md` | `10-quality-requirements.md` | Quality goals and scenarios, with their exact figures and guarantees |
| 11 | `11-risques-et-dette-technique.md` | `11-risks-and-technical-debt.md` | Risks, technical debt, open questions |
| 12 | `12-glossaire.md` | `12-glossary.md` | Glossary |

Each entry is short: one heading or bullet per decision, the decision itself
with its exact values, and one sentence of why when it is not obvious.

```md
### Ordre de traitement des commandes

Les commandes d'un même client sont traitées strictement dans leur ordre de
réception. Aucune garantie d'ordre entre clients différents.
```

## Glossary (chapter 12)

```md
# 12. Glossaire

| Terme | Définition | À éviter |
|---|---|---|
| **Commande** | Demande d'achat passée par un **Client**, ferme une fois validée. | Achat, transaction |
| **Facture** | Demande de paiement d'une **Commande**, envoyée au **Client** après livraison. | Note, demande de paiement |
| **Client** | Personne ou organisation qui passe une **Commande**. | Compte, acheteur |
```

In English the columns are `Term | Definition | Avoid`.

Rules:

- **Be opinionated.** When several words exist for one concept, pick the best one
  and list the others under *À éviter* / *Avoid*.
- **Keep definitions tight.** One or two sentences: what it *is*, not what it
  does.
- **Bold other glossary terms** inside a definition.
- **Only terms specific to this project.** General programming concepts do not
  belong, even when the project uses them heavily.
- **Group** terms under subheadings, one table each, when natural clusters
  emerge.
- **No implementation detail.** The glossary is vocabulary, nothing else.

## ADR

ADRs live in the `adr/` folder of the arc42 set, numbered sequentially: scan the
folder for the highest number and add one.

```md
# ADR-0003 : <titre court de la décision>

- **Statut** : Accepté
- **Date** : AAAA-MM-JJ

## Contexte

<La situation et la contrainte qui imposent de décider.>

## Décision

<Ce qui a été décidé, avec ses valeurs exactes.>

## Conséquences

<Ce qui en découle, en bien comme en mal. Omettre si rien de non évident.>
```

English labels: *Status*, *Date*, *Context*, *Decision*, *Consequences*.

Statuses:

| FR | EN | When |
|---|---|---|
| Proposé | Proposed | ADR-worthy, but the user could not decide yet |
| Accepté | Accepted | Decided in the session |
| Remplacé par ADR-NNNN | Superseded by ADR-NNNN | A later ADR replaced it |
| Obsolète | Deprecated | No longer applies, with nothing replacing it |

A **Proposed** ADR replaces *Décision* with *Options envisagées* / *Considered
options*: every option, with its pros and cons, and what is missing to decide.

```md
## Options envisagées

1. **<Option A>** — <avantages> ; <inconvénients>.
2. **<Option B>** — <avantages> ; <inconvénients>.

**Ce qui bloque la décision** : <information ou personne manquante>.
```

An **Accepted** ADR may add *Options envisagées* when the rejected alternatives
are worth remembering.

**Settling a Proposed ADR.** When a later decision settles a *Proposé* ADR,
update that ADR in place — same number, same file: replace *Options envisagées*
with *Décision* (keep the rejected options under *Options envisagées* only if
they are worth remembering), set the status to *Accepté* and update the index.
Never create a second ADR for the same decision.

**Superseding an Accepted ADR.** A successor starts as *Proposé*, its *Contexte*
opening with *Remplacerait ADR-MMMM*; the old ADR stays *Accepté* and still
applies meanwhile. When the successor is accepted, change its opening to
*Remplace ADR-MMMM*, set the old ADR's status to *Remplacé par ADR-NNNN* and
update both rows of the index at once.

### What qualifies

- Architectural shape: monorepo, event-sourced write model, …
- Integration patterns between parts of the system.
- Technology choices that carry lock-in: database, message bus, auth provider,
  deployment target.
- Boundary and scope decisions — the explicit no's as much as the yes's.
- Deliberate deviations from the obvious path, so nobody "fixes" them later.
- Constraints invisible in the code: compliance, partner contracts, latency
  budgets.
- Rejected alternatives, when the rejection is not obvious.

## ADR index (chapter 9)

Chapter 9 only indexes the ADRs; keep it in step with every ADR written or
re-statused.

```md
# 9. Décisions d'architecture

| ADR | Titre | Statut |
|---|---|---|
| [ADR-0001](adr/0001-evenements-entre-commande-et-facturation.md) | Événements entre Commande et Facturation | Accepté |
| [ADR-0002](adr/0002-postgres-pour-le-modele-ecriture.md) | Postgres pour le modèle d'écriture | Proposé |
```

## Open questions (chapter 11)

Questions the user could not answer and that are not ADR-worthy go under their
own heading in chapter 11:

```md
## Questions ouvertes

### <La question>

- **Options envisagées** : <option A> ; <option B>.
- **Ce qui bloque** : <information ou personne manquante>.
- **Ouverte le** : AAAA-MM-JJ.
```

When a later session answers one, remove it from this list and write the
decision where it belongs.
