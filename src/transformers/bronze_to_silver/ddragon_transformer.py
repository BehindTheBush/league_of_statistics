import json

from pyspark.sql import SparkSession

from pyspark.sql.types import FloatType, IntegerType, StructType, StructField, StringType, ArrayType

def read_bronze_data(spark: SparkSession, path: str):
    """Lê os dados da camada bronze do MinIO.
    
    Args:
        spark: SparkSession configurada para acessar o MinIO.
        path: Caminho para os dados na camada bronze. Ex: "s3a://league-of-statistics/bronze/ddragon/patch=15.7.1/champions/_index.json"
        
    """
    lines = spark.sparkContext.textFile(path).collect()
    return json.loads("".join(lines))


CHAMPIONS_SCHEMA = StructType([
    StructField("id", StringType(), True),
    StructField("key", StringType(), True),
    StructField("name", StringType(), True),
    StructField("title", StringType(), True),
    StructField("tags", ArrayType(StringType()), True),
    StructField("partype", StringType(), True),
    StructField("info_attack", IntegerType(), True),
    StructField("info_defense", IntegerType(), True),
    StructField("info_magic", IntegerType(), True),
    StructField("info_difficulty", IntegerType(), True),
    StructField("stat_hp", FloatType(), True),
    StructField("stat_hpperlevel", FloatType(), True),
    StructField("stat_mp", FloatType(), True),
    StructField("stat_mpperlevel", FloatType(), True),
    StructField("stat_movespeed", FloatType(), True),
    StructField("stat_armor", FloatType(), True),
    StructField("stat_armorperlevel", FloatType(), True),
    StructField("stat_spellblock", FloatType(), True),
    StructField("stat_spellblockperlevel", FloatType(), True),
    StructField("stat_attackrange", FloatType(), True),
    StructField("stat_attackdamage", FloatType(), True),
    StructField("stat_attackdamageperlevel", FloatType(), True),
    StructField("stat_attackspeed", FloatType(), True),
    StructField("stat_attackspeedperlevel", FloatType(), True),
    StructField("patch", StringType(), True),
])
def transform_champiosn(spark: SparkSession, bucket:str, patch: str):
    """Transforma os dados dos campeões da camada bronze para a camada silver.
    
    Args:
        spark: SparkSession configurada para acessar o MinIO.
        bucket: Nome do bucket onde os dados estão armazenados. Ex: "league-of-statistics"
        patch: Versão do patch a ser processada. Ex: "15.7.1"
    """
    bronze_path = f"s3a://{bucket}/bronze/ddragon/patch={patch}/champions/_index.json"
    silver_path = f"s3a://{bucket}/silver/ddragon/patch={patch}/champions/dim_champions"
    
    champions_data = read_bronze_data(spark, bronze_path)
    
    rows = []
    for champ in champions_data["data"].values():
        info = champ.get("info", {})
        stats = champ.get("stats", {})

        rows.append({
            "id": champ["id"],
            "key": champ["key"],
            "name": champ["name"],
            "title": champ.get("title", ""),
            "tags": champ.get("tags", []),
            "partype": champ.get("partype", ""),
            "info_attack": int(info.get("attack", 0)),
            "info_defense": int(info.get("defense", 0)),
            "info_magic": int(info.get("magic", 0)),
            "info_difficulty": int(info.get("difficulty", 0)),
            "stat_hp": float(stats.get("hp", 0)),
            "stat_hpperlevel": float(stats.get("hpperlevel", 0)),
            "stat_mp": float(stats.get("mp", 0)),
            "stat_mpperlevel": float(stats.get("mpperlevel", 0)),
            "stat_movespeed": float(stats.get("movespeed", 0)),
            "stat_armor": float(stats.get("armor", 0)),
            "stat_armorperlevel": float(stats.get("armorperlevel", 0)),
            "stat_spellblock": float(stats.get("spellblock", 0)),
            "stat_spellblockperlevel": float(stats.get("spellblockperlevel", 0)),
            "stat_attackrange": float(stats.get("attackrange", 0)),
            "stat_attackdamage": float(stats.get("attackdamage", 0)),
            "stat_attackdamageperlevel": float(stats.get("attackdamageperlevel", 0)),
            "stat_attackspeed": float(stats.get("attackspeed", 0)),
            "stat_attackspeedperlevel": float(stats.get("attackspeedperlevel", 0)),
            "patch": patch,
        })

    df = spark.createDataFrame(rows, schema=CHAMPIONS_SCHEMA)
    df.write.mode("overwrite").parquet(silver_path)
    print(f"[dim_champions] patch={patch} → {df.count()} rows → {silver_path}")