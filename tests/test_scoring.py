import pytest
from app.services.scoring_service import calculate_weighted_score


def test_weighted_score_all_five():
    scores = {
        "role_knowledge": {"score": 5},
        "problem_solving": {"score": 5},
        "communication": {"score": 5},
        "practical_experience": {"score": 5},
        "adaptability": {"score": 5},
    }
    assert calculate_weighted_score(scores) == 100.0


def test_weighted_score_mixed_values():
    scores = {
        "role_knowledge": {"score": 4},
        "problem_solving": {"score": 3},
        "communication": {"score": 4},
        "practical_experience": {"score": 3},
        "adaptability": {"score": 2},
    }
    assert calculate_weighted_score(scores) == 68.0


def test_missing_category_is_rejected():
    with pytest.raises(ValueError, match="Missing required category"):
        calculate_weighted_score({"role_knowledge": {"score": 5}})
