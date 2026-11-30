# Attributions

Ce dépôt redistribue du code tiers sous licence MIT.

## `skills/shared/grill-me`

Dérivé des skills `grill-me` et `grilling` de
[mattpocock/skills](https://github.com/mattpocock/skills), sous licence MIT.

```
MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Modifications apportées

- Fusion des deux skills amont : `grill-me` n'était en amont qu'un alias
  déléguant à `grilling`. La version d'ici est autonome.
- Retrait de `disable-model-invocation: true`, afin que d'autres skills
  puissent invoquer l'interrogation eux-mêmes.
- Ajout d'une section de cadrage, permettant à un skill appelant de moduler la
  profondeur des questions selon le profil de l'utilisateur ; les décisions
  tranchées via `profil` comptent comme réglées dans la frontière.
- Rythme fixé à une seule question à la fois, choisie dans la frontière parmi
  celles qui débloquent le plus de décisions, avec des options (A, B, C…)
  quand il y a de vraies alternatives et une recommandation validée par un
  simple « ok ».
- Recherche des faits par sous-agent rendue conditionnelle : sur une plateforme
  qui n'en offre pas, l'agent cherche lui-même avant la question concernée.
- Ajout de la consigne de répondre dans la langue de l'utilisateur et de ne
  nommer aucun modèle ni produit d'agent.

## `skills/shared/grill-with-docs`

Inspiré des skills `grill-with-docs`, `grilling` et `domain-modeling` de
[mattpocock/skills](https://github.com/mattpocock/skills), sous la licence MIT
reproduite ci-dessus (Copyright (c) 2026 Matt Pocock).

### Modifications apportées

- Skill autonome : en amont, `grill-with-docs` n'était qu'un alias déléguant à
  `grilling` et `domain-modeling`. La version d'ici embarque l'interrogation et
  la discipline de modélisation, et ne dépend d'aucun autre skill.
- Retrait de `disable-model-invocation: true` et reprise du bloc de cadrage et
  du rythme d'une question à la fois de `grill-me`, étendu des clés `ecriture`
  (`ecrire`, `proposer`, `rien`) et `contexte`.
- Documentation au format arc42 au lieu de `GLOSSARY.md` et `docs/adr/` : le
  glossaire devient le chapitre 12 (tableau avec une colonne « À éviter »), les
  ADR suivent le gabarit Statut / Contexte / Décision / Conséquences et sont
  indexés au chapitre 9. `GLOSSARY-MAP.md` est remplacé par un jeu arc42 par
  système.
- Toute décision tranchée est écrite : celles qui ne sont ni un terme ni un ADR
  vont dans le chapitre arc42 correspondant, avec leurs valeurs exactes ; les
  questions sans réponse vont au chapitre 11, et une décision digne d'un ADR
  mais non tranchée donne un ADR au statut « Proposé » listant les options.
- Écriture par défaut sans demande d'accord, ADR compris ; les ADR acceptés
  existants sont verrouillés et ne sont rouverts que sur demande explicite.
- Clôture explicite : vérification de la trace écrite, récapitulatif des
  emplacements, proposition d'une prochaine étape.
- Écriture dans la langue du projet ; réponse dans la langue de l'utilisateur ;
  aucun modèle ni produit d'agent nommé.

Chacun de ces deux skills porte aussi, dans son dossier, un fichier `LICENSE`
reprenant cet avis MIT, afin qu'il accompagne toute copie du skill seul.
