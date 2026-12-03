
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    regexp_extract,
    col,
    count,
    desc,
    hour,
    to_timestamp
)

from pathlib import Path
import time
import csv

# ==========================================
# 1. CONFIGURATION
# ==========================================

DATASETS = {
    "Juillet 1995":
        "hdfs://namenode:9000/projet/logs/NASA_access_log_Jul95",

    "Aout 1995":
        "hdfs://namenode:9000/projet/logs/NASA_access_log_Aug95",

    "Juillet + Aout":
        "hdfs://namenode:9000/projet/logs/NASA_access_log_Jul_Aug95"
}

RESULT_DIR = Path(__file__).parent / "resultats"
RESULT_DIR.mkdir(exist_ok=True)

RESULT_FILE = RESULT_DIR / "benchmark.csv"


# ==========================================
# 2. CREATION DE LA SESSION SPARK
# ==========================================

spark = SparkSession.builder \
    .appName("NASA_BigData_Benchmark") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")


# ==========================================
# 3. FONCTION DE BENCHMARK
# ==========================================

def benchmark_dataset(name, input_path):

    print("\n" + "=" * 55)
    print(f"BENCHMARK : {name}")
    print("=" * 55)

    total_start = time.perf_counter()

    # --------------------------------------
    # A. Lecture des données
    # --------------------------------------

    start = time.perf_counter()

    raw = spark.read.text(input_path)

    raw_count = raw.count()

    read_time = time.perf_counter() - start

    print(f"Lignes brutes : {raw_count}")
    print(f"Temps de lecture : {read_time:.3f} secondes")

    # --------------------------------------
    # B. Parsing et nettoyage
    # --------------------------------------

    start = time.perf_counter()

    pattern_host = r'^(\S+)'
    pattern_ts = r'\[(\d{2}/\w{3}/\d{4}:\d{2}:\d{2}:\d{2})'
    pattern_req = r'"(\S+)\s+(\S+)\s+\S+"'
    pattern_stat = r'"\s+(\d{3})\s'
    pattern_size = r'\s(\d+|-)\s*$'

    logs = raw.select(
        regexp_extract("value", pattern_host, 1).alias("host"),
        regexp_extract("value", pattern_ts, 1).alias("timestamp"),
        regexp_extract("value", pattern_req, 1).alias("method"),
        regexp_extract("value", pattern_req, 2).alias("endpoint"),
        regexp_extract("value", pattern_stat, 1).cast("int").alias("status"),
        regexp_extract("value", pattern_size, 1).alias("size")
    )

    logs = logs.filter(
        (col("host") != "") &
        (col("endpoint") != "") &
        (col("status").isNotNull())
    )

    logs.cache()

    valid_count = logs.count()

    parsing_time = time.perf_counter() - start

    print(f"Logs valides : {valid_count}")
    print(f"Temps de parsing : {parsing_time:.3f} secondes")

    # --------------------------------------
    # C. Agrégations
    # --------------------------------------

    start = time.perf_counter()

    # Top 10 des pages
    logs.groupBy("endpoint") \
        .agg(count("*").alias("nb_visites")) \
        .orderBy(desc("nb_visites")) \
        .limit(10).count()

    # Répartition des codes HTTP
    logs.groupBy("status") \
        .agg(count("*").alias("nb_requetes")) \
        .count()

    # Top 10 des hôtes
    logs.groupBy("host") \
        .agg(count("*").alias("nb_requetes")) \
        .orderBy(desc("nb_requetes")) \
        .limit(10).count()

    # Trafic par heure
    logs.withColumn(
        "ts",
        to_timestamp("timestamp", "dd/MMM/yyyy:HH:mm:ss")
    ).groupBy(
        hour("ts").alias("heure")
    ).agg(
        count("*").alias("nb_requetes")
    ).count()

    # Erreurs 404
    logs.filter(
        col("status") == 404
    ).groupBy("endpoint").agg(
        count("*").alias("nb_erreurs")
    ).orderBy(
        desc("nb_erreurs")
    ).limit(10).count()

    aggregation_time = time.perf_counter() - start

    print(f"Temps des agrégations : {aggregation_time:.3f} secondes")

    # --------------------------------------
    # D. Calcul des performances
    # --------------------------------------

    total_time = time.perf_counter() - total_start

    throughput = (
        valid_count / total_time
        if total_time > 0 else 0
    )

    print(f"Temps total : {total_time:.3f} secondes")
    print(f"Débit : {throughput:.2f} lignes/seconde")

    logs.unpersist()

    return {
        "dataset": name,
        "lignes_brutes": raw_count,
        "lignes_valides": valid_count,
        "temps_lecture_s": round(read_time, 3),
        "temps_parsing_s": round(parsing_time, 3),
        "temps_agregations_s": round(aggregation_time, 3),
        "temps_total_s": round(total_time, 3),
        "debit_lignes_seconde": round(throughput, 2)
    }


# ==========================================
# 4. EXECUTION DES EXPERIENCES
# ==========================================

if __name__ == "__main__":

    results = []

    try:
        for name, path in DATASETS.items():

            result = benchmark_dataset(name, path)

            results.append(result)

        # ----------------------------------
        # 5. SAUVEGARDE DES RESULTATS
        # ----------------------------------

        with open(
            RESULT_FILE,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=results[0].keys()
            )

            writer.writeheader()
            writer.writerows(results)

        print("\n" + "=" * 55)
        print("BENCHMARK TERMINE")
        print("=" * 55)

        for result in results:
            print(result)

        print(f"\nRésultats sauvegardés dans : {RESULT_FILE}")

    finally:
        spark.stop()
