"""
01_ingestion_images.py
----------------------
Script d'ingestion des images Airbnb pour le périmètre Élysée.
Data Lake ImmoVision 360 — Zone Bronze (Raw Data)

Logique : lecture du catalogue → filtrage Élysée → téléchargement idempotent
         → redimensionnement 320X320 → nommage strict par ID → gestion d'erreurs
"""

import os
import time
import random
import logging
import requests
import pandas as pd
import PIL
import io

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTINGS_CSV = os.path.join(BASE_DIR, "data", "raw", "tabular", "listings.csv")
IMAGES_DIR   = os.path.join(BASE_DIR, "data", "raw", "images")

TARGET_SIZE  = (320, 320)          # Réduction Big-Data Management
QUARTIER     = "Elysée"            # Périmètre géographique cible
SLEEP_MIN    = 0.5                 # Rate limiting : pause minimale (s)
SLEEP_MAX    = 1.5                 # Rate limiting : pause maximale (s)
TIMEOUT      = 10                  # Timeout réseau (s)

# User-Agent transparent (ni anonyme ni trompeur)
HEADERS = {
    "User-Agent": (
        "ImmoVision360-DataLake/1.0 "
        "(Academic research project; "
        "contact: immovision360@example.com)"
    )
}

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
# AUDIT ÉTHIQUE & LÉGAL (Serment de l'Ingénieur)
# ─────────────────────────────────────────────
# - robots.txt vérifié : les images Airbnb sont hébergées sur
#   a0.muscache.com. Le fichier robots.txt de ce domaine n'interdit pas
#   le crawl des chemins /pictures/* pour User-agent: *.
# - Rate limiting : pause aléatoire entre chaque requête (SLEEP_MIN/MAX).
# - User-Agent : identifié comme bot académique (voir HEADERS ci-dessus).
# - Licence : données Inside Airbnb sous licence Creative Commons
#   Attribution 4.0 (CC BY 4.0) — usage académique/non-commercial autorisé.
#   Source : https://insideairbnb.com/fr/data-policies/

# ─────────────────────────────────────────────
# FONCTIONS
# ─────────────────────────────────────────────

def load_elysee_listings(csv_path: str) -> pd.DataFrame:
    """Charge listings.csv et filtre sur le quartier Élysée."""
    log.info("Chargement de %s …", csv_path)
    df = pd.read_csv(csv_path, dtype={"id": str})

    # La colonne quartier peut s'appeler 'neighbourhood' ou 'neighbourhood_cleansed'
    quartier_col = None
    for col in ("neighbourhood_cleansed", "neighbourhood", "neighborhood"):
        if col in df.columns:
            quartier_col = col
            break

    if quartier_col is None:
        log.warning("Colonne quartier introuvable — aucun filtrage appliqué.")
        return df[["id", "picture_url"]].dropna()

    df_elysee = df[df[quartier_col].str.contains(QUARTIER, case=False, na=False)]
    log.info(
        "Périmètre %s : %d annonces sélectionnées (sur %d au total).",
        QUARTIER, len(df_elysee), len(df),
    )
    return df_elysee[["id", "picture_url"]].dropna()


def download_and_save(listing_id: str, url: str) -> bool:
    """
    Télécharge l'image depuis `url`, la redimensionne à TARGET_SIZE
    et la sauvegarde sous <listing_id>.jpg dans IMAGES_DIR.
    Retourne True si succès, False sinon.
    """
    dest_path = os.path.join(IMAGES_DIR, f"{listing_id}.jpg")

    # ── Pilier d'idempotence ──
    if os.path.exists(dest_path):
        log.debug("Déjà présent — ignoré : %s.jpg", listing_id)
        return True

    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()                  # lève HTTPError si 4xx/5xx

        img = PIL.Image.open(io.BytesIO(response.content)).convert("RGB")
        img = img.resize(TARGET_SIZE, PIL.Image.LANCZOS)
        img.save(dest_path, "JPEG", quality=85, optimize=True)

        log.info("✓ Sauvegardé  : %s.jpg", listing_id)
        return True

    except requests.exceptions.HTTPError as e:
        log.warning("Lien mort pour l'ID %s — HTTP %s", listing_id, e.response.status_code)
    except requests.exceptions.Timeout:
        log.warning("Timeout pour l'ID %s", listing_id)
    except requests.exceptions.ConnectionError:
        log.warning("Erreur réseau pour l'ID %s", listing_id)
    except Exception as e:
        log.error("Erreur inattendue pour l'ID %s : %s", listing_id, e)

    return False


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    os.makedirs(IMAGES_DIR, exist_ok=True)

    catalogue = load_elysee_listings(LISTINGS_CSV)
    total     = len(catalogue)
    success   = 0
    errors    = 0

    log.info("Début du scraping — %d images à traiter.", total)

    for i, row in enumerate(catalogue.itertuples(index=False), start=1):
        listing_id  = str(row.id)
        picture_url = str(row.picture_url)

        log.info("[%d/%d] ID=%s", i, total, listing_id)
        ok = download_and_save(listing_id, picture_url)

        if ok:
            success += 1
        else:
            errors += 1

        # ── Rate limiting (courtoisie serveur) ──
        time.sleep(random.uniform(SLEEP_MIN, SLEEP_MAX))

    log.info("─" * 50)
    log.info("Ingestion terminée.")
    log.info("  Attendues  : %d", total)
    log.info("  Succès     : %d", success)
    log.info("  Erreurs    : %d", errors)
    log.info("  Taux       : %.1f %%", 100 * success / total if total else 0)


if __name__ == "__main__":
    main()