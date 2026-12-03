# Tableau de bord web – logs NASA 1995

Lit les CSV produits par le pipeline Spark (`../resultats/`) et les affiche dans une page interactive.

## Lancer en local
```bash
cd projet5-bigdata/webapp
pip install -r requirements.txt
python app.py          # http://localhost:5000
```
Autre dossier de résultats : `RESULTS_DIR=/chemin/vers/resultats python app.py`

## Lancer avec Docker
```bash
docker build -t nasa-dashboard webapp
docker run -p 5000:5000 -v "$(pwd)/resultats:/data/resultats:ro" nasa-dashboard
```

## Ajouter d'autres périodes
Les CSV à la racine de `resultats/` sont affichés comme « juillet 1995 ». Pour activer les autres boutons,
relancez `pipeline.py` avec un autre `input_path`, récupérez les CSV (`hdfs dfs -getmerge`) et rangez-les dans
`resultats/aug95/` ou `resultats/jul_aug95/` (mêmes noms : `status.csv`, `by_hour.csv`, `top_pages.csv`,
`top_hosts.csv`, `errors_404.csv`). Le bouton s'active tout seul.

## API
`/api/periods`, `/api/summary`, `/api/by_hour`, `/api/status`, `/api/top_pages`, `/api/top_hosts`,
`/api/errors_404` (paramètre `?period=jul95|aug95|jul_aug95`) et `/api/benchmark`.

Les graphiques utilisent Chart.js via CDN : une connexion internet est nécessaire au premier chargement.

## Fonctions de l'interface
Mode clair/sombre (mémorisé), navigation par sections, détail d'une heure au survol ou au clic, synthèse « À retenir »
générée à partir des données, signification des codes HTTP, filtres, export CSV de chaque tableau, bouton Actualiser
(relit les CSV sans redémarrer), bascule temps/débit pour le benchmark.

## Calculer les résultats de chaque période
```bash
spark-submit pipeline.py --period all     # jul95, aug95 et jul_aug95 (ou --period aug95)
```
Le nouveau `pipeline.py` écrit les CSV directement dans `resultats/<periode>/` : l'interface les détecte au clic sur
« Actualiser » et active les boutons de période. Dès que deux périodes existent, la section « Comparaison des
périodes » apparaît (part du trafic par heure et indicateurs côte à côte). Si le script tourne dans un conteneur,
copiez ensuite le dossier : `docker cp <conteneur>:/chemin/resultats ./resultats`.
