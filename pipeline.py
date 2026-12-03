"""Pipeline Spark d'analyse des logs web NASA (1995).

Usage, depuis le dossier projet5-bigdata :
    spark-submit pipeline.py                    # juillet 1995 (comportement historique)
    spark-submit pipeline.py --period aug95     # août 1995
    spark-submit pipeline.py --period all       # juillet, août et juillet + août

Pour chaque période, les cinq analyses sont écrites :
  - en CSV local   : <out>/<periode>/<analyse>.csv   (lus par l'interface web)
  - dans HDFS      : hdfs://namenode:9000/projet/resultats/<periode>/<analyse>
Options : --out DOSSIER (défaut : ./resultats)  --skip-hdfs (pas d'écriture HDFS)
"""
import argparse
import csv
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, count, desc, hour, regexp_extract, to_timestamp

HDFS_LOGS = "hdfs://namenode:9000/projet/logs"
HDFS_OUT = "hdfs://namenode:9000/projet/resultats"
PERIODS = {
    "jul95": f"{HDFS_LOGS}/NASA_access_log_Jul95",
    "aug95": f"{HDFS_LOGS}/NASA_access_log_Aug95",
    "jul_aug95": f"{HDFS_LOGS}/NASA_access_log_Jul_Aug95",
}

PATTERN_HOST = r'^(\S+)'
PATTERN_TS = r'\[(\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2})'
PATTERN_REQ = r'"(\S+)\s+(\S+)\s+\S+"'
PATTERN_STAT = r'"\s+(\d{3})\s'
PATTERN_SIZE = r'\s(\d+|-)\s*$'


def parse(raw):
    """Extrait les champs de chaque ligne et élimine les lignes mal formées."""
    logs = raw.select(
        regexp_extract("value", PATTERN_HOST, 1).alias("host"),
        regexp_extract("value", PATTERN_TS, 1).alias("timestamp"),
        regexp_extract("value", PATTERN_REQ, 1).alias("method"),
        regexp_extract("value", PATTERN_REQ, 2).alias("endpoint"),
        regexp_extract("value", PATTERN_STAT, 1).cast("int").alias("status"),
        regexp_extract("value", PATTERN_SIZE, 1).alias("size"),
    )
    return logs.filter((col("host") != "") & (col("endpoint") != "") & col("status").isNotNull())


def analyses(logs):
    """Les cinq indicateurs, dans l'ordre d'affichage."""
    timed = logs.withColumn("ts", to_timestamp("timestamp", "dd/MMM/yyyy:HH:mm:ss"))
    return {
        "top_pages": logs.groupBy("endpoint").agg(count("*").alias("nb_visites"))
                         .orderBy(desc("nb_visites")).limit(10),
        "status": logs.groupBy("status").agg(count("*").alias("nb_requetes"))
                      .orderBy(desc("nb_requetes")),
        "top_hosts": logs.groupBy("host").agg(count("*").alias("nb_requetes"))
                         .orderBy(desc("nb_requetes")).limit(10),
        "by_hour": timed.groupBy(hour("ts").alias("heure")).agg(count("*").alias("nb_requetes"))
                        .orderBy("heure"),
        "errors_404": logs.filter(col("status") == 404).groupBy("endpoint")
                          .agg(count("*").alias("nb_erreurs")).orderBy(desc("nb_erreurs")).limit(10),
    }


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def run_period(spark, period, out_dir, skip_hdfs):
    print("\n" + "=" * 55 + f"\nPERIODE : {period}\n" + "=" * 55)
    start = time.perf_counter()
    raw = spark.read.text(PERIODS[period])
    n_raw = raw.count()
    logs = parse(raw).cache()          # réutilisé par les cinq analyses
    n_ok = logs.count()
    print(f"Lignes brutes : {n_raw} | lignes valides : {n_ok} | écartées : {n_raw - n_ok}")

    for name, df in analyses(logs).items():
        print(f"\n========== {name.upper()} ==========")
        df.show(truncate=False)
        write_csv(out_dir / period / f"{name}.csv", df.columns, [list(r) for r in df.collect()])
        if not skip_hdfs:
            df.write.mode("overwrite").option("header", True).csv(f"{HDFS_OUT}/{period}/{name}")

    duration = round(time.perf_counter() - start, 2)
    write_csv(out_dir / period / "meta.csv", ["lignes_brutes", "lignes_valides", "lignes_ecartees", "duree_s"],
              [[n_raw, n_ok, n_raw - n_ok, duration]])
    logs.unpersist()
    print(f"\nPériode {period} terminée en {duration} s -> {out_dir / period}")


def main():
    ap = argparse.ArgumentParser(description="Analyse des logs NASA avec Spark")
    ap.add_argument("--period", choices=[*PERIODS, "all"], default="jul95")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "resultats")
    ap.add_argument("--skip-hdfs", action="store_true", help="n'écrit pas les résultats dans HDFS")
    args = ap.parse_args()

    spark = SparkSession.builder.appName("NASA_Web_Logs_Analysis").getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    for period in (PERIODS if args.period == "all" else [args.period]):
        run_period(spark, period, args.out, args.skip_hdfs)
    spark.stop()


if __name__ == "__main__":
    main()
