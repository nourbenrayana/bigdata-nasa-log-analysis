
import gzip
import shutil
from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

DATA_DIR = Path(__file__).parent / "data"

FILES = [
    "NASA_access_log_Jul95",
    "NASA_access_log_Aug95"
]

# ==========================================
# 1. DECOMPRESSION
# ==========================================

def decompress_file(filename):
    """Décompresse un fichier .gz si le fichier normal n'existe pas."""

    compressed = DATA_DIR / f"{filename}.gz"
    destination = DATA_DIR / filename

    if destination.exists():
        print(f"[OK] Fichier déjà décompressé : {filename}")
        return destination

    if not compressed.exists():
        raise FileNotFoundError(f"Fichier introuvable : {compressed}")

    print(f"Décompression de {compressed.name}...")

    with gzip.open(compressed, "rb") as source:
        with open(destination, "wb") as target:
            shutil.copyfileobj(source, target)

    print(f"[OK] Décompression terminée : {destination.name}")

    return destination


# ==========================================
# 2. VERIFICATION DES FICHIERS
# ==========================================

def verify_files():
    """Vérifie la présence des fichiers NASA."""

    print("\n========== VERIFICATION DES DONNEES ==========")

    paths = []

    for filename in FILES:
        path = decompress_file(filename)

        size_mb = path.stat().st_size / (1024 * 1024)

        print(f"{filename} : {size_mb:.2f} Mo")

        paths.append(path)

    return paths


# ==========================================
# 3. FUSION DES LOGS
# ==========================================

def merge_logs(paths):
    """Fusionne juillet et août dans un seul fichier."""

    output = DATA_DIR / "NASA_access_log_Jul_Aug95"

    print("\nFusion des fichiers...")

    with open(output, "wb") as destination:
        for path in paths:
            print(f"Ajout de {path.name}")

            with open(path, "rb") as source:
                shutil.copyfileobj(source, destination)

    size_mb = output.stat().st_size / (1024 * 1024)

    print(f"\n[OK] Fichier fusionné : {output.name}")
    print(f"Taille totale : {size_mb:.2f} Mo")

    return output


# ==========================================
# 4. PROGRAMME PRINCIPAL
# ==========================================

if __name__ == "__main__":

    paths = verify_files()

    merged_file = merge_logs(paths)

    print("\n========== PREPARATION TERMINEE ==========")
    print(f"Fichier disponible : {merged_file}")
