"""Harbor export: structure, format and the verifier contract.

These tests validate the package layout only. They do NOT replace a run
against a real Harbor install - see harbor_adapter/README.md.
"""

import tomllib

from harbor_adapter.export import export_task

TASK = {
    "id": 42,
    "category": "bar",
    "difficulty": "easy",
    "question": "Which bar is the tallest?",
    "question_format": "mc",
    "options": ["Apples", "Pears", "Plums"],
    "ground_truth": "Plums",
    "seed": 12345,
    "tolerance": 0.0,
    "image_path": None,  # supplied via image_file below
}


def _png(tmp_path):
    from PIL import Image

    path = tmp_path / "source.png"
    Image.new("RGB", (16, 16), (30, 60, 200)).save(path)
    return path


def test_export_produces_the_harbor_layout(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    for rel in ("task.toml", "instruction.md",
                "environment/Dockerfile", "environment/image.png",
                "tests/test.sh", "solution/solve.sh"):
        assert (folder / rel).exists(), f"missing {rel}"
    assert folder.name == "bar_0042"


def test_task_toml_parses_and_declares_schema(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    with open(folder / "task.toml", "rb") as fh:
        data = tomllib.load(fh)
    assert data["schema_version"] == "1.4"
    assert data["task"]["name"] == "visiobench/bar-0042"
    assert data["metadata"]["category"] == "bar"
    assert data["metadata"]["seed"] == 12345
    # The answer must never be in task.toml's instruction fields:
    assert "Plums" not in data["task"]["description"]


def test_instruction_never_contains_the_answer(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    instruction = (folder / "instruction.md").read_text(encoding="utf-8")
    assert "/app/image.png" in instruction
    assert "/app/answer.txt" in instruction
    assert "a) Apples" in instruction
    # ground truth ("Plums") must not leak into the instruction...
    # (it is one of the shown options, so check it is not quoted as the answer)
    assert "answer is Plums" not in instruction
    assert "ground" not in instruction.lower()


def test_verifier_writes_reward_and_embeds_ground_truth(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    test_sh = (folder / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "/logs/verifier/reward.txt" in test_sh
    assert "EXPECTED='Plums'" in test_sh          # from the Python engine
    assert "FORMAT='mc'" in test_sh
    assert "echo 0 > /logs/verifier/reward.txt" in test_sh


def test_solution_writes_the_oracle_answer(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    solve = (folder / "solution" / "solve.sh").read_text(encoding="utf-8")
    assert "/app/answer.txt" in solve
    assert "Plums" in solve


def test_dockerfile_places_image_at_app(tmp_path):
    folder = export_task(TASK, tmp_path / "out", image_file=_png(tmp_path))
    dockerfile = (folder / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY image.png /app/image.png" in dockerfile
    copied = (folder / "environment" / "image.png").read_bytes()
    assert copied[:8] == b"\x89PNG\r\n\x1a\n"


def test_export_overwrites_previous_folder(tmp_path):
    out = tmp_path / "out"
    first = export_task(TASK, out, image_file=_png(tmp_path))
    (first / "stale.txt").write_text("leftover", encoding="utf-8")
    second = export_task(TASK, out, image_file=_png(tmp_path))
    assert not (second / "stale.txt").exists()


def test_shell_quoting_survives_quotes_in_answer(tmp_path):
    tricky = dict(TASK, ground_truth="O'Brien's answer")
    folder = export_task(tricky, tmp_path / "out", image_file=_png(tmp_path))
    test_sh = (folder / "tests" / "test.sh").read_text(encoding="utf-8")
    assert "O'\\''Brien" in test_sh  # single quotes safely escaped
