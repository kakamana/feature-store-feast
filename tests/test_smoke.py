from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_pit_join_no_leakage():
    """A correct PIT-join must have leakage_rate == 0."""
    from feature_store_demo.data import generate_feature_logs, generate_pit_requests
    from feature_store_demo.features import (
        get_offline_training_set,
        leakage_rate,
    )

    fl = generate_feature_logs(n_rows=5_000, seed=42)
    pit = generate_pit_requests(fl, n_requests=1_000, seed=42)
    train = get_offline_training_set(pit, fl)
    leak = leakage_rate(train, pit, fl)
    assert leak == 0.0


def test_naive_baseline_does_leak():
    """The wrong-on-purpose baseline should leak some rows -> proves PIT join matters."""
    from feature_store_demo.data import generate_feature_logs, generate_pit_requests
    from feature_store_demo.features import naive_leakage_rate

    fl = generate_feature_logs(n_rows=5_000, seed=42)
    pit = generate_pit_requests(fl, n_requests=1_000, seed=42)
    naive_leak = naive_leakage_rate(pit, fl)
    assert naive_leak > 0.0


def test_online_offline_parity():
    """Online lookup at max(valid_from) must match offline PIT-join values."""
    from feature_store_demo.data import generate_feature_logs, generate_pit_requests
    from feature_store_demo.features import materialize_online, parity_check

    fl = generate_feature_logs(n_rows=5_000, seed=42)
    pit = generate_pit_requests(fl, n_requests=1_000, seed=42)
    online = materialize_online(fl)
    out = parity_check(pit, fl, online, sample_size=200)
    assert out["parity_rate"] >= 0.99  # near-exact even on small sample
