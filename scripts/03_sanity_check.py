"""
03_sanity_check.py
------------------
Audit qualité du Data Lake ImmoVision 360 — Zone Bronze.

Vérifie la complétude des deux bras multimodaux (images & textes)
par rapport au périmètre de référence Élysée.
"""

import os
import logging
import pandas as pd

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTINGS_CSV = os.path.join(BASE_DIR, "data", "raw", "tabular", "listings.csv")
REVIEWS_CSV  = os.path.join(BASE_DIR, "data", "raw", "tabular", "reviews.csv")
IMAGES_DIR   = os.path.join(BASE_DIR, "data", "raw", "images")
TEXTS_DIR    = os.path.join(BASE_DIR, "data", "raw", "texts")

QUARTIER     = "Elysée"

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

def get_reference_ids(listings_path: str) -> set:
    """IDs Élysée depuis listings.csv (même logique que les scripts 1 & 2)."""
    df = pd.read_csv(listings_path, dtype={"id": str})

    quartier_col = None
    for col in ("neighbourhood_cleansed", "neighbourhood", "neighborhood"):
        if col in df.columns:
            quartier_col = col
            break

    if quartier_col is None:
        log.warning("Colonne quartier introuvable.")
        return set(df["id"].dropna().astype(str))

    ids = set(
        df.loc[
            df[quartier_col].str.contains(QUARTIER, case=False, na=False),
            "id"
        ].astype(str)
    )
    return ids


def get_ids_with_reviews(reviews_path: str, reference_ids: set) -> set:
    """IDs Élysée ayant au moins un commentaire dans reviews.csv."""
    df = pd.read_csv(reviews_path, dtype={"listing_id": str}, low_memory=False)
    comment_col = next(
        (c for c in ("comments", "comment", "text", "review") if c in df.columns),
        None
    )
    if comment_col is None:
        log.warning("Colonne commentaire introuvable — tous les IDs supposés avec avis.")
        return reference_ids

    df = df[df["listing_id"].isin(reference_ids)]
    df = df[df[comment_col].notna() & (df[comment_col].str.strip() != "")]
    return set(df["listing_id"].astype(str))


def scan_dir(directory: str, extension: str) -> set:
    """Retourne l'ensemble des IDs (sans extension) présents dans le dossier."""
    if not os.path.isdir(directory):
        return set()
    return {
        os.path.splitext(f)[0]
        for f in os.listdir(directory)
        if f.endswith(extension)
    }


def print_separator(char="─", width=60):
    print(char * width)


def audit_arm(arm_name: str, expected_ids: set, present_ids: set, n_orphans: int = 5):
    """Affiche le rapport d'un bras (images ou textes)."""
    expected  = len(expected_ids)
    present   = len(present_ids)
    missing   = expected_ids - present_ids
    extra     = present_ids - expected_ids
    taux      = 100 * present / expected if expected else 0

    print(f"\n  {arm_name}")
    print(f"    Attendus        : {expected}")
    print(f"    Présents        : {present}")
    print(f"    Taux complétion : {taux:.1f} %")
    print(f"    Manquants       : {len(missing)}")
    if missing:
        sample = sorted(missing)[:n_orphans]
        print(f"    → {n_orphans} premiers IDs sans fichier : {sample}")
    if extra:
        print(f"    Fichiers orphelins (non attendus) : {len(extra)}")
    return missing, extra


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print_separator("═")
    print("  SANITY CHECK — ImmoVision 360 Data Lake")
    print("  Zone Bronze | Périmètre : Élysée")
    print_separator("═")

    # 1. Référence commune
    ref_ids = get_reference_ids(LISTINGS_CSV)
    print(f"\n  Annonces de référence (Élysée) : {len(ref_ids)}")

    # IDs attendus pour textes = IDs ayant au moins un avis
    ids_with_reviews = get_ids_with_reviews(REVIEWS_CSV, ref_ids)

    # 2. Scan physique
    present_images = scan_dir(IMAGES_DIR, ".jpg")
    present_texts  = scan_dir(TEXTS_DIR,  ".txt")

    # 3. Audit images
    print_separator()
    missing_img, extra_img = audit_arm(
        "IMAGES (.jpg)", ref_ids, present_images
    )

    # 4. Audit textes
    print_separator()
    missing_txt, extra_txt = audit_arm(
        "TEXTES (.txt)", ids_with_reviews, present_texts
    )

    # 5. Cohérence croisée (avancé)
    print_separator()
    print("\n  COHÉRENCE CROISÉE")
    img_sans_txt = present_images - present_texts - missing_txt
    txt_sans_img = present_texts  - present_images - missing_img
    print(f"    IDs avec image mais sans texte : {len(img_sans_txt)}")
    if img_sans_txt:
        print(f"    → Exemples : {sorted(img_sans_txt)[:5]}")
    print(f"    IDs avec texte mais sans image : {len(txt_sans_img)}")
    if txt_sans_img:
        print(f"    → Exemples : {sorted(txt_sans_img)[:5]}")

    # 6. Résumé final
    print_separator("═")
    print("\n  RÉSUMÉ")
    taux_img = 100 * len(present_images) / len(ref_ids) if ref_ids else 0
    taux_txt = 100 * len(present_texts)  / len(ids_with_reviews) if ids_with_reviews else 0
    print(f"    Images : {len(present_images)}/{len(ref_ids)} — {taux_img:.1f} %")
    print(f"    Textes : {len(present_texts)}/{len(ids_with_reviews)} — {taux_txt:.1f} %")
    statut = "✅ BRONZE LAYER PRÊT" if (taux_img >= 90 and taux_txt >= 90) else "⚠️  INGESTION INCOMPLÈTE"
    print(f"\n  Statut global : {statut}")
    print_separator("═")


if __name__ == "__main__":
    main()