import json

from scraper import config, state


def test_roundtrip(tmp_path, monkeypatch):
    f = tmp_path / "seen.json"
    monkeypatch.setattr(config, "STATE_FILE", str(f))

    s = state.load()
    assert s == {}
    assert not state.is_seen(s, "pap:r123")

    state.mark_seen(s, "pap:r123", "Studio meublé")
    state.save(s)

    s2 = state.load()
    assert state.is_seen(s2, "pap:r123")
    assert s2["pap:r123"]["title"] == "Studio meublé"


def test_corrupt_file_resets(tmp_path, monkeypatch):
    f = tmp_path / "seen.json"
    f.write_text("{not json")
    monkeypatch.setattr(config, "STATE_FILE", str(f))
    assert state.load() == {}


def test_prune_keeps_most_recent(tmp_path, monkeypatch):
    f = tmp_path / "seen.json"
    monkeypatch.setattr(config, "STATE_FILE", str(f))
    monkeypatch.setattr(config, "MAX_STATE_ENTRIES", 10)

    s = {}
    for i in range(15):
        s[f"test:{i}"] = {"first_seen": f"2026-06-12T10:00:{i:02d}", "title": "t"}
    state.save(s)

    kept = json.loads(f.read_text())
    assert len(kept) == 10
    assert "test:14" in kept and "test:0" not in kept
