# 🧩 KiddoMind AI

**Suggestion d'activités éducatives pour les enfants de 2 à 6 ans, à partir de leur profil de jeu.**
Mini-projet de Machine Learning **non supervisé** : règles d'association (Apriori, FP-Growth, Eclat) et regroupement (K-Means, Ward, GMM).

[![Ouvrir l'application](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://kiddomind-ai-3yk56cfxmxgtcdd8ggmx8k.streamlit.app/)

| | |
|---|---|
| 🌐 **Application déployée** | https://kiddomind-ai-3yk56cfxmxgtcdd8ggmx8k.streamlit.app/ |
| 💻 **Dépôt GitHub** | https://github.com/AsmaBab/kiddomind-ai |
| 📄 **Rapport** | `Rapport_KiddoMind_AI.pdf` (données, prétraitement, comparaison des algorithmes, choix du meilleur modèle et de ses critères, limites) |

**Groupe :** BABEKER Asma · SLIMANE TURKI Soumia  
**Enseignante :** Dr N. DIF

> ⚠️ Les données sont **synthétiques** et le projet est à usage **éducatif uniquement** : les suggestions sont des idées d'activités, jamais un diagnostic ni un avis médical.

---

## 1. Ce que fait l'application

L'application propose deux espaces :

| Espace | Pour qui | Entrée | Sortie |
|---|---|---|---|
| 👨‍👩‍👧 **Espace parent** | un parent | le profil d'un enfant (9 questions, toutes facultatives) | **3 activités** adaptées, avec un conseil pour chacune |
| 🏫 **Espace crèche** | une crèche | un fichier **Excel ou CSV** (ou une saisie dans le tableau) | enfants répartis en **groupes de profil proche** et **activités collectives** |

Dans l'espace crèche, la liste des enfants se complète directement dans l'application : le bouton **➕ Ajouter un enfant** ajoute un enfant oublié après l'import du fichier, et le tableau reste modifiable. Les résultats (groupe, profil et activités conseillées pour chaque enfant) se téléchargent en Excel.

### Utilisation rapide

1. Ouvrir l'[application](https://kiddomind-ai-3yk56cfxmxgtcdd8ggmx8k.streamlit.app/).
2. **Parent :** choisir un exemple ou remplir le formulaire, puis cliquer sur « Proposer des activités ».
3. **Crèche :** déposer un fichier Excel ou CSV (par exemple `exemple_creche_15_enfants.xlsx`, fourni dans ce dépôt), ajouter si besoin un enfant avec le bouton **➕ Ajouter un enfant**, puis lire les résultats.

---

## 2. Démarche du projet

Chaque étape correspond à un notebook ; chacun relit les fichiers produits par le précédent.

| Notebook | Rôle | Sorties |
|---|---|---|
| `01_Data_Understanding.ipynb` | comprendre les données, sans aucune transformation | - |
| `02_Preprocessing.ipynb` | préparer les données, sans modèle, chaque décision justifiée par des chiffres | `transactions.csv`, `children_candidates.csv` |
| `03_Association_Rules.ipynb` | Apriori / FP-Growth / Eclat, réglage de 81 configurations, validation imbriquée (**mode parent**) | `modele_association.joblib`, `rules.json` |
| `04_Clustering.ipynb` | choix des variables, K-Means / Ward / GMM, choix de k (**mode crèche**) | `modele_clustering.joblib`, `centroids.json`, `children_clusters.csv` |
| `05_Pipeline_Creche.ipynb` | comparaison honnête des stratégies, recommandation collective | `activites_groupes.json` |

Les tableaux de résultats de tous les notebooks sont dans le dossier `resultats/`. Les fonctions communes (Eclat, extraction des règles, recommandation, `Clusterer`) sont définies **une seule fois** dans `utils.py`.

### Données

Jeu **synthétique** : 1 000 observations de 200 enfants (3 à 7 observations par enfant), observées entre janvier et novembre 2026.

- **Profil (9 variables) :** tranche d'âge, niveau d'activité, façon de jouer, jeu social, attention pendant le jeu, intérêt créatif, activités motrices, intérêt pour les histoires, réaction à la frustration.
- **Cible :** `preferred_activity`, 8 activités (dessin, jeux d'extérieur, histoires, puzzles, danse, jeux de tri, construction, jeux d'imitation).
- **Satisfaction :** `activity_satisfaction`, de 1 à 5.

### Prétraitement (notebook 02)

| Décision | Choix | Raison |
|---|---|---|
| Valeurs manquantes (règles) | l'item est absent | imputer par le mode invente 130 valeurs ; supprimer les lignes incomplètes fait perdre 12,3 % des lignes |
| Valeurs manquantes (clustering) | moyenne par enfant, manquants ignorés | aucune valeur inventée |
| « Activité appréciée » | satisfaction ≥ 4 | 587 observations (59,9 %), 194 enfants |
| Encodage des règles | One-Hot `colonne=valeur` (39 items) | les règles travaillent sur des items |
| Encodage du clustering | ordinales en 0, 1, 2 ; nominales en parts | ne pas inventer d'ordre entre catégories |

### Mode parent : règles d'association (notebook 03)

- Les trois algorithmes donnent **exactement les mêmes règles** ; seuls le temps et la mémoire changent. **Eclat** est retenu (le plus rapide et le plus économe).
- Réglage sur 81 configurations (support, confiance, lift, longueur) en validation croisée découpée par enfant, puis **validation imbriquée** pour un score non optimiste.
- Modèle final : support 0,03 · confiance 0,2 · lift > 1,5 · longueur ≤ 3 → **120 règles**.

### Mode crèche : clustering (notebook 04)

- Le regroupement porte sur les **enfants** (200 lignes, moyenne de leurs observations), à partir de **4 intérêts** : attention, créativité, motricité, histoires.
- Règle de choix écrite avant les résultats : silhouette supérieure de 0,02 à celle de données mélangées, stabilité (ARI) ≥ 0,5, plus petit groupe ≥ 10 %.
- **K-Means, k = 6** est la seule combinaison valide sur 21. Ward est proche mais invalide ; GMM est le moins bon.

| Groupe | Enfants | Profil dominant | Activités les plus appréciées |
|---|---|---|---|
| 0 | 52 | intérêts faibles partout | puzzles, jeux de tri, jeux d'extérieur |
| 1 | 29 | histoires, peu de motricité | histoires, jeux d'imitation |
| 2 | 31 | très moteur, attention courte | jeux d'extérieur, danse |
| 3 | 29 | histoires, peu de créativité | histoires, jeux d'imitation |
| 4 | 34 | très créatif | dessin, construction |
| 5 | 25 | créatif, moteur et conteur | histoires, dessin |

### Comparaison des stratégies (notebook 05)

Validation croisée par enfant (5 plis × 3 répétitions), regroupement **refait dans chaque pli**. *Hit@3 = la bonne activité figure parmi les 3 recommandées* (hasard = 0,375).

| Stratégie | Hit@1 | Hit@3 | Gain sur la popularité |
|---|---|---|---|
| A. Popularité | 0,155 | 0,503 | - |
| B. Règles globales (mode parent) | 0,391 | 0,623 | +0,120 |
| C. Popularité du groupe (mode crèche) | 0,312 | 0,646 | +0,142 |
| **D. Règles globales + popularité du groupe** | **0,392** | **0,650** | **+0,147** |
| E. Règles par groupe | 0,330 à 0,344 | 0,649 à 0,653 | +0,146 à +0,150 |

- Les deux modes battent la popularité dans **les 15 plis**.
- Les règles à l'intérieur des groupes n'apportent rien de mesurable : elles ne sont pas retenues.
- L'application utilise la combinaison **D** : règles d'association, complétées par les activités préférées du groupe de l'enfant.
- Score honnête du mode parent (validation imbriquée) : **Hit@3 = 0,617 ± 0,013** contre 0,502 pour la popularité.

---

## 3. Lancer l'application en local

```bash
git clone https://github.com/AsmaBab/kiddomind-ai.git
cd kiddomind-ai

# Python 3.10 ou plus récent (projet développé avec Python 3.13)
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux / Mac : source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501.

### Format du fichier pour l'espace crèche

Un fichier d'exemple de 15 enfants est fourni : `exemple_creche_15_enfants.xlsx` (une ligne par enfant, avec les **vraies valeurs observées**, comme dans le jeu de données).

| Colonne | Obligatoire | Contenu |
|---|---|---|
| `attention_during_play` | oui | `Short`, `Moderate` ou `Long` |
| `creative_interest` | oui | `Low`, `Moderate` ou `High` |
| `motor_activities` | oui | `Low`, `Moderate` ou `High` |
| `storytelling_interest` | oui | `Low`, `Moderate` ou `High` |
| `prenom` ou `child_id` | non | identifiant de l'enfant (un surnom suffit) |

Les mots français (Faible, Moyen, Élevé, Courte, Moyenne, Longue) sont aussi acceptés, ainsi que les niveaux numériques 0, 1 et 2 (arrondis au niveau le plus proche). Une valeur inconnue est signalée par un message clair.

Formats acceptés : `.xlsx` et `.csv` (séparateur `,` ou `;`). Pour un ancien `.xls`, l'enregistrer d'abord en `.xlsx`.

### Rejouer les notebooks (facultatif)

Les notebooks demandent en plus : `pip install jupyter matplotlib scipy`. À exécuter dans l'ordre 01 → 02 → 03 → 04 → 05.

---

## 4. Structure du dépôt

```text
kiddomind-ai/
├── app.py                              # application Streamlit
├── utils.py                            # fonctions communes (Eclat, règles, recommandation, Clusterer)
├── requirements.txt                    # bibliothèques de l'application
├── .streamlit/config.toml              # thème clair de l'application
├── exemple_creche_15_enfants.xlsx      # fichier d'exemple pour l'espace crèche
├── Rapport_KiddoMind_AI.pdf            # rapport du projet
├── 01_Data_Understanding.ipynb
├── 02_Preprocessing.ipynb
├── 03_Association_Rules.ipynb
├── 04_Clustering.ipynb
├── 05_Pipeline_Creche.ipynb
├── modele_association.joblib           # modèle du mode parent (120 règles)
├── modele_clustering.joblib            # modèle du mode crèche (K-Means, k = 6)
├── rules.json · centroids.json · activites_groupes.json
├── kiddomind_children.csv              # données brutes (1 000 observations)
├── transactions.csv · children_candidates.csv · children_clusters.csv
└── resultats/                          # tous les tableaux de résultats (CSV)
```

## 5. Déploiement

L'application est hébergée sur **Streamlit Community Cloud** à partir de ce dépôt (fichier principal : `app.py`). Les bibliothèques sont installées depuis `requirements.txt`, et le thème clair est imposé par `.streamlit/config.toml` pour que l'affichage soit identique quel que soit le mode (clair ou sombre) du navigateur.

## 6. Limites et précautions

- **Données synthétiques :** les chiffres valident la méthode, pas son efficacité auprès de vrais enfants.
- **Gains modestes :** +0,11 à +0,15 de Hit@3 sur la popularité ; Hit@1 reste faible (0,39 au mieux).
- **Structure de groupes faible :** les groupes découpent un continuum ; ce sont des **tendances de jeu**, pas des types d'enfants.
- **Activités sans règle :** construction et jeux d'imitation n'apparaissent dans aucune règle, et jeux de tri dans une seule ; elles ne sont proposées que par repli sur la popularité.
- **Apprentissage hors crèche :** groupes et règles sont appris sur les 200 enfants de référence puis seulement **appliqués** à une crèche.
- **Éthique :** suggestions éducatives uniquement, pas de diagnostic ni d'évaluation médicale ; les enfants sont désignés par un surnom.

## 7. Correspondance avec le cahier des charges du mini-projet

| Exigence | Où la trouver dans le projet |
|---|---|
| Application de ML non supervisé (association) | règles d'association (Apriori, FP-Growth, Eclat) : notebook `03` ; regroupement K-Means / Ward / GMM : notebook `04` |
| Jeu de données lié au domaine | `kiddomind_children.csv` : 1 000 observations de 200 enfants (jeu synthétique) |
| Prétraitement adapté au domaine et aux méthodes | notebook `02`, `transactions.csv`, `children_candidates.csv`, tableaux `resultats/02_*` |
| Plusieurs entraînements (algorithmes, hyperparamètres) | 3 algorithmes d'association comparés et 81 configurations testées (`03`) ; 3 algorithmes de regroupement, 3 jeux de variables et plusieurs valeurs de k, soit 63 combinaisons (`04`) ; 5 stratégies comparées (`05`) |
| Meilleur modèle déployé dans une application | application Streamlit `app.py` : https://kiddomind-ai-3yk56cfxmxgtcdd8ggmx8k.streamlit.app/ |
| Rapport : résultats comparés, meilleur modèle, critères de choix | `Rapport_KiddoMind_AI.pdf` ; tableaux dans `resultats/` ; 14 figures dans les notebooks `01`, `03`, `04` et `05` |
| Code Jupyter et application déployée | notebooks `01` à `05` et lien de l'application ci-dessus |
