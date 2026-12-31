import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts" / "inventory_repository_tree.py"
spec = importlib.util.spec_from_file_location("inventory_repository_tree", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class FakeGitHub:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
    def get(self, path):
        self.calls.append(path)
        value = self.responses[path]
        if isinstance(value, Exception):
            raise value
        return value

class TreeInventoryTests(unittest.TestCase):
    def test_recursive_tree_without_truncation(self):
        client = FakeGitHub({
            "/repos/o/r/git/trees/root?recursive=1": {
                "truncated": False,
                "tree": [{"path":"a.txt","type":"blob","mode":"100644","sha":"a"*40,"size":3}]
            }
        })
        entries, errors = mod.enumerate_tree(client, "o", "r", "root")
        self.assertEqual(errors, [])
        self.assertEqual(entries[0]["path"], "a.txt")
        self.assertEqual(len(client.calls), 1)

    def test_truncated_tree_falls_back_and_preserves_paths(self):
        client = FakeGitHub({
            "/repos/o/r/git/trees/root?recursive=1": {"truncated": True, "tree": []},
            "/repos/o/r/git/trees/root": {"truncated": False, "tree": [
                {"path":"docs","type":"tree","mode":"040000","sha":"b"*40},
                {"path":"README.md","type":"blob","mode":"100644","sha":"c"*40,"size":4}
            ]},
            "/repos/o/r/git/trees/"+("b"*40): {"truncated": False, "tree": [
                {"path":"guide.md","type":"blob","mode":"100644","sha":"d"*40,"size":5}
            ]}
        })
        entries, errors = mod.enumerate_tree(client, "o", "r", "root")
        self.assertEqual(errors, [])
        self.assertEqual({x["path"] for x in entries}, {"docs", "README.md", "docs/guide.md"})

    def test_subtree_failure_is_partial_not_silently_complete(self):
        client = FakeGitHub({
            "/repos/o/r/git/trees/root?recursive=1": {"truncated": True, "tree": []},
            "/repos/o/r/git/trees/root": RuntimeError("rate limited")
        })
        entries, errors = mod.enumerate_tree(client, "o", "r", "root")
        self.assertEqual(entries, [])
        self.assertTrue(errors)
        self.assertIn("rate limited", errors[0])

    def test_tree_entry_failure_raises(self):
        client = FakeGitHub({
            "/repos/o/r/git/trees/root": {"truncated": True, "tree": []}
        })
        with self.assertRaises(RuntimeError):
            mod.tree_entries(client, "o", "r", "root")

if __name__ == "__main__":
    unittest.main()
