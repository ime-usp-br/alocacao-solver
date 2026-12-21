"""Testes unitários para o callback de progresso e soft stop do solver."""

import json
import logging
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.solver.callbacks import StopAwareCallback


@pytest.fixture
def fake_redis() -> MagicMock:
    return MagicMock()


class TestStopAwareCallback:
    def test_progress_reported_on_first_solution(self, fake_redis: MagicMock) -> None:
        cb = StopAwareCallback(
            job_id="test-1",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_offset=15.0,
            progress_scale=70.0,
            min_report_interval_seconds=1.0,
            report_every_n_solutions=10,
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            cb.on_solution_callback()

        assert cb.solution_count == 1
        fake_redis.setex.assert_called_once()
        key, ttl, raw_payload = fake_redis.setex.call_args[0]
        assert key == "progress:job_test-1"
        assert ttl == 3600
        payload = json.loads(raw_payload)
        assert 15.0 <= payload["progress"] <= 15.05
        assert "Otimizando distribuição" in payload["message"]
        assert "Soluções encontradas: 1" in payload["message"]

    def test_throttle_skips_intermediate_solutions(self, fake_redis: MagicMock) -> None:
        cb = StopAwareCallback(
            job_id="test-2",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_offset=15.0,
            progress_scale=70.0,
            min_report_interval_seconds=60.0,  # muito alto para não disparar por tempo
            report_every_n_solutions=10,
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            for _ in range(9):
                cb.on_solution_callback()

        # A primeira solução sempre reporta (feedback imediato).
        # As demais (2 a 9) são suprimidas pelo throttle.
        assert fake_redis.setex.call_count == 1

    def test_progress_respects_bounds(self, fake_redis: MagicMock) -> None:
        cb = StopAwareCallback(
            job_id="test-3",
            redis_conn=fake_redis,
            time_limit_seconds=10,
            progress_offset=15.0,
            progress_scale=70.0,
            min_report_interval_seconds=0.0,  # sempre reporta por tempo
            report_every_n_solutions=1_000_000,  # nunca reporta por contagem
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            cb.on_solution_callback()

        payload = json.loads(fake_redis.setex.call_args[0][2])
        assert 15.0 <= payload["progress"] <= 85.0

    def test_stop_search_when_stop_key_exists(self, fake_redis: MagicMock) -> None:
        cb = StopAwareCallback(
            job_id="test-4",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            min_report_interval_seconds=1.0,
            report_every_n_solutions=10,
        )
        fake_redis.exists.return_value = 1

        with patch.object(cb, "StopSearch") as mock_stop:
            cb.on_solution_callback()

        fake_redis.exists.assert_called_once_with("stop_job:test-4")
        mock_stop.assert_called_once()
        assert cb.was_stopped is True

    def test_message_contains_expected_text(self, fake_redis: MagicMock) -> None:
        cb = StopAwareCallback(
            job_id="test-5",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            min_report_interval_seconds=0.0,
            report_every_n_solutions=1,
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            cb.on_solution_callback()
            cb.on_solution_callback()

        # Duas chamadas, duas mensagens
        assert fake_redis.setex.call_count == 2
        last_payload = json.loads(fake_redis.setex.call_args_list[-1][0][2])
        assert "Otimizando distribuição" in last_payload["message"]
        assert "Isto pode demorar alguns minutos." in last_payload["message"]
        assert "Soluções encontradas: 2" in last_payload["message"]

    def test_progress_webhook_sent_in_background_thread(
        self, fake_redis: MagicMock
    ) -> None:
        cb = StopAwareCallback(
            job_id="test-6",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_webhook_url="http://laravel.test/progress",
            min_report_interval_seconds=0.0,
            report_every_n_solutions=1,
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            with patch("app.solver.callbacks.threading.Thread") as mock_thread:
                cb.on_solution_callback()

        mock_thread.assert_called_once()
        assert mock_thread.call_args[1]["daemon"] is True
        assert mock_thread.call_args[1]["target"] == cb._send_progress_webhook
        mock_thread.return_value.start.assert_called_once()

    def test_progress_webhook_failure_is_suppressed(
        self, fake_redis: MagicMock
    ) -> None:
        cb = StopAwareCallback(
            job_id="test-7",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_webhook_url="http://laravel.test/progress",
            min_report_interval_seconds=0.0,
            report_every_n_solutions=1,
        )
        fake_redis.exists.return_value = 0

        with patch.object(cb, "StopSearch"):
            with patch(
                "app.solver.callbacks.httpx.post",
                side_effect=httpx.RequestError("fail"),
            ):
                # Não deve levantar exceção
                cb.on_solution_callback()

        assert cb.solution_count == 1

    def test_progress_webhook_logs_on_4xx_5xx(
        self, fake_redis: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "token-progresso")
        cb = StopAwareCallback(
            job_id="test-8",
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_webhook_url="http://laravel.test/progress",
            min_report_interval_seconds=0.0,
            report_every_n_solutions=1,
        )
        fake_redis.exists.return_value = 0

        fake_response = MagicMock()
        fake_response.status_code = 500

        with patch.object(cb, "StopSearch"):
            with patch("app.solver.callbacks.httpx.post", return_value=fake_response):
                with patch("app.solver.callbacks.logger") as mock_logger:
                    cb.on_solution_callback()

        mock_logger.warning.assert_called_once()
        assert "500" in str(mock_logger.warning.call_args)

    def _make_callback(
        self, fake_redis: MagicMock, job_id: str = "progress-webhook"
    ) -> StopAwareCallback:
        return StopAwareCallback(
            job_id=job_id,
            redis_conn=fake_redis,
            time_limit_seconds=100,
            progress_webhook_url="http://laravel.test/progress",
            min_report_interval_seconds=0.0,
            report_every_n_solutions=1,
        )

    def test_progress_webhook_includes_token_header_and_timeout(
        self, fake_redis: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-progresso")
        cb = self._make_callback(fake_redis)
        fake_response = MagicMock()
        fake_response.status_code = 200

        with patch(
            "app.solver.callbacks.httpx.post", return_value=fake_response
        ) as mock_post:
            cb._send_progress_webhook({"progress": 20.0})

        mock_post.assert_called_once()
        assert mock_post.call_args.kwargs["headers"] == {
            "X-Webhook-Token": "segredo-progresso"
        }
        assert mock_post.call_args.kwargs["timeout"] == 3.0

    def test_progress_webhook_without_token_omits_header_and_warns(
        self,
        fake_redis: MagicMock,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        cb = self._make_callback(fake_redis)
        fake_response = MagicMock()
        fake_response.status_code = 200

        with patch(
            "app.solver.callbacks.httpx.post", return_value=fake_response
        ) as mock_post:
            cb._send_progress_webhook({"progress": 20.0})

        assert "headers" not in mock_post.call_args.kwargs
        assert mock_post.call_args.kwargs["timeout"] == 3.0
        assert "ALOCACAO_SOLVER_API_TOKEN não configurada" in caplog.text
        assert "X-Webhook-Token" in caplog.text

    def test_progress_webhook_reads_token_dynamically(
        self, fake_redis: MagicMock, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cb = self._make_callback(fake_redis)
        fake_response = MagicMock()
        fake_response.status_code = 200

        with patch(
            "app.solver.callbacks.httpx.post", return_value=fake_response
        ) as mock_post:
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "progresso-1")
            cb._send_progress_webhook({"progress": 20.0})
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "progresso-2")
            cb._send_progress_webhook({"progress": 30.0})

        first_headers = mock_post.call_args_list[0].kwargs["headers"]
        second_headers = mock_post.call_args_list[1].kwargs["headers"]
        assert first_headers == {"X-Webhook-Token": "progresso-1"}
        assert second_headers == {"X-Webhook-Token": "progresso-2"}

    def test_progress_webhook_http_error_does_not_log_secret(
        self,
        fake_redis: MagicMock,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-nao-logar")
        caplog.set_level(logging.WARNING)
        cb = self._make_callback(fake_redis)
        fake_response = MagicMock()
        fake_response.status_code = 500

        with patch("app.solver.callbacks.httpx.post", return_value=fake_response):
            cb._send_progress_webhook({"progress": 20.0})

        assert "Webhook de progresso retornou 500" in caplog.text
        assert "segredo-nao-logar" not in caplog.text

    def test_progress_webhook_network_failure_isolated_without_secret(
        self,
        fake_redis: MagicMock,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-rede-progresso")
        caplog.set_level(logging.WARNING)
        cb = self._make_callback(fake_redis)

        with patch(
            "app.solver.callbacks.httpx.post",
            side_effect=httpx.RequestError("fail"),
        ):
            cb._send_progress_webhook({"progress": 20.0})

        assert "segredo-rede-progresso" not in caplog.text

    def test_progress_webhook_request_error_is_suppressed_without_secret(
        self,
        fake_redis: MagicMock,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-timeout-progresso"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        cb = self._make_callback(fake_redis)

        with patch(
            "app.solver.callbacks.httpx.post",
            side_effect=httpx.ConnectTimeout("Timeout"),
        ) as mock_post:
            cb._send_progress_webhook({"progress": 20.0})

        mock_post.assert_called_once()
        assert mock_post.call_args.kwargs["timeout"] == 3.0
        assert mock_post.call_args.kwargs["headers"] == {"X-Webhook-Token": secret}
        assert secret not in caplog.text

    def test_progress_webhook_http_error_body_with_secret_not_logged(
        self,
        fake_redis: MagicMock,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-corpo-progresso"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        cb = self._make_callback(fake_redis)
        fake_response = MagicMock()
        fake_response.status_code = 500
        fake_response.text = f"erro {secret} " + ("x" * 400)

        with patch(
            "app.solver.callbacks.httpx.post", return_value=fake_response
        ) as mock_post:
            cb._send_progress_webhook({"progress": 20.0})

        mock_post.assert_called_once()
        assert mock_post.call_args.kwargs["timeout"] == 3.0
        assert "Webhook de progresso retornou 500" in caplog.text
        assert secret not in caplog.text
