# Dockerfile para Apache Spark 3.5.0 com suporte a S3/MinIO
# ===========================================================
# Adiciona os JARs necessários para leitura de S3-compatible storage (MinIO):
#   - hadoop-aws: implementação do FileSystem S3A
#   - aws-java-sdk-bundle: cliente AWS SDK usado pelo hadoop-aws
#
# Versões alinhadas com o hadoop-client-runtime já presente na imagem (3.3.4)
FROM apache/spark:3.5.0

USER root

RUN curl -fSL -o /opt/spark/jars/hadoop-aws-3.3.4.jar \
        https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.3.4/hadoop-aws-3.3.4.jar \
    && curl -fSL -o /opt/spark/jars/aws-java-sdk-bundle-1.12.262.jar \
        https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/1.12.262/aws-java-sdk-bundle-1.12.262.jar

USER spark
