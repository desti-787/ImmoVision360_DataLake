# 🏙️ ImmoVision 360 — Data Lake Zone Bronze

## 1. Titre et Contexte

**Mission :** Création du Data Lake pour le projet *ImmoVision 360*

Ce dépôt constitue la **Phase 1 — Zone Bronze (Raw Data)** d'un projet d'analyse
de la gentrification du quartier de l'**Élysée** à Paris, à partir des données
ouvertes de la plateforme [Inside Airbnb](https://insideairbnb.com/fr/paris/).

L'objectif de cette phase n'est **pas encore d'analyser**, mais de :
- **Collecter** les données brutes (images + textes) de manière automatisée
- **Stocker** ces données dans une architecture standardisée et reproductible
- **Certifier** la qualité de l'ingestion via un audit complet (Sanity Check)

> **Périmètre géographique :** Quartier Élysée (Paris 8e)  
> **Sources :** `listings.csv` + `reviews.csv` — extraction Inside Airbnb du 2025-09-12  
> **Licence :** [Creative Commons Attribution 4.0 (CC BY 4.0)](https://insideairbnb.com/fr/data-policies/) — usage académique non-commercial  
> **Auteur :** ImmoVision 360 Data Engineering Team — Avril 2026

---

## 2. Structure du Répertoire

```
ImmoVision360_DataLake/
│
├── data/
│   └── raw/                          ← Zone Bronze : données brutes non transformées
│       ├── tabular/
│       │   ├── listings.csv          ← Annonces Airbnb (ID, hôte, prix, GPS, picture_url)
│       │   └── reviews.csv           ← Commentaires voyageurs (listing_id, date, texte)
│       │   ⚠️  Non versionnés sur Git (voir .gitignore)
│       │
│       ├── images/
│       │   └── <ID>.jpg              ← Photos d'appartements 320×320 px
│       │   ⚠️  Non versionnées sur Git
│       │
│       └── texts/
│           └── <ID>.txt              ← Corpus NLP : avis regroupés par annonce
│           ⚠️  Non versionnés sur Git
│
├── scripts/
│   ├── 00_data.ipynb                 ← Exploration & EDA (Jupyter Notebook)
│   ├── 01_ingestion_images.py        ← Scraping & téléchargement des images
│   ├── 02_ingestion_textes.py        ← Ingestion & structuration des avis
│   └── 03_sanity_check.py            ← Audit qualité bimodal du Data Lake
│
├── .gitignore                        ← Exclusion des données brutes lourdes
└── README.md                         ← Ce fichier (rapport de livraison)
```

> **Principe de nommage :** chaque fichier image `<ID>.jpg` et texte `<ID>.txt`
> partage le même identifiant que la colonne `id` de `listings.csv`, ce qui
> permet une **jointure directe** entre les trois modalités (tabulaire, image, texte).

---

## 3. Notice d'Exécution

### Prérequis système

- Python **3.9+**
- pip

### Installation des dépendances

```bash
pip install pandas requests Pillow
```

### Étape 0 — Téléchargement des sources CSV

Placez les deux fichiers dans `data/raw/tabular/` :

```bash
# Option A — téléchargement direct
curl -o data/raw/tabular/listings.csv \
  https://data.insideairbnb.com/france/ile-de-france/paris/2025-09-12/visualisations/listings.csv

curl -o data/raw/tabular/reviews.csv \
  https://data.insideairbnb.com/france/ile-de-france/paris/2025-09-12/visualisations/reviews.csv

# Option B — téléchargement manuel depuis :
# https://insideairbnb.com/fr/paris/
```

### Étape 1 — Exploration (optionnel mais recommandé)

```bash
jupyter notebook scripts/00_data.ipynb
```

Permet de valider le périmètre Élysée, inspecter la structure des DataFrames
et anticiper les risques avant de lancer l'ingestion.

### Étape 2 — Ingestion des images

```bash
python scripts/01_ingestion_images.py
```

**Ce que fait le script :**
- Filtre les annonces du quartier **Élysée** via `neighbourhood_cleansed`
- Télécharge chaque image depuis `picture_url`
- Redimensionne à **320 × 320 px** (format JPEG, qualité 85)
- Nomme chaque fichier `<ID>.jpg` (règle de nommage strict)
- **Idempotent** : si `<ID>.jpg` existe déjà, le script passe au suivant sans ré-télécharger
- **Rate limiting** : pause aléatoire de 0.5 à 1.5 s entre chaque requête (courtoisie serveur)
- **Robuste** : les erreurs 404, timeouts et erreurs réseau sont loggées et n'interrompent pas le pipeline

### Étape 3 — Ingestion des textes

```bash
# Mode normal (idempotent — ne réécrit pas les fichiers existants)
python scripts/02_ingestion_textes.py

# Mode overwrite (régénère tous les fichiers .txt)
python scripts/02_ingestion_textes.py --overwrite
```

**Ce que fait le script :**
- Joint `listings.csv` et `reviews.csv` sur `listing_id` pour le périmètre Élysée
- Regroupe tous les avis d'une même annonce dans un seul fichier
- Nettoie les balises HTML (`<br/>`, etc.) et conserve l'encodage UTF-8
- Écrit `data/raw/texts/<ID>.txt` avec en-tête standardisé + liste d'avis
- Comporte les mêmes garanties d'idempotence et de robustesse que le script 1

### Étape 4 — Sanity Check (Audit qualité)

```bash
python scripts/03_sanity_check.py
```

Génère un rapport terminal complet (voir section suivante).

---

## 4. Audit des Données — Résultats du Sanity Check

> ⚠️ **Section à compléter** après exécution des scripts d'ingestion sur votre machine locale.
> Copiez-collez ici la sortie terminal du script `03_sanity_check.py`.

**Modèle de rapport attendu :**

```
════════════════════════════════════════════════════════════
  SANITY CHECK — ImmoVision 360 Data Lake
  Zone Bronze | Périmètre : Élysée
════════════════════════════════════════════════════════════

  Annonces de référence (Élysée) : XXX

────────────────────────────────────────────────────────────
  IMAGES (.jpg)
    Attendues        : XXX
    Présentes        : XXX
    Taux complétion  : XX.X %
    Manquantes       : XX
    → 5 premiers IDs sans .jpg : ['XXXXXX', 'XXXXXX', ...]

────────────────────────────────────────────────────────────
  TEXTES (.txt)
    Attendus         : XXX
    Présents         : XXX
    Taux complétion  : XX.X %
    Manquants        : XX
    → 5 premiers IDs sans .txt : ['XXXXXX', 'XXXXXX', ...]

────────────────────────────────────────────────────────────
  COHÉRENCE CROISÉE
    IDs avec image mais sans texte : XX
    IDs avec texte mais sans image : XX

  RÉSUMÉ
    Images : XXX/XXX — XX.X %
    Textes : XXX/XXX — XX.X %

  Statut global : ✅ BRONZE LAYER PRÊT
════════════════════════════════════════════════════════════
```

**Métriques clés à renseigner :**

| Métrique | Valeur |
|---|---|
| Annonces Élysée (référence) | *À compléter* |
| Images téléchargées | *À compléter* |
| Taux de réussite images | *À compléter* |
| Fichiers texte générés | *À compléter* |
| Taux de réussite textes | *À compléter* |
| Erreurs totales loggées | *À compléter* |

---

## 5. Analyse des Pertes

M�me avec un pipeline robuste, un taux de réussite inférieur à 100 % est
**attendu et normal** dans tout projet d'ingestion à grande échelle.
Voici les causes techniques identifiées pour expliquer la déperdition :

### 5.1 Liens expirés — Erreur HTTP 404

La colonne `picture_url` de `listings.csv` pointe vers le CDN Airbnb
(`a0.muscache.com`). Or l'extraction Inside Airbnb date du **12 septembre 2025** :
depuis cette date, des hôtes ont modifié, supprimé ou mis à jour leurs annonces,
entraînant l'expiration des URLs de photos correspondantes. Ces liens morts
représentent généralement **la première source de déperdition** dans ce type
de pipeline.

### 5.2 Blocage anti-bot — Erreurs HTTP 403 / 429

Malgré le User-Agent déclaratif et le rate limiting intégré au script, le CDN
peut identifier le trafic automatisé par empreinte réseau, fréquence de requêtes
ou géolocalisation de l'IP. Une erreur 429 (*Too Many Requests*) signale que le
serveur a temporairement bloqué l'adresse IP. Ces occurrences sont loggées et
les IDs concernés peuvent être relancés ultérieurement grâce à l'idempotence
du script.

### 5.3 Timeouts réseau

Une connexion instable ou une latence élevée peut provoquer l'expiration des
requêtes (seuil fixé à **10 secondes**). Ces erreurs sont transientes : un simple
re-lancement du script récupère les IDs manquants sans écraser ce qui a déjà
été téléchargé.

### 5.4 Données corrompues dans le CSV

Certaines lignes de `listings.csv` contiennent des valeurs `NaN` ou des URLs
malformées dans la colonne `picture_url`. Ces entrées sont exclues en amont
par le `dropna()` et ne sont pas comptabilisées dans les attendus, ce qui
maintient la cohérence entre comptage théorique et réel.

### 5.5 Commentaires vides dans reviews.csv

Pour les textes, certains `listing_id` du périmètre Élysée n'ont aucun
commentaire associé dans `reviews.csv`, ou leurs commentaires sont vides après
nettoyage. Ces annonces sont correctement exclues du comptage théorique des
fichiers `.txt` attendus.

> **Seuil d'acceptabilité :** un taux de complétion **≥ 90 %** est considéré
> comme satisfaisant pour une Zone Bronze. Les IDs orphelins sont documentés
> dans le rapport du Sanity Check et pourront faire l'objet d'un traitement
> de complétion en Zone Silver lors de la prochaine phase.

---

*📁 ImmoVision 360 — Chapitre 3/6 | Zone Bronze Data Lake | Avril 2026*
