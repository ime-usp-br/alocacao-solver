import json
import logging
from typing import Any
from unittest.mock import MagicMock, patch

import fakeredis
import httpx
import pytest

from app.solver.engine import SolverResult
from app.worker.processor import _send_webhook
from app.worker.tasks import on_job_failure, process_job

WEBHOOK_URL = "http://laravel-app/api/webhooks/allocation-result"


def _make_valid_payload(job_id: str = "test-job") -> dict[str, Any]:
    return {
        "job_id": job_id,
        "meta": {
            "version": "1.0.0",
            "school_term_id": 42,
            "webhook_url": WEBHOOK_URL,
            "progress_webhook_url": "http://laravel-app/api/webhooks/allocation-progress",
        },
        "config": {
            "strict_capacity": False,
            "block_b_restriction_for_pos": True,
            "block_a_restriction_for_freshmen": False,
            "undergrad_in_block_a_penalty": 0.0,
            "pos_in_block_b_penalty": 0.0,
            "waste_penalty": 1.5,
            "claustrophobia_penalty": 0.0,
            "comfort_zone_min_percent": 10.0,
            "comfort_zone_max_percent": 25.0,
            "split_class_penalty": 0.0,
            "split_cohort_penalty": 0.0,
            "unassigned_penalty": 1000.0,
            "time_limit_seconds": 300,
        },
        "timeslots": [
            {
                "id": 0,
                "label": "seg_0800_0940",
                "day": "seg",
                "start": "08:00",
                "end": "09:40",
            },
        ],
        "rooms": [{"id": 1, "name": "B09", "capacity": 40}],
        "groups": [
            {
                "id": 101,
                "type": "single",
                "class_ids": [101],
                "coddis": "MAC0110",
                "tiptur": "Graduacao",
                "demand": 55,
                "is_freshmen": False,
                "timeslot_ids": [0],
                "preassigned_room_id": None,
                "same_room_cohort": None,
            }
        ],
    }


class TestSendWebhook:
    def test_send_webhook_success(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            mock_client.post.assert_called_once_with(
                WEBHOOK_URL, json={"status": "optimal"}
            )
            mock_response.raise_for_status.assert_called_once()
            assert "Falha de rede" not in caplog.text
            assert "Webhook retornou HTTP" not in caplog.text

    def test_send_webhook_includes_token_header_and_timeout(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-webhook")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            mock_client_class.assert_called_once_with(timeout=10.0)
            mock_client.post.assert_called_once_with(
                WEBHOOK_URL,
                json={"status": "optimal"},
                headers={"X-Webhook-Token": "segredo-webhook"},
            )

    def test_send_webhook_without_token_omits_header_and_warns(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            call_kwargs = mock_client.post.call_args.kwargs
            assert "headers" not in call_kwargs
            assert "ALOCACAO_SOLVER_API_TOKEN não configurada" in caplog.text
            assert "X-Webhook-Token" in caplog.text

    def test_send_webhook_reads_token_dynamically(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "token-primeiro")
            _send_webhook(WEBHOOK_URL, {"status": "optimal"})
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "token-segundo")
            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            first_headers = mock_client.post.call_args_list[0].kwargs["headers"]
            second_headers = mock_client.post.call_args_list[1].kwargs["headers"]
            assert first_headers == {"X-Webhook-Token": "token-primeiro"}
            assert second_headers == {"X-Webhook-Token": "token-segundo"}

    def test_send_webhook_network_failure(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-rede")
        caplog.set_level(logging.WARNING)

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.side_effect = httpx.ConnectTimeout("Timeout")

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            assert "Falha de rede ao enviar webhook" in caplog.text
            assert "segredo-rede" not in caplog.text

    def test_send_webhook_http_error(self, caplog: pytest.LogCaptureFixture) -> None:
        caplog.set_level(logging.WARNING)
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        http_error = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )
        mock_response.raise_for_status.side_effect = http_error

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

            assert "Webhook retornou HTTP 500" in caplog.text
            assert "Internal Server Error" in caplog.text

    def test_send_webhook_http_error_sanitizes_token(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "segredo-eco-solicitado"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        body = f"falha com token {secret} " + ("y" * 400)
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = body
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

        assert "Webhook retornou HTTP 500" in caplog.text
        assert secret not in caplog.text
        assert "[REDIGIDO]" in caplog.text
        expected_body = body.replace(secret, "[REDIGIDO]")[:200]
        assert expected_body in caplog.text
        message = caplog.records[0].getMessage()
        prefix = f"Webhook retornou HTTP 500 para {WEBHOOK_URL}: "
        assert len(message) <= len(prefix) + 200

    def test_send_webhook_http_error_truncates_and_redacts_token(
        self, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        secret = "segredo-eco-xyz"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        body = f"falha com token {secret} " + ("x" * 500)
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = body

        http_error = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )
        mock_response.raise_for_status.side_effect = http_error

        with patch("httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client_class.return_value.__enter__.return_value = mock_client
            mock_client.post.return_value = mock_response

            _send_webhook(WEBHOOK_URL, {"status": "optimal"})

        assert "Webhook retornou HTTP 500" in caplog.text
        assert WEBHOOK_URL in caplog.text
        assert secret not in caplog.text
        assert "[REDIGIDO]" in caplog.text
        expected_body = body.replace(secret, "[REDIGIDO]")[:200]
        assert expected_body in caplog.text
        message = caplog.records[0].getMessage()
        prefix = f"Webhook retornou HTTP 500 para {WEBHOOK_URL}: "
        assert len(message) <= len(prefix) + 200


class TestProcessJobWebhook:
    def test_process_job_solver_error_sends_error_webhook(self) -> None:
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-error-job")

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch(
                "app.worker.tasks.run_solver", side_effect=RuntimeError("Solver crash")
            ):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_response = MagicMock()
                    mock_response.status_code = 200
                    mock_response.raise_for_status.return_value = None
                    mock_client.post.return_value = mock_response

                    process_job(payload)

                    raw = fake_redis.get("result:test-error-job")
                    assert raw is not None
                    result = json.loads(raw)
                    assert result["status"] == "error"
                    assert "Solver crash" in result["message"]
                    assert "RuntimeError: Solver crash" in result["trace"]

                    mock_client.post.assert_called_once()
                    call_args = mock_client.post.call_args
                    assert call_args[0][0] == WEBHOOK_URL
                    assert call_args[1]["json"]["status"] == "error"

    def test_process_job_success_redis_before_webhook(self) -> None:
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-order-job")
        call_order: list[str] = []

        def mock_save(redis_conn: Any, job_id: str, payload: dict[str, Any]) -> None:
            call_order.append("redis")

        def mock_webhook(url: str, payload: dict[str, Any]) -> None:
            call_order.append("webhook")

        solver_result = SolverResult(
            status="optimal",
            solve_time_seconds=1.0,
            objective_value=100.0,
            allocations=[(101, 1)],
            unassigned_groups=[],
            suggestions=[],
            solutions_found=1,
        )

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", return_value=solver_result):
                with patch(
                    "app.worker.tasks._save_result_to_redis",
                    side_effect=mock_save,
                ):
                    with patch(
                        "app.worker.tasks._send_webhook",
                        side_effect=mock_webhook,
                    ):
                        process_job(payload)

        assert call_order == ["redis", "webhook"]

    def test_process_job_error_redis_before_webhook(self) -> None:
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-error-order-job")
        call_order: list[str] = []

        def mock_save(redis_conn: Any, job_id: str, payload: dict[str, Any]) -> None:
            call_order.append("redis")

        def mock_webhook(url: str, payload: dict[str, Any]) -> None:
            call_order.append("webhook")

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch(
                "app.worker.tasks.run_solver", side_effect=RuntimeError("Crash")
            ):
                with patch(
                    "app.worker.tasks._save_result_to_redis",
                    side_effect=mock_save,
                ):
                    with patch(
                        "app.worker.tasks._send_webhook",
                        side_effect=mock_webhook,
                    ):
                        process_job(payload)

        assert call_order == ["redis", "webhook"]

    def test_process_job_without_token_omits_header_and_warns(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-no-token-job")
        solver_result = SolverResult(
            status="optimal",
            solve_time_seconds=1.0,
            objective_value=100.0,
            allocations=[(101, 1)],
            unassigned_groups=[],
            suggestions=[],
            solutions_found=1,
        )
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", return_value=solver_result):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.return_value = mock_response

                    process_job(payload)

                    mock_client.post.assert_called_once()
                    assert "headers" not in mock_client.post.call_args.kwargs
                    assert "ALOCACAO_SOLVER_API_TOKEN não configurada" in caplog.text
                    assert "X-Webhook-Token" in caplog.text
                    raw = fake_redis.get("result:test-no-token-job")
                    assert raw is not None
                    assert json.loads(raw)["status"] == "optimal"

    def test_process_job_network_failure_is_isolated_without_secret(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-rede-processo"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-network-process-job")
        solver_result = SolverResult(
            status="optimal",
            solve_time_seconds=1.0,
            objective_value=100.0,
            allocations=[(101, 1)],
            unassigned_groups=[],
            suggestions=[],
            solutions_found=1,
        )

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", return_value=solver_result):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.side_effect = httpx.ConnectTimeout("Timeout")

                    process_job(payload)

                    assert "Falha de rede ao enviar webhook" in caplog.text
                    assert secret not in caplog.text
                    raw = fake_redis.get("result:test-network-process-job")
                    assert raw is not None
                    assert json.loads(raw)["status"] == "optimal"

    def test_process_job_http_error_is_isolated_without_secret(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-http-processo"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-http-process-job")
        solver_result = SolverResult(
            status="optimal",
            solve_time_seconds=1.0,
            objective_value=100.0,
            allocations=[(101, 1)],
            unassigned_groups=[],
            suggestions=[],
            solutions_found=1,
        )
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = f"corpo de erro contendo {secret} " + ("z" * 400)
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", return_value=solver_result):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.return_value = mock_response

                    process_job(payload)

                    assert "Webhook retornou HTTP 500" in caplog.text
                    assert "[REDIGIDO]" in caplog.text
                    assert secret not in caplog.text
                    raw = fake_redis.get("result:test-http-process-job")
                    assert raw is not None
                    assert json.loads(raw)["status"] == "optimal"

    def test_process_job_success_sends_token_header(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-sucesso")
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-success-token-job")
        solver_result = SolverResult(
            status="optimal",
            solve_time_seconds=1.0,
            objective_value=100.0,
            allocations=[(101, 1)],
            unassigned_groups=[],
            suggestions=[],
            solutions_found=1,
        )
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", return_value=solver_result):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.return_value = mock_response

                    process_job(payload)

                    mock_client_class.assert_called_once_with(timeout=10.0)
                    call_args = mock_client.post.call_args
                    assert call_args.args[0] == WEBHOOK_URL
                    assert call_args.kwargs["headers"] == {
                        "X-Webhook-Token": "segredo-sucesso"
                    }

    def test_process_job_error_sends_token_header(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-erro")
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload("test-error-token-job")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch(
                "app.worker.tasks.run_solver", side_effect=RuntimeError("Crash")
            ):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.return_value = mock_response

                    process_job(payload)

                    mock_client_class.assert_called_once_with(timeout=10.0)
                    call_args = mock_client.post.call_args
                    assert call_args.args[0] == WEBHOOK_URL
                    assert call_args.kwargs["headers"] == {
                        "X-Webhook-Token": "segredo-erro"
                    }

    def _run_process_job_scenario(
        self,
        job_id: str,
        solver_result: SolverResult,
        was_stopped: bool = False,
    ) -> tuple[
        dict[str, Any],
        dict[str, Any],
        list[tuple[str, dict[str, Any]]],
    ]:
        fake_redis: Any = fakeredis.FakeRedis()
        payload = _make_valid_payload(job_id)
        sent_webhooks: list[tuple[str, dict[str, Any]]] = []

        def fake_solver(*args: Any, **kwargs: Any) -> SolverResult:
            callback = kwargs.get("callback")
            if was_stopped and callback is not None:
                callback.was_stopped = True
            return solver_result

        def fake_webhook(url: str, webhook_payload: dict[str, Any]) -> None:
            sent_webhooks.append((url, webhook_payload))

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks.run_solver", side_effect=fake_solver):
                with patch("app.worker.tasks._send_webhook", side_effect=fake_webhook):
                    process_job(payload)

        raw_result = fake_redis.get(f"result:{job_id}")
        assert raw_result is not None
        raw_progress = fake_redis.get(f"progress:job_{job_id}")
        assert raw_progress is not None
        ttl = fake_redis.ttl(f"progress:job_{job_id}")
        assert 0 < ttl <= 3600
        return json.loads(raw_result), json.loads(raw_progress), sent_webhooks

    def test_process_job_terminal_progress_differs_by_status(self) -> None:
        scenarios = {
            "optimal": (
                SolverResult(
                    status="optimal",
                    solve_time_seconds=1.0,
                    objective_value=0.0,
                    allocations=[(101, 1)],
                    unassigned_groups=[],
                    suggestions=[],
                    solutions_found=1,
                ),
                False,
                "optimal",
            ),
            "feasible": (
                SolverResult(
                    status="feasible",
                    solve_time_seconds=1.0,
                    objective_value=10.0,
                    allocations=[(101, 1)],
                    unassigned_groups=[],
                    suggestions=[],
                    solutions_found=1,
                ),
                False,
                "feasible",
            ),
            "stopped": (
                SolverResult(
                    status="feasible",
                    solve_time_seconds=1.0,
                    objective_value=500.0,
                    allocations=[(101, 1)],
                    unassigned_groups=[102],
                    suggestions=[(103, 0, 1)],
                    solutions_found=1,
                ),
                True,
                "stopped",
            ),
            "infeasible": (
                SolverResult(
                    status="infeasible",
                    solve_time_seconds=1.0,
                    objective_value=0.0,
                    allocations=[],
                    unassigned_groups=[],
                    suggestions=[],
                    solutions_found=0,
                ),
                False,
                "infeasible",
            ),
        }
        messages: dict[str, str] = {}

        for key, (solver_result, was_stopped, expected_status) in scenarios.items():
            result, progress, sent_webhooks = self._run_process_job_scenario(
                f"test-status-{key}-job",
                solver_result,
                was_stopped=was_stopped,
            )

            assert result["status"] == expected_status
            assert progress["progress"] == 100.0
            assert isinstance(progress["message"], str)
            assert progress["message"]
            messages[key] = progress["message"]
            assert sent_webhooks == [(WEBHOOK_URL, result)]

            if key in ("optimal", "feasible"):
                assert result["allocations"] == [{"group_id": 101, "room_id": 1}]
                assert result["unassigned_groups"] == []
                assert result["suggestions"] == []
            elif key == "stopped":
                assert result["allocations"] == [{"group_id": 101, "room_id": 1}]
                assert result["unassigned_groups"] == [102]
                assert result["suggestions"] == [
                    {"group_id": 103, "timeslot_id": 0, "suggested_room_id": 1}
                ]
                assert "message" not in result
                assert "trace" not in result
            else:
                assert result["allocations"] == []
                assert result["unassigned_groups"] == []
                assert result["suggestions"] == []

        assert len(set(messages.values())) == 4
        assert "ótima" in messages["optimal"]
        assert "viável" in messages["feasible"]
        assert "interrompida" in messages["stopped"]
        assert "inviável" in messages["infeasible"]


class TestOnJobFailureWebhook:
    def _make_job(self, job_id: str = "failure-job") -> MagicMock:
        job = MagicMock()
        job.id = job_id
        job.args = [_make_valid_payload(job_id)]
        return job

    def test_on_job_failure_redis_before_webhook(self) -> None:
        fake_redis: Any = fakeredis.FakeRedis()
        job = self._make_job("test-failure-order-job")
        call_order: list[str] = []

        def mock_save(redis_conn: Any, job_id: str, payload: dict[str, Any]) -> None:
            call_order.append("redis")

        def mock_webhook(url: str, payload: dict[str, Any]) -> None:
            call_order.append("webhook")

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("app.worker.tasks._save_result_to_redis", side_effect=mock_save):
                with patch("app.worker.tasks._send_webhook", side_effect=mock_webhook):
                    on_job_failure(job, "RuntimeError: boom")

        assert call_order == ["redis", "webhook"]

    def test_on_job_failure_without_token_omits_header_and_warns(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job = self._make_job("test-failure-no-token-job")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.return_value = mock_response

                on_job_failure(job, "RuntimeError: boom")

                mock_client.post.assert_called_once()
                assert "headers" not in mock_client.post.call_args.kwargs
                assert "ALOCACAO_SOLVER_API_TOKEN não configurada" in caplog.text
                assert "X-Webhook-Token" in caplog.text
                raw = fake_redis.get("result:test-failure-no-token-job")
                assert raw is not None
                assert json.loads(raw)["status"] == "error"

    def test_on_job_failure_reads_token_dynamically(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        first_redis = fakeredis.FakeRedis()
        second_redis = fakeredis.FakeRedis()
        first_job = self._make_job("test-failure-dynamic-1")
        second_job = self._make_job("test-failure-dynamic-2")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch(
            "app.worker.tasks.redis.from_url",
            side_effect=[first_redis, second_redis],
        ):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.return_value = mock_response

                monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "falha-1")
                on_job_failure(first_job, "RuntimeError: um")
                monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "falha-2")
                on_job_failure(second_job, "RuntimeError: dois")

                first_headers = mock_client.post.call_args_list[0].kwargs["headers"]
                second_headers = mock_client.post.call_args_list[1].kwargs["headers"]
                assert first_headers == {"X-Webhook-Token": "falha-1"}
                assert second_headers == {"X-Webhook-Token": "falha-2"}

    def test_on_job_failure_network_failure_is_isolated_without_secret(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-rede-falha"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job = self._make_job("test-failure-network-job")

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.side_effect = httpx.ConnectTimeout("Timeout")

                on_job_failure(job, "RuntimeError: boom")

                assert "Falha de rede ao enviar webhook" in caplog.text
                assert secret not in caplog.text
                raw = fake_redis.get("result:test-failure-network-job")
                assert raw is not None
                assert json.loads(raw)["status"] == "error"

    def test_on_job_failure_http_error_is_isolated_without_secret(
        self,
        caplog: pytest.LogCaptureFixture,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        secret = "segredo-http-falha"
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", secret)
        caplog.set_level(logging.WARNING)
        fake_redis: Any = fakeredis.FakeRedis()
        job = self._make_job("test-failure-http-job")
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = f"erro {secret} " + ("z" * 400)
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Server error",
            request=MagicMock(),
            response=mock_response,
        )

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.return_value = mock_response

                on_job_failure(job, "RuntimeError: boom")

                assert "Webhook retornou HTTP 500" in caplog.text
                assert "[REDIGIDO]" in caplog.text
                assert secret not in caplog.text
                raw = fake_redis.get("result:test-failure-http-job")
                assert raw is not None
                assert json.loads(raw)["status"] == "error"

    def test_on_job_failure_sends_token_header(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "segredo-falha")
        fake_redis: Any = fakeredis.FakeRedis()
        job = self._make_job("test-failure-token-job")
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None

        with patch("app.worker.tasks.redis.from_url", return_value=fake_redis):
            with patch("httpx.Client") as mock_client_class:
                mock_client = MagicMock()
                mock_client_class.return_value.__enter__.return_value = mock_client
                mock_client.post.return_value = mock_response

                on_job_failure(job, "RuntimeError: boom")

                mock_client_class.assert_called_once_with(timeout=10.0)
                call_args = mock_client.post.call_args
                assert call_args.args[0] == WEBHOOK_URL
                assert call_args.kwargs["headers"] == {
                    "X-Webhook-Token": "segredo-falha"
                }
                stored = json.loads(fake_redis.get("result:test-failure-token-job"))
                assert stored["status"] == "error"
                assert "RuntimeError: boom" in stored["message"]
                assert "RuntimeError: boom" in stored["trace"]
