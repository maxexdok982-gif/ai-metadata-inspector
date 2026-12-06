from app.core.comparison import compare_values


def test_identical_values():

    assert compare_values({"author": "Test"}, {"author": "Test"}) == []


def test_modified_value():

    changes = compare_values({"author": "First"}, {"author": "Second"})

    assert len(changes) == 1
    assert changes[0]["type"] == "modified"


def test_removed_value():

    changes = compare_values({"author": "Test"}, {})

    assert changes[0]["type"] == "removed"


def test_added_value():

    changes = compare_values({}, {"author": "Test"})

    assert changes[0]["type"] == "added"


def test_nested_comparison():

    changes = compare_values({"core": {"revision": 1}}, {"core": {"revision": 2}})

    assert changes[0]["path"] == "core.revision"


def test_multiple_changes():

    changes = compare_values({"a": 1, "b": 2}, {"a": 3, "c": 4})

    assert len(changes) == 3
