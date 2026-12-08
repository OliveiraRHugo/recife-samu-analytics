class SamuPlatformError(Exception):
    """Exceção base do domínio."""


class CatalogFetchError(SamuPlatformError):
    """Erro ao consultar o catálogo externo (CKAN)."""


class ContractValidationError(SamuPlatformError):
    """Payload externo violou o contrato mínimo esperado."""


class BronzeIngestionError(SamuPlatformError):
    """Falha ao baixar ou materializar o recurso na camada Bronze."""
