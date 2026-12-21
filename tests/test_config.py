import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import fakeredis
import pytest
import redis

from app.api.dependencies import (
    get_redis_url,
    get_solver_api_token,
    get_sweep_interval_seconds,
    validate_runtime_config,
)
from app.api.routes import app
from app.worker import sweeper, tasks


class TestDynamicConfigReading:
    def test_get_redis_url_reads_env_at_call_time(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("REDIS_URL", raising=False)
        assert get_redis_url() == "redis://localhost:6379/0"

        monkeypatch.setenv("REDIS_URL", "redis://primeiro:6379/0")
        assert get_redis_url() == "redis://primeiro:6379/0"

        monkeypatch.setenv("REDIS_URL", "redis://segundo:6379/0")
        assert get_redis_url() == "redis://segundo:6379/0"

    def test_get_solver_api_token_reads_env_without_logging_secret(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level(logging.DEBUG)

        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        assert get_solver_api_token() is None

        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "")
        assert get_solver_api_token() is None

        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "   ")
        assert get_solver_api_token() is None

        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-super-secreto")
        assert get_solver_api_token() == "segredo-super-secreto"
        assert "segredo-super-secreto" not in caplog.text

    def test_get_sweep_interval_seconds_reads_env_at_call_time(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("SWEEP_INTERVAL_SECONDS", raising=False)
        assert get_sweep_interval_seconds() == 30

        monkeypatch.setenv("SWEEP_INTERVAL_SECONDS", "45")
        assert get_sweep_interval_seconds() == 45

        monkeypatch.setenv("SWEEP_INTERVAL_SECONDS", "12")
        assert get_sweep_interval_seconds() == 12

    def test_get_sweep_interval_seconds_falls_back_on_invalid_value(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SWEEP_INTERVAL_SECONDS", "abc")
        assert get_sweep_interval_seconds() == 30

        monkeypatch.setenv("SWEEP_INTERVAL_SECONDS", "0")
        assert get_sweep_interval_seconds() == 30


class TestValidateRuntimeConfig:
    def test_rejects_empty_redis_url(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level(logging.ERROR)
        monkeypatch.setenv("REDIS_URL", "")

        with pytest.raises(RuntimeError, match="REDIS_URL"):
            validate_runtime_config()

        assert "Configuração inválida" in caplog.text

    def test_rejects_whitespace_redis_url(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "   ")

        with pytest.raises(RuntimeError, match="REDIS_URL"):
            validate_runtime_config()

    def test_rejects_unusable_redis_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("REDIS_URL", "nao-e-uma-url-valida")

        with pytest.raises(RuntimeError, match="REDIS_URL"):
            validate_runtime_config()

    def test_rejects_redis_without_hostname(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "redis://")

        with pytest.raises(RuntimeError, match="REDIS_URL"):
            validate_runtime_config()

    def test_rejects_unavailable_redis_without_leaking_secret(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level(logging.ERROR)
        monkeypatch.setenv("REDIS_URL", "redis://:segredo-redis@redis-interno:6379/0")

        failing_conn = MagicMock()
        failing_conn.ping.side_effect = redis.ConnectionError("indisponível")

        with patch("app.api.dependencies.redis.from_url", return_value=failing_conn):
            with pytest.raises(RuntimeError, match="Redis"):
                validate_runtime_config()

        failing_conn.close.assert_called_once()
        assert "segredo-redis" not in caplog.text

    def test_accepts_available_fake_redis(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        fake_redis = fakeredis.FakeRedis()

        with patch("app.api.dependencies.redis.from_url", return_value=fake_redis):
            validate_runtime_config()


class TestValidationAtBoot:
    def test_process_job_validates_config_before_connecting(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "")
        from_url = MagicMock()

        with patch("app.worker.tasks.redis.from_url", from_url):
            with pytest.raises(RuntimeError, match="REDIS_URL"):
                tasks.process_job({"job_id": "job-sem-config"})

        from_url.assert_not_called()

    def test_process_job_calls_validate_runtime_config_on_start(self) -> None:
        with patch.object(
            tasks,
            "validate_runtime_config",
            side_effect=RuntimeError("falha de boot"),
        ) as mock_validate:
            with pytest.raises(RuntimeError, match="falha de boot"):
                tasks.process_job({"job_id": "job-boot"})

        mock_validate.assert_called_once()

    def test_sweeper_main_validates_config_before_connecting(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "")
        from_url = MagicMock()

        with patch("app.worker.sweeper.redis.from_url", from_url):
            with pytest.raises(RuntimeError, match="REDIS_URL"):
                sweeper.main()

        from_url.assert_not_called()

    def test_sweeper_main_uses_dynamic_interval(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        monkeypatch.setenv("SWEEP_INTERVAL_SECONDS", "7")
        fake_redis = fakeredis.FakeRedis()

        with patch("app.worker.sweeper.redis.from_url", return_value=fake_redis):
            with patch.object(sweeper, "_sweep_once", return_value=0) as mock_sweep:
                with patch.object(
                    sweeper.time, "sleep", side_effect=KeyboardInterrupt
                ) as mock_sleep:
                    with pytest.raises(KeyboardInterrupt):
                        sweeper.main()

        mock_sweep.assert_called_once_with(fake_redis)
        mock_sleep.assert_called_once_with(7)


class TestApiBootLifespan:
    def test_api_boot_validates_config_and_keeps_health_public(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        from fastapi.testclient import TestClient

        caplog.set_level(logging.DEBUG)
        secret_token = "token-boot-secreto"
        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret_token)
        fake_redis = fakeredis.FakeRedis()

        with patch(
            "app.api.dependencies.redis.from_url", return_value=fake_redis
        ) as from_url:
            with TestClient(app) as client:
                response = client.get("/health")

        from_url.assert_called_once()
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        assert secret_token not in caplog.text
        assert secret_token not in response.text

    def test_api_boot_fails_on_invalid_config(
        self,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        from fastapi.testclient import TestClient

        caplog.set_level(logging.DEBUG)
        monkeypatch.setenv("REDIS_URL", "")
        from_url = MagicMock()

        with patch("app.api.dependencies.redis.from_url", from_url):
            with pytest.raises(RuntimeError, match="REDIS_URL"):
                with TestClient(app):
                    pass

        from_url.assert_not_called()
        assert "Configuração inválida" in caplog.text

    def test_api_boot_calls_validate_runtime_config(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from fastapi.testclient import TestClient

        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")

        with patch("app.api.routes.validate_runtime_config") as mock_validate:
            with TestClient(app) as client:
                response = client.get("/health")

        mock_validate.assert_called_once()
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestEnvExample:
    def test_env_example_has_token_empty_and_sweep_interval(self) -> None:
        env_example = Path(__file__).resolve().parent.parent / ".env.example"
        lines = env_example.read_text(encoding="utf-8").splitlines()

        token_lines = [
            line for line in lines if line.startswith("ALOCACAO_SOLVER_API_TOKEN=")
        ]
        assert token_lines == ["ALOCACAO_SOLVER_API_TOKEN="]
        assert "SWEEP_INTERVAL_SECONDS=30" in lines
