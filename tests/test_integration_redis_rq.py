"""Testes de integração real de Redis e RQ no fluxo crítico."""

from __future__ import annotations

import copy
import json
import os
from collections.abc import Generator
from typing import Any
from unittest.mock import patch

import httpx
import pytest
import redis
import respx
from fastapi.testclient import TestClient
from httpx import Response
from rq import Queue
from rq.job import Job
from rq.worker import SimpleWorker

from app.api.dependencies import get_redis_url
from app.api.routes import app
from app.worker.tasks import on_job_failure, process_job

WEBHOOK_URL = "http://laravel-app/api/webhooks/allocation-result"
PROGRESS_WEBHOOK_URL = "http://laravel-app/api/webhooks/allocation-progress"
TEST_API_TOKEN = "token-integracao-real"
AUTH_HEADERS = {"X-Webhook-Token": TEST_API_TOKEN}


def _build_payload() -> dict[str, Any]:
    return {
        "meta": {
            "version": "1.1.0",
            "school_term_id": 42,
            "webhook_url": WEBHOOK_URL,
            "progress_webhook_url": PROGRESS_WEBHOOK_URL,
            "generated_at": "2026-12-21T12:00:00Z",
            "builder_class": "LaravelPayloadBuilder",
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
            "time_limit_seconds": 5,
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
        "rooms": [
            {"id": 1, "name": "B09", "capacity": 40},
        ],
        "groups": [
            {
                "id": 101,
                "type": "single",
                "class_ids": [101],
                "coddis": "MAC0110",
                "tiptur": "Graduacao",
                "demand": 30,
                "is_freshmen": False,
                "timeslot_ids": [0],
                "preassigned_room_id": None,
                "same_room_cohort": None,
                "nomdis": "Introducao a Computacao",
                "codtur": "2026",
                "historical_adjustment_applied": False,
                "historical_adjustment_metadata": None,
            },
        ],
    }


def _raise_controlled_failure(_job_data: dict[str, Any]) -> None:
    raise RuntimeError("falha controlada no callback RQ")


@pytest.fixture(autouse=True)
def configured_api_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)


@pytest.fixture
def real_redis() -> Generator[redis.Redis, None, None]:
    """Conecta ao Redis real dedicado de teste configurado por REDIS_URL."""
    if os.getenv("INTEGRATION_REAL_REDIS_REQUIRED") != "1":
        pytest.fail(
            "Testes de integração com Redis e RQ reais exigem o ambiente dedicado; "
            "execute via 'docker compose -f docker-compose.test.yml run --rm -T "
            "--build test'."
        )

    conn = redis.from_url(get_redis_url())
    try:
        conn.ping()
    except (redis.RedisError, OSError) as exc:
        conn.close()
        pytest.fail(
            "Redis real indisponível em REDIS_URL para o teste de integração; "
            "execute via 'docker compose -f docker-compose.test.yml run --rm -T "
            f"--build test'. Causa: {exc}"
        )

    conn.flushdb()
    try:
        yield conn
    finally:
        conn.flushdb()
        conn.close()


def test_real_redis_rq_flow(
    real_redis: redis.Redis,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fluxo completo com Redis/RQ reais, autenticação, fila, worker e resgate."""
    payload = _build_payload()
    queue = Queue(connection=real_redis)

    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}

        for headers in (None, {"X-Webhook-Token": "token-invalido"}):
            solve = client.post("/api/v1/solve", json=payload, headers=headers)
            assert solve.status_code == 401
            assert queue.count == 0
            assert real_redis.keys("rq:job:*") == []

            stop = client.post(
                "/api/v1/jobs/job-auth-integracao/stop",
                headers=headers,
            )
            assert stop.status_code == 401
            assert real_redis.get("stop_job:job-auth-integracao") is None

            result_key = "result:job-auth-integracao"
            real_redis.setex(
                result_key,
                60,
                json.dumps({"job_id": "job-auth-integracao", "status": "optimal"}),
            )
            result = client.get(
                "/api/v1/jobs/job-auth-integracao/result",
                headers=headers,
            )
            assert result.status_code == 401
            assert result.json() != {
                "job_id": "job-auth-integracao",
                "status": "optimal",
            }
            real_redis.delete(result_key)

        monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        try:
            fail_closed_solve = client.post(
                "/api/v1/solve",
                json=payload,
                headers=AUTH_HEADERS,
            )
            fail_closed_stop = client.post(
                "/api/v1/jobs/job-fail-closed/stop",
                headers=AUTH_HEADERS,
            )
            fail_closed_result = client.get(
                "/api/v1/jobs/job-fail-closed/result",
                headers=AUTH_HEADERS,
            )
            assert fail_closed_solve.status_code == 401
            assert fail_closed_stop.status_code == 401
            assert fail_closed_result.status_code == 401
            assert queue.count == 0
            assert real_redis.get("stop_job:job-fail-closed") is None
        finally:
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)

        job_id_holder: dict[str, str] = {}
        observed: dict[str, Any] = {}

        def _on_result_webhook(request: httpx.Request) -> Response:
            job_id = job_id_holder["job_id"]
            observed["token"] = request.headers.get("x-webhook-token")
            observed["job_meta"] = real_redis.get(f"job_meta:{job_id}")
            observed["job_alive"] = real_redis.get(f"job_alive:{job_id}")
            observed["result_at_webhook"] = real_redis.get(f"result:{job_id}")
            return Response(200)

        with respx.mock:
            result_route = respx.post(WEBHOOK_URL).mock(side_effect=_on_result_webhook)
            respx.post(PROGRESS_WEBHOOK_URL).mock(return_value=Response(200))

            solve_response = client.post(
                "/api/v1/solve",
                json=payload,
                headers=AUTH_HEADERS,
            )
            assert solve_response.status_code == 202
            solve_body = solve_response.json()
            assert solve_body["status"] == "queued"
            job_id = solve_body["job_id"]
            job_id_holder["job_id"] = job_id
            assert queue.count == 1
            assert real_redis.exists(f"rq:job:{job_id}")

            pending = client.get(
                f"/api/v1/jobs/{job_id}/result",
                headers=AUTH_HEADERS,
            )
            assert pending.status_code == 425
            assert pending.headers.get("retry-after") == "10"

            worker = SimpleWorker(queues=["default"], connection=real_redis)
            worker.work(burst=True)

            result_response = client.get(
                f"/api/v1/jobs/{job_id}/result",
                headers=AUTH_HEADERS,
            )
            assert result_response.status_code == 200
            result = result_response.json()
            assert result["job_id"] == job_id
            assert result["status"] in ("optimal", "feasible")
            assert "allocations" in result
            assert "solve_time_seconds" in result

            raw = real_redis.get(f"result:{job_id}")
            assert raw is not None
            assert json.loads(raw) == result
            ttl = real_redis.ttl(f"result:{job_id}")
            assert 0 < ttl <= 86400

            progress_raw = real_redis.get(f"progress:job_{job_id}")
            assert progress_raw is not None
            assert json.loads(progress_raw)["progress"] == 100.0

            assert observed["token"] == TEST_API_TOKEN
            assert observed["job_meta"] is not None
            meta = json.loads(observed["job_meta"])
            assert meta["webhook_url"] == WEBHOOK_URL
            assert meta["progress_webhook_url"] == PROGRESS_WEBHOOK_URL
            assert observed["job_alive"] == b"1"
            assert observed["result_at_webhook"] is not None
            assert json.loads(observed["result_at_webhook"]) == result

            assert real_redis.get(f"job_meta:{job_id}") is None
            assert real_redis.get(f"job_alive:{job_id}") is None

            assert result_route.call_count == 1
            assert json.loads(result_route.calls.last.request.content) == result
            assert (
                result_route.calls.last.request.headers["x-webhook-token"]
                == TEST_API_TOKEN
            )


def test_real_redis_rq_failure_flow(real_redis: redis.Redis) -> None:
    """Falhas de process_job e on_job_failure persistem erro e notificam."""
    payload = _build_payload()
    queue = Queue(connection=real_redis)

    process_job_id = "integracao-falha-process-job"
    process_data = copy.deepcopy(payload)
    process_data["job_id"] = process_job_id

    with respx.mock:
        process_route = respx.post(WEBHOOK_URL).mock(return_value=Response(500))
        respx.post(PROGRESS_WEBHOOK_URL).mock(return_value=Response(200))

        queue.enqueue(
            process_job,
            process_data,
            job_id=process_job_id,
            job_timeout=30,
            on_failure=on_job_failure,
        )
        with patch(
            "app.worker.tasks.run_solver",
            side_effect=RuntimeError("falha controlada no solver"),
        ):
            SimpleWorker(queues=["default"], connection=real_redis).work(burst=True)

        raw = real_redis.get(f"result:{process_job_id}")
        assert raw is not None
        error_result = json.loads(raw)
        assert error_result["job_id"] == process_job_id
        assert error_result["status"] == "error"
        assert "falha controlada no solver" in error_result["message"]
        assert "RuntimeError" in error_result["trace"]
        assert "Traceback" in error_result["trace"]
        assert 0 < real_redis.ttl(f"result:{process_job_id}") <= 86400
        assert process_route.call_count == 1
        assert (
            process_route.calls.last.request.headers["x-webhook-token"]
            == TEST_API_TOKEN
        )
        assert json.loads(process_route.calls.last.request.content)["status"] == "error"

    callback_job_id = "integracao-falha-on-job-failure"
    callback_data = copy.deepcopy(payload)
    callback_data["job_id"] = callback_job_id

    queue.enqueue(
        _raise_controlled_failure,
        callback_data,
        job_id=callback_job_id,
        job_timeout=30,
    )
    failure_job = Job.fetch(callback_job_id, connection=real_redis)

    with respx.mock:
        failure_route = respx.post(WEBHOOK_URL).mock(
            side_effect=httpx.ConnectError("falha de rede simulada")
        )

        on_job_failure(failure_job, "RuntimeError: falha controlada no callback RQ")

        raw_failure = real_redis.get(f"result:{callback_job_id}")
        assert raw_failure is not None
        failure_result = json.loads(raw_failure)
        assert failure_result["job_id"] == callback_job_id
        assert failure_result["status"] == "error"
        assert "falha controlada no callback RQ" in failure_result["message"]
        assert "falha controlada no callback RQ" in failure_result["trace"]
        assert failure_route.call_count == 1
        assert (
            failure_route.calls.last.request.headers["x-webhook-token"]
            == TEST_API_TOKEN
        )
