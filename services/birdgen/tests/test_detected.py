#!/usr/bin/env python3
"""POST /detected applies the slug shape rule before the slug reaches a file or the queue.

/detected was the one slug-taking route that never called _valid_slug: a slug
such as '../../tmp/evil' reached the asset-file probe, the queue and, through
the worker, a file name on the volume. /requeue, /reclean and /job already
refuse every slug outside the shape slugify() produces. These tests drive the
real endpoint and assert the HTTP status and the DB row, so they fail if the
rule is dropped or loosened.

Run from ``services/birdgen/``:
    python3 -m pytest tests/ -v
"""
import pytest

import app  # sys.path + env are prepared by conftest.py (loaded first)


def _detection(slug):
    return {"slug": slug, "sci": "Turdus philomelos", "com": "Song Thrush", "conf": 0.99}


@pytest.mark.parametrize("bad", [
    "../../tmp/evil",       # climbs out of ASSETS_DIR
    "a/b",                  # a path separator
    "..",                   # the parent directory itself
    "Erithacus rubecula",   # a scientific name, not a slug
    "erithacus--rubecula",  # an empty group
    "-x",                   # a leading separator
])
def test_detected_refuses_a_slug_outside_the_slug_shape(client, auth, bad):
    r = client.post("/detected", headers=auth, json=_detection(bad))
    assert r.status_code == 422, (bad, r.status_code, r.text)
    assert r.json() == {"error": "invalid slug"}, (bad, r.text)
    # refused before the queue: no job row exists for it
    assert app.get_state(bad) is None, bad


def test_detected_still_queues_a_valid_slug(client, auth):
    # a made-up species: never bundled, so the route must queue it
    r = client.post("/detected", headers=auth, json=_detection("zz-unbundled-species"))
    assert r.status_code == 200, r.text
    assert r.json() == {"status": "queued"}
    assert app.get_state("zz-unbundled-species") == "queued"


def test_detected_strips_whitespace_before_the_shape_rule(client, auth):
    # The route strips the slug first; a padded valid slug is the valid slug.
    r = client.post("/detected", headers=auth, json=_detection("  zz-padded-species  "))
    assert r.status_code == 200, r.text
    assert app.get_state("zz-padded-species") == "queued"
