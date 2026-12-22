import json
from pathlib import Path

import pytest

OUTPUT_DIR = Path("outputs/test_results")


@pytest.fixture
def save_test_result():
    def _save(test_name: str, result: dict) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        output_file = OUTPUT_DIR / f"{test_name}.json"
        output_file.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return _save