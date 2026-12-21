from unittest.mock import Mock
import scripts.ult_report.dispatch as d


def test_claim_is_exclusive(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "folder", lambda k: tmp_path)
    monkeypatch.setattr(d, "worker", "first")
    assert d.claim("t12") and d.claim("t12")
    monkeypatch.setattr(d, "worker", "second")
    assert not d.claim("t12")


def test_gpu_count_and_occupancy(monkeypatch):
    monkeypatch.setattr(d, "num_gpus", 1)
    mock = Mock(side_effect=["", "28", "987", "28", "", "75000", "", "28"])
    monkeypatch.setattr(d.sp, "check_output", mock)
    assert d.free()
    assert not d.free()
    assert not d.free()
    monkeypatch.setattr(d, "num_gpus", 8)
    assert not d.free()


def test_training_reservation(monkeypatch):
    monkeypatch.setattr(d, "training", "s24-rtx-t24")
    monkeypatch.setattr(d.Path, "is_file", lambda p: True)
    store = Mock()
    monkeypatch.setattr(d, "SQLiteJobStore", lambda path: store)
    monkeypatch.setattr(d, "stop_requested", lambda p: False)
    store.get_admin_lock.return_value = None
    for status in ("running", "pending", "failed", "done"):
        store.load_jobs.return_value = [Mock(status=status)]
        assert d.reserved() == (status != "done")
    store.get_admin_lock.return_value = "hold"
    assert d.reserved()


def test_order():
    assert d.order[:5] == ["t12", "t24", "a00", "a01", "a06"]
    assert len(set(d.order)) == len(d.order) == 28


def test_stall_requires_sustained_busy_work():
    from scripts.ult_report.progress import spin
    previous = dict(engine=8, api=7, port=4040, util=100, num_requests_running=5,
                    generation_tokens_total=780, prompt_tokens_total=200,
                    request_success_total=1, time=100, spin=135)
    current = dict(previous, time=115)
    assert spin(previous, current) == 150
    for change in (dict(engine=9), dict(time=180), dict(util=40),
                   dict(prompt_tokens_total=201), dict(num_requests_running=0),
                   dict(generation_tokens_total=781), dict(request_success_total=2)):
        assert spin(previous, current | change) == 0


def test_single_gpu_shard_order():
    from scripts.ult_report.rtx_plans import mixed
    jobs = [Mock(job_id=i, deps=(), action=Mock(value=action))
            for i, action in enumerate(["eval_standard"]*85+["eval_dfm_ifeval"]*32)]
    result = mixed(jobs)
    assert set(result) == set(jobs)
    assert sum(j.action.value == "eval_dfm_ifeval" for j in result[:10]) == 4
    assert mixed(result) == result
