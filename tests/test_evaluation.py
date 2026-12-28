from hell_strip_planting.evaluation import evaluate_block, metrics


def test_metrics_undefined_and_partial_match() -> None:
    assert metrics(0, 0, 0) == dict.fromkeys(("precision", "recall", "f1", "iou"))
    assert metrics(2, 1, 1) == {
        "precision": 2 / 3,
        "recall": 2 / 3,
        "f1": 2 / 3,
        "iou": 0.5,
    }


def test_evaluation_excludes_uncertain_and_outside_windows() -> None:
    bounds = [-95.4115, 30.2165, -95.4105, 30.2175]

    def feature(role: str, w: float, e: float, name: str) -> dict:
        return {
            "id": name,
            "properties": {"role": role},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [w, bounds[1]],
                        [e, bounds[1]],
                        [e, bounds[3]],
                        [w, bounds[3]],
                        [w, bounds[1]],
                    ]
                ],
            },
        }

    review = feature("review_area", bounds[0], -95.4110, "review")
    truth = feature("strip", bounds[0], -95.41125, "truth")
    excluded = feature("uncertain_area", -95.41125, -95.4110, "uncertain")
    outside = feature("strip", -95.4109, bounds[2], "outside")
    result = evaluate_block(
        bounds, [review, truth, excluded], [truth, excluded, outside]
    )
    assert result["tp"] > 0
    assert result["fp"] == result["fn"] == 0
    assert result["unscored_prediction_ids"] == ["uncertain", "outside"]
    assert result["metrics"] == dict.fromkeys(("precision", "recall", "f1", "iou"), 1.0)
