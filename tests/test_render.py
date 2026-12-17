"""Tests for auditviz.render.finish (written 2026-12-09)."""

from auditviz import render


def test_finish_escapes_fffd_and_is_idempotent(tmp_path):
    p = tmp_path / "page.html"
    p.write_text(
        "<html><head><title>x</title></head><body><script>a=/\ufffd/g</script>", encoding="utf-8"
    )
    render.finish(p)
    s = p.read_text(encoding="utf-8")
    assert "\ufffd" not in s and "/\\uFFFD/g" in s
    render.finish(p)
    assert p.read_text(encoding="utf-8") == s
