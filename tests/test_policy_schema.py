from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas.policy import CreatorPolicy, DifficultyParameters, PolicyMetadata, TopicWeights


def test_valid_default_policy() -> None:
    policy = CreatorPolicy()
    assert policy.metadata.revision == 0
    assert policy.metadata.last_updated_round == 0
    assert policy.topic_weights.sports == 0.25
    assert policy.difficulty.word_familiarity == 0.5


def test_valid_custom_policy() -> None:
    policy = CreatorPolicy(
        metadata=PolicyMetadata(schema_version="1.0.0", revision=2, last_updated_round=2),
        topic_weights=TopicWeights(sports=0.4, entertainment=0.3, current_affairs=0.2, other=0.1),
        difficulty=DifficultyParameters(word_familiarity=0.8, clue_directness=0.7, clue_specificity=0.6),
    )
    assert policy.metadata.revision == 2
    assert policy.topic_weights.sports == 0.4


def test_invalid_topic_weights_rejected() -> None:
    with pytest.raises(ValidationError):
        TopicWeights(sports=1.5)
    with pytest.raises(ValidationError):
        TopicWeights(entertainment=-0.1)


def test_negative_revision_rejected() -> None:
    with pytest.raises(ValidationError):
        PolicyMetadata(revision=-1)


def test_invalid_normalized_difficulty_rejected() -> None:
    with pytest.raises(ValidationError):
        DifficultyParameters(word_familiarity=1.2)
    with pytest.raises(ValidationError):
        DifficultyParameters(clue_directness=-0.2)


def test_invalid_metadata_rejected() -> None:
    with pytest.raises(ValidationError):
        PolicyMetadata(schema_version="")


def test_policy_persistence_round_trip(tmp_path: Path) -> None:
    policy = CreatorPolicy(
        metadata=PolicyMetadata(revision=3, last_updated_round=3),
        difficulty=DifficultyParameters(word_familiarity=0.75, clue_directness=0.65, clue_specificity=0.55),
    )
    out_file = tmp_path / "creator_policy.json"
    out_file.write_text(policy.model_dump_json(indent=2), encoding="utf-8")
    loaded = CreatorPolicy.model_validate_json(out_file.read_text(encoding="utf-8"))
    assert loaded == policy


def test_all_zero_topic_weights_rejected() -> None:
    with pytest.raises(ValidationError):
        TopicWeights(sports=0.0, entertainment=0.0, current_affairs=0.0, other=0.0)


def test_unexpected_extra_policy_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        CreatorPolicy.model_validate({"unknown_key": 123})
