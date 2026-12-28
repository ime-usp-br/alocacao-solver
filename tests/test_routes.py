import copy
import json
import logging
from typing import Any, Generator

import fakeredis
import pytest
from fastapi.testclient import TestClient
from rq import Queue
from rq.job import Job

from app.api.dependencies import get_redis_connection
from app.api.routes import app
from app.worker.tasks import process_job

client = TestClient(app)

TEST_API_TOKEN = "token-de-teste-seguro"
AUTH_HEADERS = {"X-Webhook-Token": TEST_API_TOKEN}


@pytest.fixture(autouse=True)
def configured_api_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)


@pytest.fixture
def fake_redis() -> Generator[fakeredis.FakeRedis, None, None]:
    conn = fakeredis.FakeRedis()
    app.dependency_overrides[get_redis_connection] = lambda: conn
    yield conn
    app.dependency_overrides.clear()


SOLVE_PAYLOAD: dict[str, Any] = {
    "meta": {
        "version": "1.0.0",
        "school_term_id": 42,
        "webhook_url": "http://laravel-app/api/webhooks/allocation-result",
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
            "demand": 55,
            "is_freshmen": False,
            "timeslot_ids": [0],
            "preassigned_room_id": None,
            "same_room_cohort": None,
        },
    ],
}


def test_solve_valid_payload(fake_redis: fakeredis.FakeRedis) -> None:
    response = client.post("/api/v1/solve", json=SOLVE_PAYLOAD, headers=AUTH_HEADERS)
    assert response.status_code == 202
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "queued"
    assert data["message"] == "Job aceito e enfileirado com sucesso."

    job_id = data["job_id"]
    job = Job.fetch(job_id, connection=fake_redis)
    assert job is not None
    assert job.id == job_id


def test_solve_invalid_payload(fake_redis: fakeredis.FakeRedis) -> None:
    payload = {"meta": "invalid"}
    response = client.post("/api/v1/solve", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 422


def test_stop_job(fake_redis: fakeredis.FakeRedis) -> None:
    job_id = "test-job-123"
    queue = Queue(connection=fake_redis)
    queue.enqueue(process_job, {}, job_id=job_id)

    response = client.post(f"/api/v1/jobs/{job_id}/stop", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == job_id

    ttl: Any = fake_redis.ttl(f"stop_job:{job_id}")
    assert ttl > 0
    assert ttl <= 3600
    assert fake_redis.get(f"stop_job:{job_id}") == b"true"


def test_stop_job_not_found(fake_redis: fakeredis.FakeRedis) -> None:
    response = client.post("/api/v1/jobs/inexistente-123/stop", headers=AUTH_HEADERS)
    assert response.status_code == 404
    assert "não encontrado" in response.json()["detail"]


def test_get_result_not_found(fake_redis: fakeredis.FakeRedis) -> None:
    response = client.get("/api/v1/jobs/nonexistent-job/result", headers=AUTH_HEADERS)
    assert response.status_code == 404
    assert "não existe" in response.json()["detail"]


def test_get_result_too_early(fake_redis: fakeredis.FakeRedis) -> None:
    job_id = "pending-job-456"
    queue = Queue(connection=fake_redis)
    queue.enqueue(process_job, {}, job_id=job_id)

    response = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)
    assert response.status_code == 425
    assert response.headers.get("retry-after") == "10"
    assert "processando" in response.json()["detail"]


def test_get_result_ok(fake_redis: fakeredis.FakeRedis) -> None:
    job_id = "finished-job-789"
    result_payload = {
        "job_id": job_id,
        "status": "optimal",
        "solve_time_seconds": 124.5,
        "solutions_found": 14,
        "objective_value": 450.5,
        "allocations": [{"group_id": 101, "room_id": 1}],
        "unassigned_groups": [],
        "suggestions": [],
    }
    fake_redis.set(f"result:{job_id}", json.dumps(result_payload))

    response = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)
    assert response.status_code == 200
    assert response.json() == result_payload


class TestAuthentication:
    @pytest.mark.parametrize(
        "headers",
        [None, {"X-Webhook-Token": "token-invalido"}],
        ids=["ausente", "invalido"],
    )
    def test_solve_rejects_unauthorized_without_enqueueing(
        self,
        fake_redis: fakeredis.FakeRedis,
        headers: dict[str, str] | None,
    ) -> None:
        response = client.post("/api/v1/solve", json=SOLVE_PAYLOAD, headers=headers)

        assert response.status_code == 401
        assert "Token" in response.json()["detail"]
        assert "autenticação" in response.json()["detail"]
        assert Queue(connection=fake_redis).count == 0
        assert fake_redis.keys("rq:job:*") == []

    @pytest.mark.parametrize(
        "headers",
        [None, {"X-Webhook-Token": "token-invalido"}],
        ids=["ausente", "invalido"],
    )
    def test_stop_job_rejects_unauthorized_without_writing_signal(
        self,
        fake_redis: fakeredis.FakeRedis,
        headers: dict[str, str] | None,
    ) -> None:
        job_id = "job-autenticacao-stop"
        Queue(connection=fake_redis).enqueue(process_job, {}, job_id=job_id)

        response = client.post(f"/api/v1/jobs/{job_id}/stop", headers=headers)

        assert response.status_code == 401
        assert "Token" in response.json()["detail"]
        assert fake_redis.get(f"stop_job:{job_id}") is None
        assert fake_redis.keys("stop_job:*") == []

    @pytest.mark.parametrize(
        "headers",
        [None, {"X-Webhook-Token": "token-invalido"}],
        ids=["ausente", "invalido"],
    )
    def test_get_result_rejects_unauthorized_without_returning_result(
        self,
        fake_redis: fakeredis.FakeRedis,
        headers: dict[str, str] | None,
    ) -> None:
        job_id = "job-autenticacao-result"
        result_payload = {"job_id": job_id, "status": "optimal"}
        fake_redis.set(f"result:{job_id}", json.dumps(result_payload))

        response = client.get(f"/api/v1/jobs/{job_id}/result", headers=headers)

        assert response.status_code == 401
        assert "Token" in response.json()["detail"]
        assert response.json() != result_payload
        assert "resultado" not in response.json()

    def test_valid_token_is_accepted_on_result(
        self, fake_redis: fakeredis.FakeRedis
    ) -> None:
        job_id = "job-autenticacao-valido"
        result_payload = {"job_id": job_id, "status": "feasible"}
        fake_redis.set(f"result:{job_id}", json.dumps(result_payload))

        response = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)

        assert response.status_code == 200
        assert response.json() == result_payload

    @pytest.mark.parametrize(
        "token_value",
        [None, "", "   "],
        ids=["ausente", "vazia", "espacos"],
    )
    def test_fail_closed_when_token_config_missing(
        self,
        monkeypatch: pytest.MonkeyPatch,
        fake_redis: fakeredis.FakeRedis,
        token_value: str | None,
    ) -> None:
        if token_value is None:
            monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        else:
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", token_value)

        job_id = "job-fail-closed"
        Queue(connection=fake_redis).enqueue(process_job, {}, job_id=job_id)
        result_payload = {"job_id": job_id, "status": "optimal"}
        fake_redis.set(f"result:{job_id}", json.dumps(result_payload))

        solve_response = client.post(
            "/api/v1/solve", json=SOLVE_PAYLOAD, headers=AUTH_HEADERS
        )
        stop_response = client.post(f"/api/v1/jobs/{job_id}/stop", headers=AUTH_HEADERS)
        result_response = client.get(
            f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS
        )

        assert solve_response.status_code == 401
        assert stop_response.status_code == 401
        assert result_response.status_code == 401
        assert "Token" in solve_response.json()["detail"]
        assert Queue(connection=fake_redis).count == 1
        assert fake_redis.get(f"stop_job:{job_id}") is None
        assert result_response.json() != result_payload

    @pytest.mark.parametrize(
        "token_value",
        [None, "", TEST_API_TOKEN],
        ids=["ausente", "vazia", "configurada"],
    )
    def test_health_is_public_with_and_without_token_configured(
        self,
        monkeypatch: pytest.MonkeyPatch,
        token_value: str | None,
    ) -> None:
        if token_value is None:
            monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
        else:
            monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", token_value)

        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_authentication_does_not_log_or_return_token(
        self,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        caplog.set_level(logging.DEBUG)
        received_token = "token-recebido-sensivel"

        response = client.post(
            "/api/v1/solve",
            json=SOLVE_PAYLOAD,
            headers={"X-Webhook-Token": received_token},
        )

        assert response.status_code == 401
        assert TEST_API_TOKEN not in response.text
        assert received_token not in response.text
        assert TEST_API_TOKEN not in caplog.text
        assert received_token not in caplog.text
        assert "autenticação" in response.json()["detail"]

    def test_authentication_secret_not_exposed_on_stop_and_result(
        self,
        caplog: pytest.LogCaptureFixture,
        fake_redis: fakeredis.FakeRedis,
    ) -> None:
        caplog.set_level(logging.DEBUG)
        received_token = "outro-token-recebido-sensivel"
        job_id = "job-segredo-stop-result"
        Queue(connection=fake_redis).enqueue(process_job, {}, job_id=job_id)
        result_payload = {"job_id": job_id, "status": "optimal"}
        fake_redis.set(f"result:{job_id}", json.dumps(result_payload))
        invalid_headers = {"X-Webhook-Token": received_token}

        stop_response = client.post(
            f"/api/v1/jobs/{job_id}/stop", headers=invalid_headers
        )
        result_response = client.get(
            f"/api/v1/jobs/{job_id}/result", headers=invalid_headers
        )

        assert stop_response.status_code == 401
        assert result_response.status_code == 401
        for response in (stop_response, result_response):
            assert TEST_API_TOKEN not in response.text
            assert received_token not in response.text
            assert "autenticação" in response.json()["detail"]
        assert TEST_API_TOKEN not in caplog.text
        assert received_token not in caplog.text
        assert fake_redis.get(f"stop_job:{job_id}") is None
        assert result_response.json() != result_payload


def _payload_v1_1_0_with_optional_fields() -> dict:
    payload = copy.deepcopy(SOLVE_PAYLOAD)
    payload["meta"]["version"] = "1.1.0"
    payload["meta"]["generated_at"] = "2026-06-18T13:57:44-03:00"
    payload["meta"]["builder_class"] = "App\\Services\\RoomAllocationPayloadBuilder"
    group = payload["groups"][0]
    group["nomdis"] = "Introdução à Computação"
    group["codtur"] = "2022247"
    group["historical_adjustment_applied"] = True
    group["historical_adjustment_metadata"] = {"source": "historico", "delta": 2}
    return payload


@pytest.mark.parametrize(
    ("version", "with_optional_fields"),
    [
        ("1.0.0", False),
        ("1.1.0", True),
        ("1.1.0", False),
    ],
    ids=["legado-1.0.0", "1.1.0-com-opcionais", "1.1.0-sem-opcionais"],
)
def test_solve_accepts_contract_versions_and_ignores_extras(
    fake_redis: fakeredis.FakeRedis,
    version: str,
    with_optional_fields: bool,
) -> None:
    payload = (
        _payload_v1_1_0_with_optional_fields()
        if with_optional_fields
        else copy.deepcopy(SOLVE_PAYLOAD)
    )
    payload["meta"]["version"] = version
    payload["config"]["priority_weight"] = 7
    payload["config"]["campo_desconhecido"] = "x"
    payload["meta"]["campo_desconhecido"] = "x"
    payload["groups"][0]["campo_desconhecido"] = "x"
    payload["campo_desconhecido"] = "x"

    response = client.post("/api/v1/solve", json=payload, headers=AUTH_HEADERS)

    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "queued"
    assert Queue(connection=fake_redis).count == 1
    assert "priority_weight" not in response.json()
    assert TEST_API_TOKEN not in response.text


def test_solve_accepts_historical_adjustment_metadata_list(
    fake_redis: fakeredis.FakeRedis,
) -> None:
    payload = _payload_v1_1_0_with_optional_fields()
    payload["config"]["priority_weight"] = 7
    payload["groups"][0]["historical_adjustment_metadata"] = [
        {
            "class_id": 3092,
            "coddis": "MAP2110",
            "codtur": "2026144",
            "estmtr": 35,
            "adjusted_demand": 48,
            "method": "average_plus_stddev",
        }
    ]

    response = client.post("/api/v1/solve", json=payload, headers=AUTH_HEADERS)

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    assert Queue(connection=fake_redis).count == 1


def test_authentication_reads_token_dynamically_between_requests(
    monkeypatch: pytest.MonkeyPatch,
    fake_redis: fakeredis.FakeRedis,
) -> None:
    job_id = "job-leitura-dinamica"
    Queue(connection=fake_redis).enqueue(process_job, {}, job_id=job_id)
    result_payload = {"job_id": job_id, "status": "optimal"}
    fake_redis.set(f"result:{job_id}", json.dumps(result_payload))
    queue = Queue(connection=fake_redis)

    monkeypatch.delenv("ALOCACAO_SOLVER_API_TOKEN", raising=False)
    denied_solve = client.post(
        "/api/v1/solve", json=SOLVE_PAYLOAD, headers=AUTH_HEADERS
    )
    denied_stop = client.post(f"/api/v1/jobs/{job_id}/stop", headers=AUTH_HEADERS)
    denied_result = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)
    assert denied_solve.status_code == 401
    assert denied_stop.status_code == 401
    assert denied_result.status_code == 401
    assert queue.count == 1
    assert fake_redis.get(f"stop_job:{job_id}") is None

    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", TEST_API_TOKEN)
    allowed_solve = client.post(
        "/api/v1/solve", json=SOLVE_PAYLOAD, headers=AUTH_HEADERS
    )
    allowed_stop = client.post(f"/api/v1/jobs/{job_id}/stop", headers=AUTH_HEADERS)
    allowed_result = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)
    assert allowed_solve.status_code == 202
    assert allowed_stop.status_code == 200
    assert allowed_result.status_code == 200
    assert allowed_result.json() == result_payload
    assert queue.count == 2
    assert fake_redis.get(f"stop_job:{job_id}") == b"true"

    monkeypatch.setenv("ALOCACAO_SOLVER_API_TOKEN", "token-alternado-valido")
    stale_result = client.get(f"/api/v1/jobs/{job_id}/result", headers=AUTH_HEADERS)
    rotated_result = client.get(
        f"/api/v1/jobs/{job_id}/result",
        headers={"X-Webhook-Token": "token-alternado-valido"},
    )
    assert stale_result.status_code == 401
    assert rotated_result.status_code == 200
    assert rotated_result.json() == result_payload
