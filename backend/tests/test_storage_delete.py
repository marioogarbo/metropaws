"""storage.delete_upload — what it will remove, and what it refuses to touch.

The refusals matter more than the removals. This function takes a URL out of a
database row and turns it into a filesystem path and an HTTP path, so anything
it accepts that we did not write is a delete aimed somewhere we do not own.

Nothing here reaches the network: the Supabase branch is only taken for URLs
carrying the configured Supabase prefix, and these tests use the local one.
"""
import os

import pytest

from app import storage


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    """Point storage at a scratch directory with one file already in it."""
    monkeypatch.setattr(storage, "UPLOAD_DIR", str(tmp_path))
    monkeypatch.setattr(storage, "BASE_URL", "http://localhost:8000")
    subdir = tmp_path / "photos"
    subdir.mkdir()
    stored = subdir / "abc-123.jpg"
    stored.write_bytes(b"jpeg-bytes")
    return stored


def test_a_stored_file_is_removed(upload_dir):
    removed = storage.delete_upload("http://localhost:8000/uploads/photos/abc-123.jpg")

    assert removed is True
    assert not os.path.exists(upload_dir)


def test_a_missing_file_reports_false_without_raising(upload_dir):
    """Best effort: an account closure must not fail because a file is gone."""
    assert storage.delete_upload("http://localhost:8000/uploads/photos/gone.jpg") is False


def test_an_empty_url_is_ignored(upload_dir):
    assert storage.delete_upload("") is False


def test_a_foreign_url_is_refused(upload_dir):
    """A URL from some other host is not ours to delete."""
    assert storage.delete_upload("https://example.test/photos/abc-123.jpg") is False
    assert os.path.exists(upload_dir)


def test_path_traversal_is_refused(upload_dir, tmp_path):
    """The key reaches os.path.join, so `..` must never survive parsing."""
    outside = tmp_path.parent / "escape.txt"
    outside.write_text("do not delete me")

    removed = storage.delete_upload(
        "http://localhost:8000/uploads/../" + outside.name
    )

    assert removed is False
    assert outside.exists()


def test_a_query_string_does_not_defeat_the_match(upload_dir):
    """Signed or cache-busted URLs still name the same object."""
    removed = storage.delete_upload(
        "http://localhost:8000/uploads/photos/abc-123.jpg?v=2"
    )

    assert removed is True


def test_supabase_urls_are_recognised_as_ours(monkeypatch):
    """The key is recovered from a public Supabase URL rather than rejected."""
    monkeypatch.setattr(storage, "SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setattr(storage, "SUPABASE_BUCKET", "uploads")

    key = storage._key_from_url(
        "https://proj.supabase.co/storage/v1/object/public/uploads/photos/abc-123.jpg"
    )

    assert key == "photos/abc-123.jpg"


def test_a_different_supabase_bucket_is_refused(monkeypatch):
    monkeypatch.setattr(storage, "SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setattr(storage, "SUPABASE_BUCKET", "uploads")

    key = storage._key_from_url(
        "https://proj.supabase.co/storage/v1/object/public/other-bucket/photos/abc.jpg"
    )

    assert key is None
