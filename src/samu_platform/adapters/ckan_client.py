import time

import httpx
from pydantic import BaseModel, ConfigDict, ValidationError

from samu_platform.domain.exceptions import CatalogFetchError, ContractValidationError
from samu_platform.domain.models import SamuResource

SUPPORTED_FORMATS = {"CSV", "JSON"}


class CkanResourceSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str | None = None
    format: str = ""
    url: str
    last_modified: str | None = None
    hash: str | None = None


class CkanPackageSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    title: str
    resources: list[CkanResourceSchema] = []


class CkanSearchResultSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")

    count: int
    results: list[CkanPackageSchema]


class CkanPackageSearchResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    success: bool
    result: CkanSearchResultSchema


class CkanApiAdapter:
    def __init__(
        self,
        base_url: str,
        organization: str,
        tag: str,
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._organization = organization
        self._tag = tag
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._client = client

    def list_samu_resources(self) -> list[SamuResource]:
        url = f"{self._base_url}/package_search"
        params: dict[str, str | int] = {
            "fq": f"organization:{self._organization} tags:{self._tag}",
            "rows": 100,
        }
        payload = self._get_with_retry(url, params)

        try:
            parsed = CkanPackageSearchResponse.model_validate(payload)
        except ValidationError as exc:
            raise ContractValidationError(f"Contrato CKAN inválido: {exc}") from exc

        if not parsed.success:
            raise CatalogFetchError("API CKAN retornou success=false.")

        resources: list[SamuResource] = []
        for pkg in parsed.result.results:
            for res in pkg.resources:
                fmt = res.format.strip().upper()
                if fmt not in SUPPORTED_FORMATS:
                    continue
                resources.append(
                    SamuResource(
                        dataset_id=pkg.id,
                        dataset_title=pkg.title,
                        resource_id=res.id,
                        resource_name=res.name or res.id,
                        resource_format=fmt,
                        url=res.url,
                        last_modified=res.last_modified,
                        content_hash=res.hash or None,
                    )
                )
        return resources

    def _get_with_retry(self, url: str, params: dict[str, str | int]) -> dict[str, object]:
        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                if self._client is not None:
                    resp = self._client.get(url, params=params, timeout=self._timeout)
                else:
                    with httpx.Client(timeout=self._timeout, follow_redirects=True) as client:
                        resp = client.get(url, params=params)

                if resp.status_code >= 500:
                    raise httpx.HTTPStatusError(
                        f"Erro transitório HTTP {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                resp.raise_for_status()
                return dict(resp.json())
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError) as exc:
                last_error = exc
                if attempt < self._max_retries:
                    time.sleep(0.5 * attempt)

        msg = f"Falha ao consultar CKAN após {self._max_retries} tentativas: {last_error}"
        raise CatalogFetchError(msg)
