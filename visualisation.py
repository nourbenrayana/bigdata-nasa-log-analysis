
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Dossier contenant les fichiers CSV
DOSSIER = Path("resultats")

# Dossier où enregistrer les graphiques
DOSSIER_FIGURES = DOSSIER / "figures"
DOSSIER_FIGURES.mkdir(parents=True, exist_ok=True)


# Fonction pour enregistrer chaque graphique
def sauvegarder(nom):
    plt.tight_layout()
    plt.savefig(DOSSIER_FIGURES / nom, dpi=300, bbox_inches="tight")
    plt.show()
    plt.close()


# ==========================================
# 1. TOP 10 DES PAGES LES PLUS VISITEES
# ==========================================

df_pages = pd.read_csv(DOSSIER / "top_pages.csv")

plt.figure(figsize=(11, 6))
plt.barh(df_pages["endpoint"], df_pages["nb_visites"])
plt.xlabel("Nombre de visites")
plt.ylabel("Pages")
plt.title("Top 10 des pages les plus visitées")
plt.gca().invert_yaxis()
sauvegarder("top_pages.png")


# ==========================================
# 2. REPARTITION DES CODES HTTP
# ==========================================

df_status = pd.read_csv(DOSSIER / "status.csv")

plt.figure(figsize=(9, 6))
plt.bar(df_status["status"].astype(str), df_status["nb_requetes"])
plt.xlabel("Code HTTP")
plt.ylabel("Nombre de requêtes")
plt.title("Répartition des codes HTTP")
sauvegarder("status_http.png")


# ==========================================
# 3. TOP 10 DES HOTES LES PLUS ACTIFS
# ==========================================

df_hosts = pd.read_csv(DOSSIER / "top_hosts.csv")

plt.figure(figsize=(11, 6))
plt.barh(df_hosts["host"], df_hosts["nb_requetes"])
plt.xlabel("Nombre de requêtes")
plt.ylabel("Hôtes")
plt.title("Top 10 des hôtes les plus actifs")
plt.gca().invert_yaxis()
sauvegarder("top_hosts.png")


# ==========================================
# 4. NOMBRE DE REQUETES PAR HEURE
# ==========================================

df_heures = pd.read_csv(DOSSIER / "by_hour.csv")
df_heures = df_heures.sort_values("heure")

plt.figure(figsize=(11, 6))
plt.plot(
    df_heures["heure"],
    df_heures["nb_requetes"],
    marker="o"
)
plt.xticks(range(24))
plt.xlabel("Heure de la journée")
plt.ylabel("Nombre de requêtes")
plt.title("Évolution du trafic selon l'heure")
plt.grid(True)
sauvegarder("trafic_par_heure.png")


# ==========================================
# 5. TOP 10 DES ERREURS 404
# ==========================================

df_erreurs = pd.read_csv(DOSSIER / "errors_404.csv")

plt.figure(figsize=(11, 6))
plt.barh(df_erreurs["endpoint"], df_erreurs["nb_erreurs"])
plt.xlabel("Nombre d'erreurs 404")
plt.ylabel("Pages")
plt.title("Top 10 des ressources générant des erreurs 404")
plt.gca().invert_yaxis()
sauvegarder("errors_404.png")


print("\nLes 5 graphiques ont été créés avec succès !")
print("Emplacement :", DOSSIER_FIGURES.resolve())
