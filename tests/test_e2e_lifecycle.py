"""Testes E2E completos do ciclo de vida: Laravel -> Python API -> RQ -> Solver -> Redis -> Webhook."""

from __future__ import annotations

import copy
import json
from typing import Any, Generator
from unittest.mock import MagicMock, patch

import fakeredis
import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from httpx import Response
from rq.worker import SimpleWorker

from app.api.dependencies import get_redis_connection
from app.api.routes import app

WEBHOOK_URL = "http://laravel-app/api/webhooks/allocation-result"
TEST_API_TOKEN = "token-e2e-seguro"
AUTH_HEADERS = {"X-Webhook-Token": TEST_API_TOKEN}

# Payload ridiculamente pequeno para garantir sub-segundo no CP-SAT.
FULL_PAYLOAD: dict[str, Any] = {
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
        },
    ],
}


@pytest.fixture(autouse=True)
def configured_api_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)


@pytest.fixture
def e2e_redis() -> Generator[fakeredis.FakeRedis, None, None]:
    """Isola o Redis em memória para todo o ciclo E2E."""
    conn = fakeredis.FakeRedis()
    app.dependency_overrides[get_redis_connection] = lambda: conn
    yield conn
    app.dependency_overrides.clear()


@pytest.fixture
def e2e_client(e2e_redis: fakeredis.FakeRedis) -> TestClient:
    """TestClient do FastAPI compartilhando o mesmo Redis fake."""
    client = TestClient(app)
    client.headers.update(AUTH_HEADERS)
    return client


@pytest.fixture
def e2e_worker(e2e_redis: fakeredis.FakeRedis) -> SimpleWorker:
    """Worker RQ síncrono (burst) que processa jobs sem fork de processo."""
    return SimpleWorker(queues=["default"], connection=e2e_redis)


class TestE2ELifecycle:
    def test_e2e_happy_path(
        self,
        e2e_client: TestClient,
        e2e_worker: SimpleWorker,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Fluxo completo: dispatch -> worker -> Redis -> webhook de sucesso."""
        with respx.mock:
            route = respx.post(WEBHOOK_URL).mock(return_value=Response(200))
            respx.post(FULL_PAYLOAD["meta"]["progress_webhook_url"]).mock(
                return_value=Response(200)
            )

            # 1. Dispatch
            response = e2e_client.post("/api/v1/solve", json=FULL_PAYLOAD)
            assert response.status_code == 202
            data = response.json()
            job_id = data["job_id"]
            assert data["status"] == "queued"

            # 2. Antes do worker: ainda processando
            response = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
            assert response.status_code == 425
            assert response.headers.get("retry-after") == "10"

            # 3. Executa worker síncrono
            with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
                e2e_worker.work(burst=True)

            # 4. Resultado disponível via API
            response = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
            assert response.status_code == 200
            result = response.json()
            assert result["job_id"] == job_id
            assert result["status"] in ("optimal", "feasible")
            assert "allocations" in result
            assert "solve_time_seconds" in result

            # 5. Redis persiste o resultado com TTL adequado
            raw = e2e_redis.get(f"result:{job_id}")
            assert raw is not None
            redis_result = json.loads(raw)
            assert redis_result == result
            ttl = e2e_redis.ttl(f"result:{job_id}")
            assert 0 < ttl <= 86400

            # 6. Progresso finalizado
            progress_raw = e2e_redis.get(f"progress:job_{job_id}")
            assert progress_raw is not None
            assert json.loads(progress_raw)["progress"] == 100.0

            # 7. Webhook disparado exatamente 1x com payload correto
            assert route.called
            assert route.call_count == 1
            webhook_body = json.loads(route.calls.last.request.content)
            assert webhook_body == result

    def test_e2e_result_before_worker_runs(
        self,
        e2e_client: TestClient,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Rota de resultado deve retornar 425 enquanto o job está na fila e 404 quando inexistente."""
        response = e2e_client.post("/api/v1/solve", json=FULL_PAYLOAD)
        job_id = response.json()["job_id"]

        response = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
        assert response.status_code == 425
        assert "processando" in response.json()["detail"]
        assert response.headers.get("retry-after") == "10"

        missing = e2e_client.get("/api/v1/jobs/job-inexistente/result")
        assert missing.status_code == 404
        assert "não existe" in missing.json()["detail"]

    def test_e2e_webhook_error_still_saves_redis(
        self,
        e2e_client: TestClient,
        e2e_worker: SimpleWorker,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Falha no webhook (HTTP 500) não deve impedir a persistência no Redis."""
        with respx.mock:
            route = respx.post(WEBHOOK_URL).mock(return_value=Response(500))
            respx.post(FULL_PAYLOAD["meta"]["progress_webhook_url"]).mock(
                return_value=Response(200)
            )

            response = e2e_client.post("/api/v1/solve", json=FULL_PAYLOAD)
            job_id = response.json()["job_id"]

            with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
                e2e_worker.work(burst=True)

            # Redis deve conter o resultado mesmo com webhook falhando
            raw = e2e_redis.get(f"result:{job_id}")
            assert raw is not None
            result = json.loads(raw)
            assert result["job_id"] == job_id
            assert result["status"] in ("optimal", "feasible")

            # Webhook foi tentado, mas recebeu 500
            assert route.called
            assert route.call_count == 1

    def test_e2e_soft_stop_during_solve(
        self,
        e2e_client: TestClient,
        e2e_worker: SimpleWorker,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Soft Stop: grava chave no Redis antes do worker iniciar e valida interrupção."""
        soft_stop_payload = copy.deepcopy(FULL_PAYLOAD)
        second_group = copy.deepcopy(FULL_PAYLOAD["groups"][0])
        second_group["id"] = 102
        second_group["class_ids"] = [102]
        soft_stop_payload["groups"].append(second_group)

        with respx.mock:
            route = respx.post(WEBHOOK_URL).mock(return_value=Response(200))
            respx.post(FULL_PAYLOAD["meta"]["progress_webhook_url"]).mock(
                return_value=Response(200)
            )

            # 1. Enfileira job
            response = e2e_client.post("/api/v1/solve", json=soft_stop_payload)
            job_id = response.json()["job_id"]

            # 2. Grava sinal de parada no Redis ANTES de rodar o worker
            stop_response = e2e_client.post(f"/api/v1/jobs/{job_id}/stop")
            assert stop_response.status_code == 200
            assert e2e_redis.get(f"stop_job:{job_id}") == b"true"

            # 3. Inicia worker; o callback lerá a chave de stop na 1ª solução
            with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
                e2e_worker.work(burst=True)

            # 4. Resultado deve indicar que foi interrompido
            response = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
            assert response.status_code == 200
            result = response.json()
            assert result["job_id"] == job_id
            assert result["status"] == "stopped"
            assert len(result["allocations"]) <= 1
            assert len(result["unassigned_groups"]) >= 1
            assert len(result["allocations"]) + len(result["unassigned_groups"]) == 2
            assert result["suggestions"] == []
            assert "message" not in result
            assert "trace" not in result

            # 5. Webhook disparado com a solução parcial
            assert route.called
            assert route.call_count == 1
            webhook_body = json.loads(route.calls.last.request.content)
            assert webhook_body == result

            # 6. Progresso final diferenciado para o estado interrompido
            progress_raw = e2e_redis.get(f"progress:job_{job_id}")
            assert progress_raw is not None
            progress = json.loads(progress_raw)
            assert progress["progress"] == 100.0
            assert "interrompida" in progress["message"]
            assert 0 < e2e_redis.ttl(f"progress:job_{job_id}") <= 3600

    def test_e2e_infeasible_returns_empty_lists(
        self,
        e2e_client: TestClient,
        e2e_worker: SimpleWorker,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Problema inviável retorna status infeasible com as três listas vazias."""
        infeasible_payload = copy.deepcopy(FULL_PAYLOAD)
        first_group = copy.deepcopy(FULL_PAYLOAD["groups"][0])
        first_group["preassigned_room_id"] = 1
        second_group = copy.deepcopy(first_group)
        second_group["id"] = 102
        second_group["class_ids"] = [102]
        infeasible_payload["groups"] = [first_group, second_group]

        with respx.mock:
            route = respx.post(WEBHOOK_URL).mock(return_value=Response(200))
            respx.post(FULL_PAYLOAD["meta"]["progress_webhook_url"]).mock(
                return_value=Response(200)
            )

            response = e2e_client.post("/api/v1/solve", json=infeasible_payload)
            assert response.status_code == 202
            job_id = response.json()["job_id"]

            with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
                e2e_worker.work(burst=True)

            raw = e2e_redis.get(f"result:{job_id}")
            assert raw is not None
            result = json.loads(raw)
            assert result["job_id"] == job_id
            assert result["status"] == "infeasible"
            assert result["allocations"] == []
            assert result["unassigned_groups"] == []
            assert result["suggestions"] == []
            assert "message" not in result
            assert "trace" not in result

            rescue = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
            assert rescue.status_code == 200
            assert rescue.json() == result

            progress_raw = e2e_redis.get(f"progress:job_{job_id}")
            assert progress_raw is not None
            progress = json.loads(progress_raw)
            assert progress["progress"] == 100.0
            assert "inviável" in progress["message"]

            assert route.called
            assert route.call_count == 1
            assert json.loads(route.calls.last.request.content) == result

    def test_e2e_v1_1_0_payload_with_optional_fields(
        self,
        e2e_client: TestClient,
        e2e_worker: SimpleWorker,
        e2e_redis: fakeredis.FakeRedis,
    ) -> None:
        """Payload 1.1.0 com os seis campos opcionais e extras é aceito no fluxo E2E."""
        payload = copy.deepcopy(FULL_PAYLOAD)
        payload["meta"]["version"] = "1.1.0"
        payload["meta"]["generated_at"] = "2026-06-18T13:57:44-03:00"
        payload["meta"]["builder_class"] = "App\\Services\\RoomAllocationPayloadBuilder"
        payload["config"]["priority_weight"] = 7
        group = payload["groups"][0]
        group["nomdis"] = "Introdução à Computação"
        group["codtur"] = "2022247"
        group["historical_adjustment_applied"] = True
        group["historical_adjustment_metadata"] = {"source": "historico", "delta": 2}
        group["campo_desconhecido"] = "x"

        with respx.mock:
            route = respx.post(WEBHOOK_URL).mock(return_value=Response(200))
            respx.post(FULL_PAYLOAD["meta"]["progress_webhook_url"]).mock(
                return_value=Response(200)
            )

            response = e2e_client.post("/api/v1/solve", json=payload)
            assert response.status_code == 202
            job_id = response.json()["job_id"]

            with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
                e2e_worker.work(burst=True)

            rescue = e2e_client.get(f"/api/v1/jobs/{job_id}/result")
            assert rescue.status_code == 200
            result = rescue.json()
            assert result["job_id"] == job_id
            assert result["status"] in ("optimal", "feasible")
            assert "priority_weight" not in result
            assert "nomdis" not in result
            assert "historical_adjustment_metadata" not in result
            assert json.loads(e2e_redis.get(f"result:{job_id}")) == result
            assert route.called
            assert json.loads(route.calls.last.request.content) == result

    def test_e2e_unknown_cpsat_status_persists_error_response(
        self,
        e2e_redis: fakeredis.FakeRedis,
        e2e_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Status UNKNOWN do CP-SAT vira SolverException e SolveErrorResponse persistido/notificado."""
        from ortools.sat.python import cp_model

        from app.solver.engine import (
            GroupData,
            RoomData,
            SolverConfig,
            SolverException,
            TimeslotData,
            run_solver,
        )
        from app.worker.tasks import process_job

        monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)

        solver_config = SolverConfig(
            strict_capacity=False,
            block_b_restriction_for_pos=True,
            block_a_restriction_for_freshmen=False,
            undergrad_in_block_a_penalty=0.0,
            pos_in_block_b_penalty=0.0,
            waste_penalty=1.5,
            unassigned_penalty=1000.0,
            time_limit_seconds=5,
        )
        timeslots = [TimeslotData(id=0, day="seg", start="08:00", end="09:40")]
        rooms = [RoomData(id=1, name="B09", capacity=40)]
        groups = [
            GroupData(
                id=101,
                tiptur="Graduacao",
                demand=30,
                is_freshmen=False,
                timeslot_ids=[0],
                preassigned_room_id=None,
            )
        ]

        with patch.object(cp_model.CpSolver, "Solve", return_value=cp_model.UNKNOWN):
            with pytest.raises(SolverException) as exc_info:
                run_solver(solver_config, timeslots, rooms, groups)

        assert "Status inesperado do CP-SAT" in str(exc_info.value)
        assert "UNKNOWN" in str(exc_info.value)

        network_job_id = "unknown-cpsat-network-error-job"
        network_payload = copy.deepcopy(FULL_PAYLOAD)
        network_payload["job_id"] = network_job_id

        with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
            with patch.object(
                cp_model.CpSolver, "Solve", return_value=cp_model.UNKNOWN
            ):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.side_effect = httpx.ConnectTimeout("timeout")

                    process_job(network_payload)

                    mock_client.post.assert_called_once()
                    call_args = mock_client.post.call_args
                    assert call_args.args[0] == WEBHOOK_URL
                    assert call_args.kwargs["headers"] == {
                        "X-Webhook-Token": TEST_API_TOKEN
                    }

        raw = e2e_redis.get(f"result:{network_job_id}")
        assert raw is not None
        result = json.loads(raw)
        assert set(result) == {"job_id", "status", "message", "trace"}
        assert result["job_id"] == network_job_id
        assert result["status"] == "error"
        assert "Status inesperado do CP-SAT" in result["message"]
        assert "UNKNOWN" in result["message"]
        assert "SolverException" in result["trace"]

        rescued = e2e_client.get(f"/api/v1/jobs/{network_job_id}/result")
        assert rescued.status_code == 200
        assert rescued.json() == result

        http_job_id = "unknown-cpsat-http-error-job"
        http_payload = copy.deepcopy(FULL_PAYLOAD)
        http_payload["job_id"] = http_job_id
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "erro interno"
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "erro http",
            request=MagicMock(),
            response=mock_response,
        )

        with patch("app.worker.tasks.redis.from_url", return_value=e2e_redis):
            with patch.object(
                cp_model.CpSolver, "Solve", return_value=cp_model.UNKNOWN
            ):
                with patch("httpx.Client") as mock_client_class:
                    mock_client = MagicMock()
                    mock_client_class.return_value.__enter__.return_value = mock_client
                    mock_client.post.return_value = mock_response

                    process_job(http_payload)

                    mock_client.post.assert_called_once()
                    call_args = mock_client.post.call_args
                    assert call_args.args[0] == WEBHOOK_URL
                    assert call_args.kwargs["headers"] == {
                        "X-Webhook-Token": TEST_API_TOKEN
                    }
                    assert call_args.kwargs["json"]["status"] == "error"

        raw_http = e2e_redis.get(f"result:{http_job_id}")
        assert raw_http is not None
        http_result = json.loads(raw_http)
        assert set(http_result) == {"job_id", "status", "message", "trace"}
        assert http_result["status"] == "error"
        assert "Status inesperado do CP-SAT" in http_result["message"]
        assert "UNKNOWN" in http_result["message"]
        assert "SolverException" in http_result["trace"]

        rescued_http = e2e_client.get(f"/api/v1/jobs/{http_job_id}/result")
        assert rescued_http.status_code == 200
        assert rescued_http.json() == http_result
