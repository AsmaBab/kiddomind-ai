"""Fonctions communes de KiddoMind AI (utilisées par 03, 04 et 05).
Chaque fonction est définie UNE seule fois ici ; les notebooks affichent leur code quand c'est utile."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules

# Même encodage ordinal que dans 02 : niveau faible = 0, moyen = 1, élevé = 2
LEVELS = {"Low": 0, "Short": 0, "Moderate": 1, "High": 2, "Long": 2}


# ───────────────────────── Règles d'association ─────────────────────────
def split_columns(T):
    """Sépare les colonnes d'activité (préfixe preferred_activity=) des colonnes de profil."""
    act = [c for c in T.columns if c.startswith("preferred_activity=")]
    return [c for c in T.columns if c not in act], act


def eclat(df, min_support=0.5, use_colnames=True, max_len=None):
    """Eclat : recherche en profondeur avec des listes d'identifiants de transactions (tid-lists).
    Chaque item est représenté par un entier dont le bit i vaut 1 si la transaction i le contient ;
    le support d'un itemset = nombre de bits à 1 de l'intersection (&) des listes de ses items.
    Même signature et même sortie que apriori / fpgrowth de mlxtend."""
    n = len(df)
    tid = {c: int.from_bytes(np.packbits(df[c].to_numpy(bool)).tobytes(), "big") for c in df.columns}
    tid = {c: t for c, t in tid.items() if t.bit_count() / n >= min_support}
    found = {}

    def grow(prefix, candidates):
        for i, (item, t) in enumerate(candidates):
            itemset = prefix + (item,)
            found[frozenset(itemset)] = t.bit_count() / n
            if max_len is None or len(itemset) < max_len:
                nxt = [(it2, t & t2) for it2, t2 in candidates[i + 1:] if (t & t2).bit_count() / n >= min_support]
                grow(itemset, nxt)

    grow((), sorted(tid.items()))
    return pd.DataFrame({"support": list(found.values()), "itemsets": list(found.keys())})


ALGOS = {"Apriori": apriori, "FP-Growth": fpgrowth, "Eclat": eclat}


def mine(table, algo, min_support, max_len, min_confidence, min_lift):
    """Règles « profil -> activité » extraites d'une table de transactions (algo = nom dans ALGOS)."""
    _, ACT = split_columns(table)
    items = ALGOS[algo](table, min_support=min_support, use_colnames=True, max_len=max_len)
    if len(items) == 0:
        return pd.DataFrame()
    r = association_rules(items, metric="confidence", min_threshold=min_confidence)
    if len(r) == 0:
        return r
    one_activity = r["consequents"].apply(lambda s: len(s) == 1 and next(iter(s)) in ACT)
    profile_only = r["antecedents"].apply(lambda s: not any(i in ACT for i in s))
    return r[one_activity & profile_only & (r["lift"] > min_lift)].reset_index(drop=True)


def compile_rules(rules):
    """DataFrame de règles -> liste (antécédent, activité, confidence, lift), rapide à parcourir."""
    if len(rules) == 0:
        return []
    return [(set(a), next(iter(c)), conf, lift)
            for a, c, conf, lift in zip(rules["antecedents"], rules["consequents"], rules["confidence"], rules["lift"])]


def popularity_of(table):
    """Activités classées de la plus à la moins fréquente."""
    _, ACT = split_columns(table)
    return table[ACT].mean().sort_values(ascending=False).index.tolist()


def recommend(profile_items, compiled, popularity, k=3):
    """Top-k activités. Une règle s'applique si tout son antécédent est dans le profil ;
    score = confidence maximale. On complète avec la popularité. Retourne (top-k, au moins une règle ?)."""
    best = {}
    for ant, act, conf, _ in compiled:
        if ant <= profile_items:
            best[act] = max(best.get(act, 0), conf)
    ranked = sorted(best, key=best.get, reverse=True)
    matched = len(ranked) > 0
    ranked += [a for a in popularity if a not in ranked]
    return ranked[:k], matched


def evaluate(test_table, compiled, popularity):
    """(hit@1, hit@3, couverture) sur les observations de test : l'activité réelle est-elle recommandée ?"""
    PROFILE, ACT = split_columns(test_table)
    names = np.array(PROFILE)
    truths = test_table[ACT].idxmax(axis=1).tolist()
    h1 = h3 = cov = 0
    for row, truth in zip(test_table[PROFILE].to_numpy(bool), truths):
        top, matched = recommend(set(names[row]), compiled, popularity, k=3)
        h1 += top[0] == truth; h3 += truth in top; cov += matched
    n = len(truths)
    return h1 / n, h3 / n, cov / n


def score(train_table, test_table, algo, config):
    """Entraîne sur train, évalue sur test. Retourne (nb règles, hit@1, hit@3, couverture)."""
    rules = mine(train_table, algo, config["min_support"], config["max_len"], config["min_confidence"], config["min_lift"])
    h1, h3, cov = evaluate(test_table, compile_rules(rules), popularity_of(train_table))
    return len(rules), h1, h3, cov


def baseline(train_table, test_table):
    """Référence sans règles : toujours les activités les plus populaires du train. Retourne (hit@1, hit@3)."""
    _, ACT = split_columns(test_table)
    pop = popularity_of(train_table)
    truths = test_table[ACT].idxmax(axis=1)
    return (truths == pop[0]).mean(), truths.isin(pop[:3]).mean()


# ───────────────────────────── Clustering ─────────────────────────────
class Clusterer:
    """Même interface pour K-Means, Ward et GMM : .labels_, .centers_ et .predict(nouveaux enfants).
    Ward n'a pas de predict : on affecte un nouvel enfant au centre (moyenne du groupe) le plus proche."""

    def __init__(self, name, k, seed=42):
        self.name, self.k, self.seed = name, k, seed

    def fit(self, V):
        if self.name == "K-Means":
            m = KMeans(self.k, init="k-means++", n_init=20, random_state=self.seed).fit(V)
            self.labels_, self.centers_, self._model = m.labels_, m.cluster_centers_, m
        elif self.name == "Ward":
            self.labels_ = AgglomerativeClustering(self.k, linkage="ward").fit_predict(V)
            self.centers_ = np.array([V[self.labels_ == c].mean(axis=0) for c in range(self.k)])
            self._model = None
        elif self.name == "GMM":
            m = GaussianMixture(self.k, covariance_type="diag", n_init=10, random_state=self.seed).fit(V)
            self.labels_, self.centers_, self._model = m.predict(V), m.means_, m
        else:
            raise ValueError("algorithme inconnu : %s" % self.name)
        return self

    def predict(self, V_new):
        if self._model is not None:
            return self._model.predict(V_new)
        d = ((V_new[:, None, :] - self.centers_[None, :, :]) ** 2).sum(axis=2)
        return d.argmin(axis=1)
