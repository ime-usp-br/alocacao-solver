import pytest
from pydantic import ValidationError

from app.api.schemas import (
    Config,
    Group,
    Room,
    SolveErrorResponse,
    SolveRequest,
    SolveResponse,
)


def test_solve_request_valid() -> None:
    payload = {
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

    req = SolveRequest.model_validate(payload)
    assert req.meta.version == "1.0.0"
    assert req.meta.school_term_id == 42
    assert (
        str(req.meta.webhook_url) == "http://laravel-app/api/webhooks/allocation-result"
    )
    assert req.config.strict_capacity is False
    assert req.config.time_limit_seconds == 300
    assert len(req.timeslots) == 1
    assert req.timeslots[0].label == "seg_0800_0940"
    assert len(req.rooms) == 1
    assert req.rooms[0].capacity == 40
    assert len(req.groups) == 1
    assert req.groups[0].type == "single"
    assert req.groups[0].preassigned_room_id is None


def test_solve_request_invalid_missing_field() -> None:
    payload = {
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
        "timeslots": [],
        "rooms": [],
        # "groups" intentionally omitted
    }

    with pytest.raises(ValidationError) as exc_info:
        SolveRequest.model_validate(payload)

    assert "groups" in str(exc_info.value)


def test_solve_request_invalid_bad_type() -> None:
    payload = {
        "meta": {
            "version": "1.0.0",
            "school_term_id": 42,
            "webhook_url": "http://laravel-app/api/webhooks/allocation-result",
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
            {"id": 1, "name": "B09", "capacity": -5},  # invalid negative capacity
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

    with pytest.raises(ValidationError) as exc_info:
        SolveRequest.model_validate(payload)

    assert "capacity" in str(exc_info.value)


def test_solve_response_valid() -> None:
    payload = {
        "job_id": "uuid-1234-5678",
        "status": "optimal",
        "solve_time_seconds": 124.5,
        "solutions_found": 14,
        "objective_value": 450.5,
        "allocations": [
            {"group_id": 101, "room_id": 1},
        ],
        "unassigned_groups": [],
        "suggestions": [
            {"group_id": 310, "timeslot_id": 4, "suggested_room_id": 2},
        ],
    }

    resp = SolveResponse.model_validate(payload)
    assert resp.job_id == "uuid-1234-5678"
    assert resp.status == "optimal"
    assert resp.solve_time_seconds == 124.5
    assert resp.allocations[0].group_id == 101
    assert resp.suggestions[0].suggested_room_id == 2


def test_solve_error_response_valid() -> None:
    payload = {
        "job_id": "uuid-1234-5678",
        "status": "error",
        "message": "Something went wrong",
        "trace": "Traceback (most recent call last): ...",
    }

    resp = SolveErrorResponse.model_validate(payload)
    assert resp.status == "error"
    assert resp.message == "Something went wrong"


def test_config_negative_time_limit() -> None:
    with pytest.raises(ValidationError):
        Config.model_validate(
            {
                "strict_capacity": False,
                "block_b_restriction_for_pos": True,
                "block_a_restriction_for_freshmen": False,
                "undergrad_in_block_a_penalty": 0.0,
                "pos_in_block_b_penalty": 0.0,
                "waste_penalty": 1.0,
                "claustrophobia_penalty": 0.0,
                "comfort_zone_min_percent": 10.0,
                "comfort_zone_max_percent": 25.0,
                "split_class_penalty": 0.0,
                "split_cohort_penalty": 0.0,
                "unassigned_penalty": 100.0,
                "time_limit_seconds": 0,
            }
        )


def test_group_invalid_type() -> None:
    with pytest.raises(ValidationError):
        Group.model_validate(
            {
                "id": 101,
                "type": "invalid_type",
                "class_ids": [101],
                "coddis": "MAC0110",
                "tiptur": "Graduacao",
                "demand": 55,
                "is_freshmen": False,
                "timeslot_ids": [0],
                "preassigned_room_id": None,
                "same_room_cohort": None,
            }
        )


def test_room_default_available_for_auto() -> None:
    payload = {"id": 1, "name": "B09", "capacity": 40}
    room = Room.model_validate(payload)
    assert room.available_for_auto is True


def test_room_available_for_auto_false() -> None:
    payload = {"id": 1, "name": "B09", "capacity": 40, "available_for_auto": False}
    room = Room.model_validate(payload)
    assert room.available_for_auto is False


def _base_request_payload(version: str) -> dict:
    return {
        "meta": {
            "version": version,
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


def test_solve_request_accepts_legacy_v1_0_0_payload() -> None:
    req = SolveRequest.model_validate(_base_request_payload("1.0.0"))
    assert req.meta.version == "1.0.0"
    assert req.meta.generated_at is None
    assert req.meta.builder_class is None
    assert req.groups[0].nomdis is None
    assert req.groups[0].codtur is None
    assert req.groups[0].historical_adjustment_applied is False
    assert req.groups[0].historical_adjustment_metadata is None


def test_solve_request_accepts_v1_1_0_with_optional_fields() -> None:
    payload = _base_request_payload("1.1.0")
    payload["meta"]["generated_at"] = "2026-06-18T13:57:44-03:00"
    payload["meta"]["builder_class"] = "App\\Services\\RoomAllocationPayloadBuilder"
    group = payload["groups"][0]
    group["nomdis"] = "Introdução à Computação"
    group["codtur"] = "2022247"
    group["historical_adjustment_applied"] = True
    group["historical_adjustment_metadata"] = {"source": "historico", "delta": 2}

    req = SolveRequest.model_validate(payload)
    assert req.meta.version == "1.1.0"
    assert req.meta.generated_at == "2026-06-18T13:57:44-03:00"
    assert req.meta.builder_class == "App\\Services\\RoomAllocationPayloadBuilder"
    assert req.groups[0].nomdis == "Introdução à Computação"
    assert req.groups[0].codtur == "2022247"
    assert req.groups[0].historical_adjustment_applied is True
    assert req.groups[0].historical_adjustment_metadata == {
        "source": "historico",
        "delta": 2,
    }


def test_solve_request_accepts_historical_adjustment_metadata_list() -> None:
    payload = _base_request_payload("1.1.0")
    group = payload["groups"][0]
    group["historical_adjustment_applied"] = True
    group["historical_adjustment_metadata"] = [
        {
            "class_id": 3092,
            "coddis": "MAP2110",
            "codtur": "2026144",
            "estmtr": 35,
            "adjusted_demand": 48,
            "method": "average_plus_stddev",
        }
    ]

    req = SolveRequest.model_validate(payload)
    assert req.groups[0].historical_adjustment_applied is True
    assert req.groups[0].historical_adjustment_metadata == [
        {
            "class_id": 3092,
            "coddis": "MAP2110",
            "codtur": "2026144",
            "estmtr": 35,
            "adjusted_demand": 48,
            "method": "average_plus_stddev",
        }
    ]


def test_solve_request_accepts_v1_1_0_without_optional_fields() -> None:
    req = SolveRequest.model_validate(_base_request_payload("1.1.0"))
    assert req.meta.version == "1.1.0"
    assert req.meta.generated_at is None
    assert req.meta.builder_class is None
    assert req.groups[0].nomdis is None
    assert req.groups[0].codtur is None
    assert req.groups[0].historical_adjustment_applied is False
    assert req.groups[0].historical_adjustment_metadata is None


def test_config_does_not_declare_priority_weight() -> None:
    assert "priority_weight" not in Config.model_fields


def test_solve_request_ignores_unknown_extras_including_priority_weight() -> None:
    payload = _base_request_payload("1.1.0")
    payload["config"]["priority_weight"] = 7
    payload["config"]["campo_desconhecido"] = "x"
    payload["meta"]["campo_desconhecido"] = "x"
    payload["groups"][0]["priority_weight"] = 3
    payload["groups"][0]["campo_desconhecido"] = "x"
    payload["campo_desconhecido"] = "x"

    req = SolveRequest.model_validate(payload)
    assert req.meta.version == "1.1.0"
    assert not hasattr(req.config, "priority_weight")
    assert not hasattr(req.config, "campo_desconhecido")
    assert not hasattr(req.meta, "campo_desconhecido")
    assert not hasattr(req.groups[0], "campo_desconhecido")
    assert not hasattr(req, "campo_desconhecido")


def test_input_schemas_declare_extra_ignore() -> None:
    from app.api.schemas import Meta

    for schema in (Meta, Config, Group, SolveRequest):
        assert schema.model_config.get("extra") == "ignore"


def test_solve_request_missing_required_optional_group_fields_still_rejected() -> None:
    payload = _base_request_payload("1.1.0")
    del payload["groups"][0]["coddis"]
    with pytest.raises(ValidationError) as exc_info:
        SolveRequest.model_validate(payload)
    assert "coddis" in str(exc_info.value)


def test_optional_fields_are_not_forwarded_to_internal_structures() -> None:
    from app.worker.processor import _to_internal_groups

    payload = _base_request_payload("1.1.0")
    payload["groups"][0]["nomdis"] = "Introdução à Computação"
    payload["groups"][0]["codtur"] = "2022247"
    payload["groups"][0]["historical_adjustment_applied"] = True
    payload["groups"][0]["historical_adjustment_metadata"] = {"source": "historico"}
    req = SolveRequest.model_validate(payload)

    groups = _to_internal_groups(req.groups)
    assert len(groups) == 1
    for field in (
        "nomdis",
        "codtur",
        "historical_adjustment_applied",
        "historical_adjustment_metadata",
    ):
        assert not hasattr(groups[0], field)
