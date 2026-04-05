"""
02_ingestion_textes.py
----------------------
Script d'ingestion des textes (reviews) Airbnb pour le périmètre Élysée.
Data Lake ImmoVision 360 — Zone Bronze (Raw Data)

Logique : filtrage Élysée via listings.csv → jointure reviews.csv
         → nettoyage HTML → regroupement par annonce
         → écriture <ID>.txt → idempotence → robustesse totale
"""

import os
import re
import logging
import argparse
import pandas as pd

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
BASE_DIR      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTINGS_CSV  = os.path.join(BASE_DIR, "data", "raw", "tabular", "listings.csv")
REVIEWS_CSV   = os.path.join(BASE_DIR, "data", "raw", "tabular", "reviews.csv")
TEXTS_DIR     = os.path.join(BASE_DIR, "data", "raw", "texts")

QUARTIER      = "Elysée"           # Périmètre géographique cible
ENCODING      = "utf-8"            # Conserver toutes les langues

# ─────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# FONCTIONS
# ─────────────────────────────────────────────

def get_elysee_ids(listings_path: str) -> set:
    """Retourne l'ensemble des IDs d'annonces du périmètre Élysée."""
    df = pd.read_csv(listings_path, dtype={"id": str})

    quartier_col = None
    for col in ("neighbourhood_cleansed", "neighbourhood", "neighborhood"):
        if col in df.columns:
            quartier_col = col
            break

    if quartier_col is None:
        log.warning("Colonne quartier introuvable — tous les IDs retenus.")
        return set(df["id"].dropna().astype(str))

    ids = set(
        df.loc[
            df[quartier_col].str.contains(QUARTIER, case=False, na=False),
            "id"
        ].astype(str)
    )
    log.info("Périmètre %s : %d IDs référence extraits.", QUARTIER, len(ids))
    return ids


def clean_text(raw: str) -> str:
    """Nettoyage léger : suppression des balises HTML, normalisation des espaces."""
    if not isinstance(raw, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", raw)     # retire toutes les balises HTML
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_corpus(reviews_path: str, elysee_ids: set) -> dict:
    """
    Charge reviews.csv, filtre sur elysee_ids, nettoie les textes et
    regroupe les commentaires par listing_id.
    Retourne un dict {listing_id: [commentaire1, commentaire2, …]}.
    """
    log.info("Chargement de %s …", reviews_path)

    # Détection souple de la colonne texte
    df = pd.read_csv(reviews_path, dtype={"listing_id": str}, low_memory=False)

    comment_col = None
    for col in ("comments", "comment", "text", "review"):
        if col in df.columns:
            comment_col = col
            break

    if comment_col is None:
        log.error("Aucune colonne texte trouvée dans reviews.csv. Colonnes dispo : %s", list(df.columns))
        return {}

    # Filtrage périmètre Élysée
    df = df[df["listing_id"].isin(elysee_ids)][["listing_id", comment_col]].copy()
    log.info("%d commentaires retenus pour le périmètre Élysée.", len(df))

    corpus = {}
    for _, row in df.iterrows():
        try:
            lid   = str(row["listing_id"])
            texte = clean_text(row[comment_col])
            if texte:
                corpus.setdefault(lid, []).append(texte)
        except Exception as e:
            log.warning("Ligne corrompue ignorée : %s", e)

    log.info("Corpus construit : %d annonces avec au moins un commentaire.", len(corpus))
    return corpus


def write_txt_files(corpus: dict, overwrite: bool = False) -> tuple:
    """
    Écrit un fichier <ID>.txt par annonce dans TEXTS_DIR.
    Retourne (nb_ecrits, nb_ignores, nb_erreurs).
    """
    os.makedirs(TEXTS_DIR, exist_ok=True)
    ecrits = ignores = erreurs = 0

    for listing_id, commentaires in corpus.items():
        dest = os.path.join(TEXTS_DIR, f"{listing_id}.txt")

        # ── Idempotence ──
        if os.path.exists(dest) and not overwrite:
            log.debug("Déjà présent — ignoré : %s.txt", listing_id)
            ignores += 1
            continue

        try:
            with open(dest, "w", encoding=ENCODING) as f:
                f.write(f"Commentaires pour l'annonce {listing_id}:\n\n")
                for avis in commentaires:
                    f.write(f"• {avis}\n\n")
            log.info("✓ Écrit : %s.txt (%d avis)", listing_id, len(commentaires))
            ecrits += 1
        except Exception as e:
            log.error("Impossible d'écrire %s.txt : %s", listing_id, e)
            erreurs += 1

    return ecrits, ignores, erreurs


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Ingestion textes — ImmoVision 360")
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Régénère les fichiers .txt même s'ils existent déjà."
    )
    args = parser.parse_args()

    elysee_ids = get_elysee_ids(LISTINGS_CSV)
    corpus     = build_corpus(REVIEWS_CSV, elysee_ids)
    ecrits, ignores, erreurs = write_txt_files(corpus, overwrite=args.overwrite)

    log.info("─" * 50)
    log.info("Ingestion textes terminée.")
    log.info("  Annonces avec avis  : %d", len(corpus))
    log.info("  Fichiers écrits     : %d", ecrits)
    log.info("  Fichiers ignorés    : %d  (idempotence — utiliser --overwrite)", ignores)
    log.info("  Erreurs             : %d", erreurs)
    taux = 100 * ecrits / len(corpus) if corpus else 0
    log.info("  Taux de réussite    : %.1f %%", taux)


if __name__ == "__main__":
    main()