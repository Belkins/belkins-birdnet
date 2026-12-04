"""The gallery Easter egg's load-bearing properties.

  1. The id charset pin IS the traversal guard — "../", absolute paths,
     dotfiles and current.png itself must die in validation, never at open().
  2. ensure_gallery_view appends the [views.gallery] table exactly once, at
     EOF (the one safe place for text-surgery tables), and is idempotent.
  3. show writes the gallery view token (the paint channel) and points the
     current symlink; remove cleans the photo, its thumb, AND a current
     symlink that referenced it.

Stdlib only; the PIL-dependent upload path is exercised only where PIL exists
(the Pi venv) and skipped on CI.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import panel_apply  # noqa: E402
import views  # noqa: E402

TOK = {"token": "t1"}


# --- 1. validation / traversal -------------------------------------------------

def test_traversal_ids_die_in_validation():
    for bad in ("../etc/passwd", "/abs/path", "a/b.png", ".hidden", "",
                "current.png", "a" * 70, "nul\x00byte"):
        req, reason = panel_apply.validate_gallery_request(
            {"action": "show", "id": bad, **TOK})
        assert req is None, bad


def test_unknown_action_and_keys_rejected():
    assert panel_apply.validate_gallery_request(
        {"action": "paint", "id": "g1.png", **TOK})[0] is None
    assert panel_apply.validate_gallery_request(
        {"action": "show", "id": "g1.png", "extra": 1, **TOK})[0] is None
    assert panel_apply.validate_gallery_request(
        {"action": "show", "id": "g1.png"})[0] is None  # no token


def test_good_request_passes():
    req, _ = panel_apply.validate_gallery_request(
        {"action": "remove", "id": "g123.png", **TOK})
    assert req == {"action": "remove", "id": "g123.png", "token": "t1"}


# --- 2. config table insertion --------------------------------------------------

def test_gallery_view_appends_once_at_eof():
    base = 'shoot_spa = true\n\n[views.all]\nshoot_budget_frac = 0.7\n'
    once = panel_apply.ensure_gallery_view(base)
    assert once.count("[views.gallery]") == 1
    assert once.index("[views.gallery]") > once.index("[views.all]")
    assert panel_apply.ensure_gallery_view(once) == once, "must be idempotent"


# --- 3. show / remove flows -----------------------------------------------------

def _setup(tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('shoot_spa = true\nshoot_zoom = 1.4\n')
    gal = tmp_path / "gallery"
    gal.mkdir()
    (gal / "g1.png").write_bytes(b"fakepng")
    return cfg, gal


def _greq(tmp_path, doc):
    p = tmp_path / "gallery-request.json"
    p.write_text(json.dumps(doc))
    return str(p)


def test_show_arms_the_view_and_symlink(tmp_path, monkeypatch):
    cfg, gal = _setup(tmp_path)
    monkeypatch.setattr(panel_apply, "GALLERY_CURRENT", str(gal / "current.png"))
    vf = tmp_path / "view.json"
    out = panel_apply.consume_gallery(
        str(cfg), str(vf), 4,
        upload_path=str(tmp_path / "nope.img"),
        req_path=_greq(tmp_path, {"action": "show", "id": "g1.png", **TOK}),
        gallery_dir=str(gal), thumbs_dir=str(tmp_path / "thumbs"))
    assert out.startswith("gallery: showing g1.png")
    assert "[views.gallery]" in cfg.read_text()
    assert os.readlink(str(gal / "current.png")) == str(gal / "g1.png")
    doc = views.read_view(str(vf))
    assert doc and doc["view"] == "gallery", "the paint channel must be armed"


def test_remove_cleans_photo_thumb_and_current(tmp_path, monkeypatch):
    cfg, gal = _setup(tmp_path)
    monkeypatch.setattr(panel_apply, "GALLERY_CURRENT", str(gal / "current.png"))
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    (thumbs / "g1.png").write_bytes(b"thumb")
    os.symlink(str(gal / "g1.png"), str(gal / "current.png"))
    out = panel_apply.consume_gallery(
        str(cfg), str(tmp_path / "view.json"), 4,
        upload_path=str(tmp_path / "nope.img"),
        req_path=_greq(tmp_path, {"action": "remove", "id": "g1.png", **TOK}),
        gallery_dir=str(gal), thumbs_dir=str(thumbs))
    assert out == "gallery: removed g1.png"
    assert not (gal / "g1.png").exists()
    assert not (thumbs / "g1.png").exists()
    assert not os.path.lexists(str(gal / "current.png")), "dangling current must go"


def test_show_missing_photo_is_soft(tmp_path):
    cfg, gal = _setup(tmp_path)
    out = panel_apply.consume_gallery(
        str(cfg), str(tmp_path / "view.json"), 4,
        upload_path=str(tmp_path / "nope.img"),
        req_path=_greq(tmp_path, {"action": "show", "id": "gX.png", **TOK}),
        gallery_dir=str(gal), thumbs_dir=str(tmp_path / "thumbs"))
    assert out == "gallery: no such photo gX.png"
    assert "[views.gallery]" not in cfg.read_text(), "no config surgery for a miss"


def test_corrupt_request_dropped(tmp_path):
    cfg, gal = _setup(tmp_path)
    p = tmp_path / "gallery-request.json"
    p.write_text("{not json")
    out = panel_apply.consume_gallery(
        str(cfg), str(tmp_path / "view.json"), 4,
        upload_path=str(tmp_path / "nope.img"),
        req_path=str(p), gallery_dir=str(gal), thumbs_dir=str(tmp_path / "t"))
    assert out == "gallery: corrupt request dropped"
    assert not p.exists()


def test_list_gallery_sorts_and_filters(tmp_path):
    gal = tmp_path / "g"
    gal.mkdir()
    for i, name in enumerate(("g1.png", "g2.png", "current.png", "..weird")):
        f = gal / name
        f.write_bytes(b"x")
        os.utime(f, (1000 + i, 1000 + i))
    got = panel_apply.list_gallery(str(gal))
    assert got == ["g2.png", "g1.png"]


def test_thumbs_regrow_after_tmpfs_wipe(tmp_path, monkeypatch):
    """/run is tmpfs: a reboot wipes the thumbs but not the photos. The
    daemon must regrow exactly the missing ones, or the panel's shelf shows
    a broken image per photo until the next upload."""
    gal = tmp_path / "gallery"
    gal.mkdir()
    (gal / "g1.png").write_bytes(b"x")
    (gal / "g2.png").write_bytes(b"x")
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    (thumbs / "g2.png").write_bytes(b"t")  # this one survived
    calls = []
    monkeypatch.setattr(panel_apply, "_thumb",
                        lambda src, gid, td: calls.append((src, gid, td)) or True)
    assert panel_apply.ensure_thumbs(str(gal), str(thumbs)) == 1
    assert calls == [(str(gal / "g1.png"), "g1.png", str(thumbs))], \
        "only the MISSING thumb is remade, from the photo's own path, into the thumbs dir"


def test_thumbs_regrow_from_the_expanded_home_path(tmp_path, monkeypatch):
    """The daemon's default gallery is ~/.birdframe/gallery, and PIL does not
    expand a tilde. If the unexpanded path reached _thumb, Image.open would
    fail, _thumb would fail soft, and no thumb would ever come back after a
    reboot — with nothing raised anywhere."""
    home = tmp_path / "home"
    gal = home / ".birdframe" / "gallery"
    gal.mkdir(parents=True)
    (gal / "g1.png").write_bytes(b"x")
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    monkeypatch.setenv("HOME", str(home))
    calls = []
    monkeypatch.setattr(panel_apply, "_thumb",
                        lambda src, gid, td: calls.append((src, gid, td)) or True)
    assert panel_apply.ensure_thumbs("~/.birdframe/gallery", str(thumbs)) == 1
    assert calls == [(str(gal / "g1.png"), "g1.png", str(thumbs))]


def test_a_thumb_that_failed_is_not_counted_as_made(tmp_path, monkeypatch):
    """_thumb fails soft (no PIL, an unreadable photo). ensure_thumbs returns
    how many thumbs were (re)made, so a failure must not count."""
    gal = tmp_path / "gallery"
    gal.mkdir()
    (gal / "g1.png").write_bytes(b"x")
    (gal / "g2.png").write_bytes(b"x")
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    monkeypatch.setattr(panel_apply, "_thumb",
                        lambda src, gid, td: gid == "g2.png")
    assert panel_apply.ensure_thumbs(str(gal), str(thumbs)) == 1


def test_consume_gallery_quiet_tick_still_regrows_thumbs(tmp_path, monkeypatch):
    """The wiring, from the daemon's real entry: a tick with no spool files
    must still self-heal the thumbs (and return None as ever)."""
    gal = tmp_path / "gallery"
    gal.mkdir()
    (gal / "g9.png").write_bytes(b"x")
    thumbs = tmp_path / "thumbs"
    thumbs.mkdir()
    calls = []
    monkeypatch.setattr(panel_apply, "_thumb",
                        lambda src, gid, td: calls.append((src, gid, td)) or True)
    out = panel_apply.consume_gallery(
        cfg_path=str(tmp_path / "config.toml"),
        view_file=str(tmp_path / "view.json"),
        ttl_hours=4,
        upload_path=str(tmp_path / "up.img"),
        req_path=str(tmp_path / "req.json"),
        gallery_dir=str(gal),
        thumbs_dir=str(thumbs))
    assert out is None
    assert calls == [(str(gal / "g9.png"), "g9.png", str(thumbs))], \
        "the tick hands ITS gallery and thumbs dirs through, not the defaults"
