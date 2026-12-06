"""API: valid requests, bad requests, hidden answers, missing key."""

FORBIDDEN_KEYS = {"ground_truth", "spec_json"}


def test_health_reports_ok_without_key(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["gemini_key_set"] is False
    assert sorted(body["categories"]) == sorted(
        ["bar", "pie", "line", "geometry", "counting", "spatial", "table"])


def test_generate_returns_all_seven_categories(client, make_task):
    tasks = make_task(count=7, difficulty="medium")
    assert len(tasks) == 7
    assert sorted(t["category"] for t in tasks) == sorted(
        ["bar", "pie", "line", "geometry", "counting", "spatial", "table"])
    for t in tasks:
        assert not (FORBIDDEN_KEYS & set(t.keys())), "generate leaked answers"
        assert t["image_url"].startswith("/api/tasks/")


def test_generate_count_over_cap_is_422(client):
    res = client.post("/api/tasks/generate", json={"count": 21})
    assert res.status_code == 422


def test_generate_zero_count_is_422(client):
    res = client.post("/api/tasks/generate", json={"count": 0})
    assert res.status_code == 422


def test_generate_unknown_category_is_422(client):
    res = client.post("/api/tasks/generate", json={"count": 1, "categories": ["nonsense"]})
    assert res.status_code == 422


def test_generate_unknown_difficulty_is_422(client):
    res = client.post("/api/tasks/generate", json={"count": 1, "difficulty": "impossible"})
    assert res.status_code == 422


def test_list_and_detail_never_leak_answers(client, make_task):
    made = make_task(count=3)
    res = client.get("/api/tasks")
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) == 3
    for row in rows:
        assert not (FORBIDDEN_KEYS & set(row.keys()))

    detail = client.get(f"/api/tasks/{made[0]['id']}")
    assert detail.status_code == 200
    assert not (FORBIDDEN_KEYS & set(detail.json().keys()))


def test_task_filters(client, make_task):
    make_task(count=2, difficulty="hard", categories=["bar"])
    make_task(count=3, difficulty="easy", categories=["pie"])
    res = client.get("/api/tasks", params={"category": "bar"})
    assert [t["category"] for t in res.json()] == ["bar", "bar"]
    res = client.get("/api/tasks", params={"difficulty": "easy"})
    assert len(res.json()) == 3
    res = client.get("/api/tasks", params={"category": "nope"})
    assert res.status_code == 422


def test_missing_task_is_404(client):
    assert client.get("/api/tasks/999999").status_code == 404
    assert client.get("/api/tasks/999999/image").status_code == 404
    assert client.post("/api/evaluations",
                       json={"task_id": 999999, "model_name": "manual",
                             "model_response": "x"}).status_code == 404


def test_image_endpoint_returns_png(client, make_task):
    tid = make_task()[0]["id"]
    res = client.get(f"/api/tasks/{tid}/image")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("image/")
    assert res.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_replay_reproduces_spec_and_image(client, make_task):
    tid = make_task(count=1, difficulty="medium")[0]["id"]
    res = client.get(f"/api/tasks/{tid}/replay")
    assert res.status_code == 200
    body = res.json()
    assert body["spec_match"] is True, body
    assert body["image_match"] is True, body


def test_manual_evaluation_requires_a_response(client, make_task):
    tid = make_task()[0]["id"]
    res = client.post("/api/evaluations", json={"task_id": tid, "model_name": "manual"})
    assert res.status_code == 422


def test_manual_wrong_then_right_reveals_ground_truth(client, make_task):
    tid = make_task()[0]["id"]

    res = client.post("/api/evaluations",
                      json={"task_id": tid, "model_name": "manual",
                            "model_response": "definitely not the answer"})
    assert res.status_code == 200
    ev = res.json()
    assert ev["is_correct"] is False
    assert ev["ground_truth"], "evaluation must reveal the answer"
    assert ev["question"]

    # The revealed truth must always grade as correct.
    res = client.post("/api/evaluations",
                      json={"task_id": tid, "model_name": "manual",
                            "model_response": ev["ground_truth"]})
    assert res.json()["is_correct"] is True


def test_unknown_model_is_422(client, make_task):
    tid = make_task()[0]["id"]
    res = client.post("/api/evaluations",
                      json={"task_id": tid, "model_name": "gpt-9000",
                            "model_response": "x"})
    assert res.status_code == 422


def test_gemini_without_key_is_400_and_records_nothing(client, make_task):
    tid = make_task()[0]["id"]
    res = client.post("/api/evaluations", json={"task_id": tid, "model_name": "gemini"})
    assert res.status_code == 400
    assert "GEMINI_API_KEY" in res.json()["detail"]
    # nothing recorded
    assert client.get("/api/evaluations").json() == []


def test_mock_evaluation_is_labelled(client, make_task):
    tid = make_task()[0]["id"]
    res = client.post("/api/evaluations", json={"task_id": tid, "model_name": "mock"})
    assert res.status_code == 200
    ev = res.json()
    assert ev["model_response"].startswith("[MOCKED")
    assert ev["is_correct"] in (True, False)


def test_history_lists_evaluations_with_answers(client, make_task):
    tid = make_task()[0]["id"]
    client.post("/api/evaluations",
                json={"task_id": tid, "model_name": "manual", "model_response": "x"})
    res = client.get("/api/evaluations")
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) == 1
    assert "ground_truth" in rows[0]  # reveal is allowed here


def test_benchmark_run_with_mock(client):
    res = client.post("/api/benchmark/run",
                      json={"per_category": 1, "difficulty": "easy", "model_name": "mock"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["generated"] == 7
    assert body["evaluated"] == 7
    assert body["correct"] + body["incorrect"] == 7
    assert body["accuracy"] is not None
    assert all(r["model_response"].startswith("[MOCKED") for r in body["results"])


def test_benchmark_rejects_manual_and_keyless_gemini(client):
    res = client.post("/api/benchmark/run",
                      json={"per_category": 1, "model_name": "manual"})
    assert res.status_code == 422
    res = client.post("/api/benchmark/run",
                      json={"per_category": 1, "model_name": "gemini"})
    assert res.status_code == 400
    res = client.post("/api/benchmark/run",
                      json={"per_category": 1, "model_name": "hal-9000"})
    assert res.status_code == 422


def test_analytics_counts_match_raw_rows(client, make_task):
    make_task(count=7, difficulty="medium")
    tid = make_task(count=1)[0]["id"]
    client.post("/api/evaluations",
                json={"task_id": tid, "model_name": "manual", "model_response": "x"})
    client.post("/api/evaluations", json={"task_id": tid, "model_name": "mock"})

    res = client.get("/api/analytics")
    assert res.status_code == 200
    an = res.json()
    assert an["tasks"]["total"] == 8
    assert an["evaluations"]["total"] == 2
    counts = an["evaluations"]
    assert counts["correct"] + counts["incorrect"] + counts["errors"] == counts["total"]
    assert counts["accuracy"] is not None
    assert len(an["recent"]) == 2
