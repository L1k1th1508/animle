import json
from pathlib import Path
import pytest
from engine.bfs import bfs_adjacency_list, bfs_tiered_hints

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def test_bfs_adjacency_list():
    sample_relationships = [
        {"character_a": "a", "character_b": "b", "relationship_type": "friend"},
        {"character_a": "b", "character_b": "c", "relationship_type": "rival"},
    ]
    adj = bfs_adjacency_list(sample_relationships)
    assert "b" in adj["a"]
    assert "a" in adj["b"]
    assert "c" in adj["b"]
    assert "b" in adj["c"]

def test_bfs_tiered_hints():
    sample_relationships = [
        {"character_a": "a", "character_b": "b"},
        {"character_a": "b", "character_b": "c"},
        {"character_a": "c", "character_b": "d"},
    ]
    adj = bfs_adjacency_list(sample_relationships)
    tiers = bfs_tiered_hints("a", adj, max_depth=2)
    assert tiers[1] == ["b"]
    assert tiers[2] == ["c"]

def test_bfs_missing_target():
    adj = {"a": ["b"]}
    with pytest.raises(ValueError):
        bfs_tiered_hints("nonexistent", adj)

def test_bfs_with_actual_relationship_data():
    rel_path = DATA_DIR / "relationship.json"
    assert rel_path.exists(), "relationship.json should exist in data dir"
    with open(rel_path, "r", encoding="utf-8") as f:
        relationships = json.load(f)
    adj = bfs_adjacency_list(relationships)
    assert "mha_deku" in adj
    tiers = bfs_tiered_hints("mha_deku", adj, max_depth=2)
    assert 1 in tiers
    assert len(tiers[1]) > 0
