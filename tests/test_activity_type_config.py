"""Regression: ActivityType must serialize/validate as bare values (#49)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.selfie.schedule_provider import ActivityType
from core.config.models import MaisArtConfig, SelfieSection


def test_activity_type_str_is_value_not_member_name() -> None:
    assert str(ActivityType.SLEEPING) == "sleeping"
    assert f"{ActivityType.BATHING}" == "bathing"


def test_activity_type_accepts_legacy_member_name_strings() -> None:
    assert ActivityType("ActivityType.SLEEPING") is ActivityType.SLEEPING
    assert ActivityType("sleeping") is ActivityType.SLEEPING


def test_default_config_roundtrip_with_strified_enums() -> None:
    """Simulate host/WebUI that stringifies enums before re-validating."""
    raw = MaisArtConfig().model_dump(mode="python")

    def stringify(obj):
        if isinstance(obj, ActivityType):
            return str(obj)
        if isinstance(obj, dict):
            return {k: stringify(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [stringify(v) for v in obj]
        return obj

    # Even if something used the old broken str(), _missing_ recovers.
    broken = MaisArtConfig().model_dump(mode="python")

    def bad_stringify(obj):
        if isinstance(obj, ActivityType):
            return f"ActivityType.{obj.name}"
        if isinstance(obj, dict):
            return {k: bad_stringify(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [bad_stringify(v) for v in obj]
        return obj

    good = stringify(raw)
    recovered = MaisArtConfig.model_validate(good)
    assert recovered.selfie.disabled_activity_types == [
        ActivityType.SLEEPING,
        ActivityType.BATHING,
    ]

    legacy = bad_stringify(broken)
    assert legacy["selfie"]["disabled_activity_types"] == [
        "ActivityType.SLEEPING",
        "ActivityType.BATHING",
    ]
    recovered_legacy = MaisArtConfig.model_validate(legacy)
    assert recovered_legacy.selfie.disabled_activity_types == [
        ActivityType.SLEEPING,
        ActivityType.BATHING,
    ]


def test_selfie_section_accepts_legacy_disabled_types() -> None:
    section = SelfieSection.model_validate(
        {
            "disabled_activity_types": ["ActivityType.SLEEPING", "ActivityType.BATHING"],
            "activity_rules": [
                {
                    "activity_type": "ActivityType.WORKING",
                    "selfie_style": "photo",
                    "outfit": "neat work clothes",
                }
            ],
        }
    )
    assert section.disabled_activity_types[0] is ActivityType.SLEEPING
    assert section.activity_rules[0].activity_type is ActivityType.WORKING
