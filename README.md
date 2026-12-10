# KiddoMind AI

Mini-projet de Machine Learning **non supervisé** : suggestion d'activités éducatives pour les enfants de 2 à 6 ans,
à partir de leur profil de jeu (règles d'association + regroupement K-Means).
Données synthétiques, usage éducatif uniquement, aucun usage médical ou diagnostique.

## Deux modes d'utilisation

| Mode | Pour qui | Principe |
|---|---|---|
| **Espace parent** | un parent | décrire un enfant (9 questions facultatives) → 3 activités suggérées (règles d'association globales, complétées par la popularité du groupe de l'enfant) |
| **Espace crèche** | une crèche | importer un fichier Excel/CSV (ou saisir plusieurs enfants) → groupes de profil proche + activités collectives |

## Lancer l'application

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/Mac : source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501.

## Importer une crèche (Excel ou CSV)

Un fichier d'exemple de 15 enfants est fourni : `exemple_creche_15_enfants.xlsx`
(il peut aussi être téléchargé depuis l'application).

| Colonne | Obligatoire | Contenu |
|---|---|---|
| `attention_during_play` | oui | moyenne de 0 à 2 |
| `creative_interest` | oui | moyenne de 0 à 2 |
| `motor_activities` | oui | moyenne de 0 à 2 |
| `storytelling_interest` | oui | moyenne de 0 à 2 |
| `prenom` ou `child_id` | non | identifiant de l'enfant |

Formats acceptés : `.xlsx`, `.csv` (séparateur `,` ou `;`, décimales `.` ou `,`). Pour un ancien `.xls`, l'enregistrer en `.xlsx`.
Les résultats (groupe, profil et activités conseillées par enfant) peuvent être téléchargés en Excel.

## Les notebooks

Ordre d'exécution : 01 -> 02 -> 03 -> 04 -> 05 (chaque notebook relit les fichiers du précédent).

| Notebook | Rôle | Sorties |
|---|---|---|
| `01_Data_Understanding (2).ipynb` | comprendre les données (aucune transformation) | - |
| `02_Preprocessing.ipynb` | préparer (aucun modèle) | `transactions.csv`, `children_candidates.csv` |
| `03_Association_Rules (2).ipynb` | Apriori / FP-Growth / Eclat, réglage, validation imbriquée (mode parent) | `modele_association.joblib`, `rules.json` |
| `04_Clustering.ipynb` | K-Means / Ward / GMM, choix de k et des variables (mode crèche) | `modele_clustering.joblib`, `centroids.json`, `children_clusters.csv` |
| `05_Pipeline_Creche.ipynb` | comparaison honnête des stratégies, recommandation collective | `activites_groupes.json` |

## Modèles retenus (voir notebooks 03, 04 et 05)

- **Mode parent** : règles d'association extraites avec **Eclat** (support 0,03 ; confiance 0,2 ; lift > 1,5 ; longueur ≤ 3 → 120 règles), complétées par la popularité du groupe de l'enfant. Hit@3 ≈ 0,62 contre 0,50 pour la simple popularité.
- **Mode crèche** : **K-Means, k = 6**, sur les 4 intérêts moyens (attention, créativité, motricité, histoires), puis activités les plus appréciées de chaque groupe. Hit@3 ≈ 0,65 contre 0,50 pour la popularité.
- Limites : données synthétiques, groupes qui se chevauchent (tendances de jeu et non types d'enfants), gains modestes en Hit@1.

## Fichiers du projet

| Fichier / dossier | Rôle |
|---|---|
| `app.py` | application Streamlit (interface graphique) |
| `utils.py` | fonctions communes (Eclat, règles, recommandation, Clusterer) utilisées par les notebooks et l'application |
| `modele_association.joblib`, `modele_clustering.joblib` | modèles entraînés, chargés par l'application |
| `children_candidates.csv`, `resultats/` | données et tableaux de résultats lus par l'application |
| `requirements.txt` | bibliothèques à installer |
| `exemple_creche_15_enfants.xlsx` | fichier d'exemple pour l'espace crèche |
