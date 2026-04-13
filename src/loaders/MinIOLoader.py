"""MinIO Loader para upload de dados ao Data Lake."""

import io
import json
import os

import pandas as pd
from minio import Minio


class MinIOLoader:
    """Cliente para upload de dados ao MinIO (S3-compatible storage).

    Gerencia conexão e operações de escrita no bucket do Data Lake.
    Credenciais podem ser passadas diretamente ou via variáveis de ambiente.

    Attributes:
        endpoint: URL do servidor MinIO (ex: "localhost:9000").
        bucket_name: Nome do bucket para armazenamento.
        client: Instância do cliente Minio.

    Example:
        >>> loader = MinIOLoader(
        ...     endpoint="localhost:9000",
        ...     access_key="admin",
        ...     secret_key="admin123"
        ... )
        >>> loader.upload_json({"key": "value"}, "bronze/data.json")
    """

    def __init__(
        self,
        endpoint: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        secure: bool = False,
        conn_id: str = "minio_s3",
        bucket_name: str = "league-of-statistics",
    ):
        """Inicializa o MinIOLoader com credenciais.

        Args:
            endpoint: URL do servidor MinIO. Fallback: env MINIO_ENDPOINT.
            access_key: Chave de acesso. Fallback: env MINIO_ACCESS_KEY.
            secret_key: Chave secreta. Fallback: env MINIO_SECRET_KEY.
            secure: Se True, usa HTTPS. Default: False.
            conn_id: ID da connection no Airflow (para uso futuro).
            bucket_name: Nome do bucket. Default: "league-of-statistics".

        Raises:
            ValueError: Se credenciais não forem fornecidas nem encontradas em env vars.
        """
        endpoint = endpoint or os.getenv("MINIO_ENDPOINT")
        access_key = access_key or os.getenv("MINIO_ACCESS_KEY")
        secret_key = secret_key or os.getenv("MINIO_SECRET_KEY")

        if not all([endpoint, access_key, secret_key]):
            raise ValueError(
                "MinIO credentials not found. "
                "Provide them as arguments or set MINIO_ENDPOINT, MINIO_ACCESS_KEY, MINIO_SECRET_KEY env vars."
            )

        self.endpoint = endpoint
        self.access_key = access_key
        self.secret_key = secret_key
        self.secure = secure
        self.conn_id = conn_id
        self.bucket_name = bucket_name

        self.__ensure_bucket_exists()

        self.client = Minio(
            endpoint=self.endpoint,
            access_key=self.access_key,
            secret_key=self.secret_key,
            secure=self.secure,
        )

    def __ensure_bucket_exists(self):
        """Verifica se o bucket existe e o cria se necessário."""
        if not self.client.bucket_exists(self.bucket_name):
            self.client.make_bucket(self.bucket_name)
            print(f"Bucket '{self.bucket_name}' created.")
        else:
            print(f"Bucket '{self.bucket_name}' already exists.")

    def show_config(self):
        """Exibe a configuração atual do loader (sem expor secret_key)."""
        print(
            {
                "endpoint": self.endpoint,
                "access_key": self.access_key,
                "secret_key": "***",
                "secure": self.secure,
                "conn_id": self.conn_id,
                "bucket_name": self.bucket_name,
            }
        )

    def upload_local_file(self, file_path: str, object_name: str):
        """Faz upload de um arquivo local para o bucket do MinIO.

        Args:
            file_path: Caminho do arquivo local a ser enviado.
            object_name: Nome do objeto no bucket (ex: "bronze/data.json").

        Raises:
            FileNotFoundError: Se o arquivo local não existir.
            minio.error.S3Error: Se ocorrer um erro durante o upload.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File {file_path} does not exist.")
        self.client.fput_object(
            bucket_name=self.bucket_name,
            object_name=object_name,
            file_path=file_path,
        )

    def upload(self, data, object_name: str, file_format: str = "json"):
        """Faz upload de dados para o bucket do MinIO em formato especificado.

        Args:
            data: Dados a serem enviados (dict, list, DataFrame, etc).
            object_name: Nome do objeto no bucket (ex: "bronze/data.json").
            file_format: Formato do arquivo ("json", "csv", "parquet"). Default: "json".

        Raises:
            ValueError: Se o formato de arquivo não for suportado.
            minio.error.S3Error: Se ocorrer um erro durante o upload.
        """

        buffer = io.BytesIO()

        if file_format == "json":
            buffer.write(json.dumps(data).encode("utf-8"))
        elif file_format == "csv":
            if isinstance(data, pd.DataFrame):
                data.to_csv(buffer, index=False)
            else:
                raise ValueError("Data must be a DataFrame for CSV format.")
        elif file_format == "parquet":
            if isinstance(data, pd.DataFrame):
                data.to_parquet(buffer, index=False)
            else:
                raise ValueError("Data must be a DataFrame for Parquet format.")
        else:
            raise ValueError(f"Unsupported file format: {file_format}")

        buffer.seek(0)
        self.client.put_object(
            bucket_name=self.bucket_name,
            object_name=object_name,
            data=buffer,
            length=buffer.getbuffer().nbytes,
        )

    def object_exists(self, object_name: str) -> bool:
        """Verifica se um objeto existe no bucket.

        Args:
            object_name: Nome do objeto a ser verificado (ex: "bronze/data.json").

        Returns:
            True se o objeto existir, False caso contrário.
        """
        try:
            self.client.stat_object(self.bucket_name, object_name)
            return True
        except Exception:
            return False

    def prefix_exists(self, prefix: str) -> bool:
        """Verifica se existe algum objeto com o prefixo especificado.

        Args:
            prefix: Prefixo a ser verificado (ex: "bronze/ddragon/15.7.1/").

        Returns:
            True se existir pelo menos um objeto com o prefixo, False caso contrário.
        """
        objects = self.client.list_objects(self.bucket_name, prefix=prefix)
        return any(True for _ in objects)
