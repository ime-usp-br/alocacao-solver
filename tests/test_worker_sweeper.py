import json
import logging
from typing import Any
from unittest.mock import MagicMock, patch

import fakeredis
import httpx
import pytest

from app.worker import sweeper

WEBHOOK_URL = "http://laravel-app/api/webhooks/allocation-result"


def _store_job_meta(fake_redis: fakeredis.FakeRedis, job_id: str) -> str:
    key = f"job_meta:{job_id}"
    fake_redis.setex(
        key,
        86400,
        json.dumps(
            {
                "webhook_url": WEBHOOK_URL,
                "progress_webhook_url": (
                    "http://laravel-app/api/webhooks/allocation-progress"
                ),
            }
        ),
    )
    return key


def test_sweep_once_notifies_orphan(
    caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = "segredo-varredura"
    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
    caplog.set_level(logging.WARNING)
    fake_redis: Any = fakeredis.FakeRedis()
    orphan_job_id = "orphan-job"
    live_job_id = "live-job"
    done_job_id = "done-job"

    _store_job_meta(fake_redis, orphan_job_id)
    _store_job_meta(fake_redis, live_job_id)
    _store_job_meta(fake_redis, done_job_id)
    fake_redis.setex(f"job_alive:{live_job_id}", 30, "1")
    fake_redis.setex(f"result:{done_job_id}", 86400, json.dumps({"status": "optimal"}))

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status.return_value = None

    with patch("httpx.Client") as mock_client_class:
        mock_client = MagicMock()
        mock_client_class.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = mock_response

        orphans = sweeper._sweep_once(fake_redis)

        assert orphans == 1
        mock_client_class.assert_called_once_with(timeout=10.0)
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args.args[0] == WEBHOOK_URL
        assert call_args.kwargs["headers"] == {"X-Webhook-Token": secret}
        assert call_args.kwargs["json"]["job_id"] == orphan_job_id
        assert call_args.kwargs["json"]["status"] == "error"
        assert secret not in caplog.text

    raw_result = fake_redis.get(f"result:{orphan_job_id}")
    assert raw_result is not None
    result = json.loads(raw_result)
    assert result["job_id"] == orphan_job_id
    assert result["status"] == "error"
    assert "abortado pelo sistema" in result["message"]
    assert "SIGKILL/OOM" in result["trace"]
    assert fake_redis.exists(f"job_meta:{orphan_job_id}") == 0
    assert fake_redis.exists(f"job_meta:{live_job_id}") == 1
    assert fake_redis.exists(f"job_meta:{done_job_id}") == 0


class TestHandleOrphan:
    def test_handle_orphan_persists_result_before_webhook_and_sends_token(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "segredo-varredor"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        fake_redis: Any = fakeredis.FakeRedis()
        job_id = "orphan-order-job"
        meta_key = _store_job_meta(fake_redis, job_id)
        call_order: list[str] = []
        original_save = sweeper._save_result_to_redis
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        def tracking_save(
            redis_conn: Any, saved_job_id: str, payload: dict[str, Any]
        ) -> None:
            call_order.append("redis")
            original_save(redis_conn, saved_job_id, payload)

        def fake_post(url: str, **kwargs: Any) -> MagicMock:
            call_order.append("webhook")
            raw = fake_redis.get(f"result:{job_id}")
            assert raw is not None
            assert json.loads(raw)["status"] == "error"
            return mock_response

        with patch(
            "app.worker.sweeper._save_result_to_redis",
            side_effect=tracking_save,
        ):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.side_effect = fake_post

                sweeper._handle_orphan(fake_redis, job_id, meta_key)

                assert call_order == ["redis", "webhook"]
                mock_client_class.assert_called_once_with(timeout=10.0)
                call_args = mock_client.post.call_args
                assert call_args.args[0] == WEBHOOK_URL
                assert call_args.kwargs["headers"] == {"X-Webhook-Token": secret}
                assert call_args.kwargs["json"]["status"] == "error"

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        assert json.loads(raw_result)["job_id"] == job_id
        assert fake_redis.exists(meta_key) == 0

    def test_handle_orphan_without_token_omits_header_and_warns(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job_id = "orphan-no-token-job"
        meta_key = _store_job_meta(fake_redis, job_id)
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            sweeper._handle_orphan(fake_redis, job_id, meta_key)

            mock_client.post.assert_called_once()
            assert "headers" not in mock_client.post.call_args.kwargs
            assert "ALOCACAO_SOLVER_API_TOKEN não configurada" in caplog.text
            assert "X-Webhook-Token" in caplog.text

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        assert json.loads(raw_result)["status"] == "error"
        assert fake_redis.exists(meta_key) == 0

    def test_handle_orphan_network_failure_is_isolated_without_secret(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-rede-varredor"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job_id = "orphan-network-job"
        meta_key = _store_job_meta(fake_redis, job_id)

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.side_effect = httpx.ConnectTimeout("Timeout")

            sweeper._handle_orphan(fake_redis, job_id, meta_key)

            assert "Falha de rede ao enviar webhook" in caplog.text
            assert secret not in caplog.text

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        assert json.loads(raw_result)["status"] == "error"
        assert fake_redis.exists(meta_key) == 0

    def test_handle_orphan_http_error_sanitizes_token_and_cleans_meta(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-http-varredor"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job_id = "orphan-http-job"
        meta_key = _store_job_meta(fake_redis, job_id)
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = f"erro {secret} " + ("z" * 400)
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            sweeper._handle_orphan(fake_redis, job_id, meta_key)

            assert "Webhook retornou HTTP 500" in caplog.text
            assert "[REDIGIDO]" in caplog.text
            assert secret not in caplog.text

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        assert json.loads(raw_result)["status"] == "error"
        assert fake_redis.exists(meta_key) == 0

    def test_handle_orphan_without_webhook_url_persists_and_cleans_meta(self) -> None:
        fake_redis: Any = fakeredis.FakeRedis()
        job_id = "orphan-no-url-job"
        meta_key = f"job_meta:{job_id}"
        fake_redis.setex(meta_key, 86400, json.dumps({"webhook_url": ""}))

        with patch("httpx.Client") as mock_client_class:
            sweeper._handle_orphan(fake_redis, job_id, meta_key)

            mock_client_class.assert_not_called()

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        assert json.loads(raw_result)["status"] == "error"
        assert fake_redis.exists(meta_key) == 0
