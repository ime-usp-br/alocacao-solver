from __future__ import annotations

import hmac
import logging
import os
from typing import Generator
from urllib.parse import urlparse

import redis
from fastapi import Header, HTTPException, status

DEFAULT_REDIS_URL = "redis://localhost:6379/0"
DEFAULT_SWEEP_INTERVAL_SECONDS = 30

logger = logging.getLogger(__name__)


def require_api_token(
    x_webhook_token: str | None = Header(default=None, alias="X-Webhook-Token"),
) -> None:
    """Exige o token compartilhado nas rotas operacionais em modo fail-closed."""
    expected_token = get_solver_api_token()
    if expected_token is None or x_webhook_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação ausente ou inválido.",
        )

    if not hmac.compare_digest(
        x_webhook_token.encode("utf-8"), expected_token.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação ausente ou inválido.",
        )


def get_redis_url() -> str:
    """Retorna a URL do Redis lida no momento da chamada."""
    return os.getenv("REDIS_URL", DEFAULT_REDIS_URL)


def get_solver_api_token() -> str | None:
    """Retorna o token da API ou None quando ausente/vazio, sem registrá-lo."""
    token = os.getenv("ALOCACAO_SOLVER_API_TOKEN", "").strip()
    return token or None


def get_sweep_interval_seconds() -> int:
    """Retorna o intervalo de varredura lido no momento da chamada."""
    raw = os.getenv("SWEEP_INTERVAL_SECONDS", str(DEFAULT_SWEEP_INTERVAL_SECONDS))
    try:
        interval = int(raw)
    except TypeError, ValueError:
        logger.warning(
            "SWEEP_INTERVAL_SECONDS inválido; usando %s segundos.",
            DEFAULT_SWEEP_INTERVAL_SECONDS,
        )
        return DEFAULT_SWEEP_INTERVAL_SECONDS

    if interval <= 0:
        logger.warning(
            "SWEEP_INTERVAL_SECONDS deve ser positivo; usando %s segundos.",
            DEFAULT_SWEEP_INTERVAL_SECONDS,
        )
        return DEFAULT_SWEEP_INTERVAL_SECONDS

    return interval


def validate_runtime_config() -> None:
    """Valida a configuração mínima e a conectividade com o Redis no boot."""
    redis_url = get_redis_url().strip()
    if not redis_url:
        message = "Configuração inválida: REDIS_URL não definida ou vazia."
        logger.error(message)
        raise RuntimeError(message)

    parsed = urlparse(redis_url)
    if parsed.scheme not in {"redis", "rediss", "unix"} or (
        parsed.scheme in {"redis", "rediss"} and not parsed.hostname
    ):
        message = (
            "Configuração inválida: REDIS_URL não é uma URL de conexão utilizável."
        )
        logger.error(message)
        raise RuntimeError(message)

    conn: redis.Redis | None = None
    try:
        conn = redis.from_url(redis_url)
        conn.ping()
    except (redis.RedisError, ValueError, OSError) as exc:
        message = (
            "Falha na validação de configuração: não foi possível conectar ao Redis."
        )
        logger.error(message)
        raise RuntimeError(message) from exc
    finally:
        if conn is not None:
            conn.close()


def get_redis_connection() -> Generator[redis.Redis, None, None]:
    conn = redis.from_url(get_redis_url())
    try:
        yield conn
    finally:
        conn.close()
