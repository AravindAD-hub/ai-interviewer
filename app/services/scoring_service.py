WEIGHTS = {
    "role_knowledge": 0.30,
    "problem_solving": 0.20,
    "communication": 0.20,
    "practical_experience": 0.20,
    "adaptability": 0.10,
}


def calculate_weighted_score(category_scores: dict) -> float:
    total = 0.0
    for category, weight in WEIGHTS.items():
        item = category_scores.get(category)
        if not item:
            raise ValueError(f"Missing required category: {category}")
        score = float(item["score"] if isinstance(item, dict) else item.score)
        total += (score / 5.0) * 100.0 * weight
    return round(total, 1)
