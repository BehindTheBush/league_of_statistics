"""MinIO Loader para upload de dados ao Data Lake."""

import os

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

        self.client = Minio(
            endpoint=self.endpoint,
            access_key=self.access_key,
            secret_key=self.secret_key,
            secure=self.secure,
        )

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
