"""The wall panel's range contract, held across its three copies.

The knob ranges live three times: the page's sliders (avian/frontend/panel.html),
the PHP intake that spools an APPLY (avian/api/frame-config.php) and the daemon
that rewrites the config (frame/panel_apply.py, RANGES). The page also carries
one-tap presets and its own copy of the house DEFAULTS. Each copy can drift
alone and every other suite stays green:
  - a key missing from $KNOWN, or a PHP bound behind the daemon's, and every
    APPLY from the panel is refused with a 400;
  - a slider max below the daemon's ceiling, and the raised cap is unreachable
    (the class already shipped once here: a second copy of the mintile ceiling,
    fixed in d2f6d08; a zoom max of 1.8 would quietly take back #31's 2.2);
  - a preset value outside its slider, and the range input clamps it silently,
    so the button previews and paints a combination nobody chose.

panel_apply.RANGES is the reference. The PHP and the page are read as text:
stdlib only, no browser, no PHP interpreter. Every failure names the file and
the knob.
"""
import os
import re
import sys

import pytest

FRAME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(FRAME)
sys.path.insert(0, FRAME)

import panel_apply  # noqa: E402

PHP_REL = "avian/api/frame-config.php"
PAGE_REL = "avian/frontend/panel.html"

# The six float knobs every copy carries; seed is the daemon's integer knob,
# set by the page's dice, never by a slider.
FLOAT_KNOBS = ("zoom", "budget", "mintile", "herocap", "overlap", "air")
# Sliders whose max must reach the daemon's ceiling exactly (issue #39 scope).
MAX_AT_CEILING = ("zoom", "herocap", "mintile", "air")
# The keys the PHP accepts that are not knobs.
NON_KNOB_KEYS = {"theme", "view", "token"}


def _read(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return fh.read()


def _inside(key, v):
    lo, hi, lo_incl = panel_apply.RANGES[key]
    return (v >= lo if lo_incl else v > lo) and v <= hi


def _range_text(key):
    lo, hi, lo_incl = panel_apply.RANGES[key]
    return "%s%s, %s]" % ("[" if lo_incl else "(", lo, hi)


# ---------- the PHP intake ----------

def _php_known():
    m = re.search(r"\$KNOWN\s*=\s*\[([^\]]*)\]", _read(PHP_REL))
    assert m, "%s: no $KNOWN = [...] whitelist found" % PHP_REL
    return re.findall(r"'([^']*)'", m.group(1))


def _php_floats():
    m = re.search(r"\$FLOATS\s*=\s*\[(.*?)\];", _read(PHP_REL), re.DOTALL)
    assert m, "%s: no $FLOATS = [...]; table found" % PHP_REL
    rows = {}
    for key, body in re.findall(r"'(\w+)'\s*=>\s*\[([^\]]*)\]", m.group(1)):
        lo = re.search(r"'lo'\s*=>\s*([-0-9.]+)", body)
        hi = re.search(r"'hi'\s*=>\s*([-0-9.]+)", body)
        lo_open = re.search(r"'lo_open'\s*=>\s*(true|false)", body)
        assert lo and hi and lo_open, (
            "%s: $FLOATS['%s'] lacks a numeric 'lo', 'hi' or a boolean "
            "'lo_open'" % (PHP_REL, key))
        rows[key] = (float(lo.group(1)), float(hi.group(1)),
                     lo_open.group(1) == "true")
    return rows


def test_php_known_is_the_daemon_knobs_plus_theme_view_token():
    known = _php_known()
    knobs = set(known) - NON_KNOB_KEYS
    assert knobs == set(panel_apply.KNOB_KEYS), (
        "%s: $KNOWN knobs %s != panel_apply.KNOB_KEYS %s (missing: %s, "
        "extra: %s)" % (PHP_REL, sorted(knobs), sorted(panel_apply.KNOB_KEYS),
                        sorted(set(panel_apply.KNOB_KEYS) - knobs),
                        sorted(knobs - set(panel_apply.KNOB_KEYS))))
    assert NON_KNOB_KEYS <= set(known), (
        "%s: $KNOWN lacks %s, which the page sends on every APPLY"
        % (PHP_REL, sorted(NON_KNOB_KEYS - set(known))))


def test_php_float_table_covers_exactly_the_float_knobs():
    floats = _php_floats()
    assert set(floats) == set(FLOAT_KNOBS), (
        "%s: $FLOATS keys %s != the float knobs %s"
        % (PHP_REL, sorted(floats), sorted(FLOAT_KNOBS)))


@pytest.mark.parametrize("key", FLOAT_KNOBS)
def test_php_float_bounds_match_daemon(key):
    floats = _php_floats()
    assert key in floats, "%s: $FLOATS has no '%s' row" % (PHP_REL, key)
    lo, hi, lo_open = floats[key]
    d_lo, d_hi, d_lo_incl = panel_apply.RANGES[key]
    assert hi == d_hi, (
        "%s: $FLOATS['%s'] hi=%s but panel_apply.RANGES['%s'] hi=%s"
        % (PHP_REL, key, hi, key, d_hi))
    assert lo == d_lo, (
        "%s: $FLOATS['%s'] lo=%s but panel_apply.RANGES['%s'] lo=%s"
        % (PHP_REL, key, lo, key, d_lo))
    assert lo_open == (not d_lo_incl), (
        "%s: $FLOATS['%s'] lo_open=%s but panel_apply.RANGES['%s'] is %s"
        % (PHP_REL, key, lo_open, key, _range_text(key)))


def test_php_seed_rule_refuses_non_integers_within_daemon_bounds():
    m = re.search(r"if\s*\(\s*array_key_exists\(\s*'seed'\s*,\s*\$req\s*\)"
                  r"\s*\)\s*\{(.*?)\n\}", _read(PHP_REL), re.DOTALL)
    assert m, "%s: no `if (array_key_exists('seed', $req))` block" % PHP_REL
    block = m.group(1)
    # Read as text, not run: this pins the shape of the refusal (each test its
    # own `||` term, bad() the first statement it guards), not what PHP does.
    rule = re.search(r"\bif\s*\((.*)\)\s*\{\s*\n\s*bad\(", block, re.DOTALL)
    assert rule, (
        "%s: seed: no `if (...) {` whose body opens with a bad() call, so "
        "nothing is refused" % PHP_REL)
    terms = [t.strip() for t in rule.group(1).split("||")]

    def term(pattern):
        return any(re.fullmatch(pattern, t) for t in terms)

    # 1.5 must be refused, never truncated into a seed nobody previewed.
    assert term(r"\(float\)\$v\s*!==\s*floor\(\s*\(float\)\$v\s*\)"), (
        "%s: seed: no `|| (float)$v !== floor((float)$v)` term of its own, so "
        "a non-integer seed could be accepted (terms: %s)" % (PHP_REL, terms))
    assert term(r"!\s*is_numeric\(\s*\$v\s*\)"), (
        "%s: seed: no `!is_numeric($v)` term of its own (terms: %s)"
        % (PHP_REL, terms))
    lo, hi, lo_incl = panel_apply.RANGES["seed"]
    lo_op = "<" if lo_incl else "<="
    assert term(r"\(float\)\$v\s*%s\s*%d" % (re.escape(lo_op), lo)), (
        "%s: seed: no `|| (float)$v %s %d` term matching "
        "panel_apply.RANGES['seed'] %s (terms: %s)"
        % (PHP_REL, lo_op, lo, _range_text("seed"), terms))
    assert term(r"\(float\)\$v\s*>\s*%d" % hi), (
        "%s: seed: no `|| (float)$v > %d` term matching "
        "panel_apply.RANGES['seed'] %s (terms: %s)"
        % (PHP_REL, hi, _range_text("seed"), terms))


def test_php_float_loop_applies_lo_open_and_hi():
    # Read as text: the $FLOATS table is only half the rule; the loop must
    # use 'lo_open' the right way round and refuse above 'hi'.
    php = _read(PHP_REL)
    assert re.search(r"\$r\['lo_open'\]\s*\?\s*\(\s*\$f\s*>\s*\$r\['lo'\]\s*\)"
                     r"\s*:\s*\(\s*\$f\s*>=\s*\$r\['lo'\]\s*\)", php), (
        "%s: the $FLOATS loop lacks `$r['lo_open'] ? ($f > $r['lo']) : "
        "($f >= $r['lo'])`, so an open low bound may be accepted or a closed "
        "one refused" % PHP_REL)
    assert re.search(r"^\s*if\s*\(\s*!\s*\$loOk\s*\|\|\s*\$f\s*>\s*"
                     r"\$r\['hi'\]\s*\)\s*bad\(", php, re.MULTILINE), (
        "%s: the $FLOATS loop lacks `if (!$loOk || $f > $r['hi']) bad(...)`, "
        "so an out-of-range float may be accepted" % PHP_REL)


# ---------- the page ----------

def _js_value(text):
    text = text.strip()
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    try:
        return float(text)
    except ValueError:
        return text    # an identifier (a reference), kept as its name


def _js_flat_object(body, where):
    out = {}
    for part in body.split(","):
        if not part.strip():
            continue
        assert ":" in part, "%s: cannot read %r in %s" % (PAGE_REL, part, where)
        k, v = part.split(":", 1)
        out[k.strip().strip("'\"")] = _js_value(v)
    return out


def _page_var_object(name):
    m = re.search(r"var\s+%s\s*=\s*\{(.*?)\};" % name, _read(PAGE_REL),
                  re.DOTALL)
    assert m, "%s: no `var %s = {...};` found" % (PAGE_REL, name)
    return m.group(1)


def _page_defaults():
    return _js_flat_object(_page_var_object("DEFAULTS"), "var DEFAULTS")


def _page_presets():
    body = _page_var_object("PRESETS")
    presets = {}
    for name, value in re.findall(r"(\w+)\s*:\s*(\w+|\{[^}]*\})", body):
        if value.startswith("{"):
            presets[name] = _js_flat_object(value[1:-1],
                                            "PRESETS.%s" % name)
        else:
            assert value == "DEFAULTS", (
                "%s: PRESETS.%s refers to %s; only DEFAULTS is understood "
                "by this test" % (PAGE_REL, name, value))
            presets[name] = _page_defaults()
    assert presets, "%s: var PRESETS holds no preset" % PAGE_REL
    return presets


def _page_knobs():
    m = re.search(r"var\s+KNOBS\s*=\s*\[([^\]]*)\]", _read(PAGE_REL))
    assert m, "%s: no `var KNOBS = [...]` found" % PAGE_REL
    return re.findall(r"'([^']*)'", m.group(1))


def _page_sliders():
    sliders = {}
    for tag in re.findall(r"<input\b[^>]*>", _read(PAGE_REL)):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        if attrs.get("type") != "range":
            continue
        assert ("id" in attrs and "min" in attrs and "max" in attrs
                and "step" in attrs), (
            "%s: a range input lacks id, min, max or step: %s"
            % (PAGE_REL, tag))
        sliders[attrs["id"]] = (float(attrs["min"]), float(attrs["max"]),
                                float(attrs["step"]))
    return sliders


def _on_grid(v, lo, step):
    # A range input snaps any value to min + n*step, so a value off that grid
    # is moved as silently as one outside [min, max].
    n = (v - lo) / step
    return abs(n - round(n)) < 1e-9


def test_page_knobs_are_the_float_knobs():
    knobs = _page_knobs()
    assert set(knobs) == set(FLOAT_KNOBS), (
        "%s: var KNOBS %s != the float knobs %s"
        % (PAGE_REL, sorted(knobs), sorted(FLOAT_KNOBS)))


@pytest.mark.parametrize("key", FLOAT_KNOBS)
def test_slider_bounds_inside_daemon_range(key):
    sliders = _page_sliders()
    assert key in sliders, (
        "%s: no <input type=\"range\" id=\"%s\">" % (PAGE_REL, key))
    lo, hi, step = sliders[key]
    for attr, v in (("min", lo), ("max", hi)):
        assert _inside(key, v), (
            "%s: slider '%s' %s=%s lies outside panel_apply.RANGES['%s'] %s"
            % (PAGE_REL, key, attr, v, key, _range_text(key)))
    assert lo < hi, (
        "%s: slider '%s' min=%s >= max=%s" % (PAGE_REL, key, lo, hi))
    if key in MAX_AT_CEILING:
        d_hi = panel_apply.RANGES[key][1]
        assert hi == d_hi, (
            "%s: slider '%s' max=%s but panel_apply.RANGES['%s'] hi=%s: the "
            "daemon's ceiling is unreachable from the panel"
            % (PAGE_REL, key, hi, key, d_hi))
        assert _on_grid(hi, lo, step), (
            "%s: slider '%s' max=%s is off its step grid (min=%s, step=%s), "
            "so the highest value it reaches is %s and panel_apply.RANGES"
            "['%s'] hi=%s is unreachable from the panel"
            % (PAGE_REL, key, hi, lo, step,
               lo + int((hi - lo) / step + 1e-9) * step, key, d_hi))


def test_page_apply_payload_sends_exactly_the_php_known_keys():
    m = re.search(r"var\s+payload\s*=\s*\{(.*?)\};", _read(PAGE_REL),
                  re.DOTALL)
    assert m, "%s: no `var payload = {...};` in apply()" % PAGE_REL
    sent = re.findall(r"^\s*(\w+)\s*:", m.group(1), re.MULTILINE)
    assert sent, "%s: apply() payload sends no key" % PAGE_REL
    known = set(_php_known())
    unknown = [k for k in sent if k not in known]
    assert not unknown, (
        "%s sends %s on APPLY but %s $KNOWN refuses them: every APPLY 400s"
        % (PAGE_REL, unknown, PHP_REL))
    # The PHP reads a missing key as "keep current", so a knob the page
    # stops sending moves the preview while every APPLY leaves the wall as is.
    missing = sorted(known - set(sent))
    assert not missing, (
        "%s apply() never sends %s, which %s $KNOWN accepts: the slider moves "
        "the preview but APPLY keeps the wall's current value"
        % (PAGE_REL, missing, PHP_REL))
    # Each float knob must carry its OWN slider's value: `air: val('budget')`
    # keeps every key present while APPLY paints air from the budget slider.
    for key in FLOAT_KNOBS:
        own = r"^\s*%s\s*:\s*val\(\s*'%s'\s*\)" % (key, key)
        assert re.search(own, m.group(1), re.MULTILINE), (
            "%s apply() does not send %s as val('%s'): APPLY would paint a "
            "value the %s slider never showed" % (PAGE_REL, key, key, key))


@pytest.mark.parametrize("key", FLOAT_KNOBS + ("theme",))
def test_page_defaults_match_daemon(key):
    page = _page_defaults()
    assert key in page, "%s: var DEFAULTS has no '%s'" % (PAGE_REL, key)
    assert page[key] == panel_apply.DEFAULTS[key], (
        "%s: DEFAULTS.%s=%r but panel_apply.DEFAULTS['%s']=%r"
        % (PAGE_REL, key, page[key], key, panel_apply.DEFAULTS[key]))


def test_presets_inside_daemon_ranges_and_sliders():
    presets = _page_presets()
    sliders = _page_sliders()
    problems = []
    for name, p in sorted(presets.items()):
        for key in FLOAT_KNOBS:
            if key not in p:
                problems.append("PRESETS.%s has no '%s', so the button keeps "
                                "whatever the slider held" % (name, key))
                continue
            v = p[key]
            if not isinstance(v, float):
                problems.append("PRESETS.%s.%s=%r is not a number"
                                % (name, key, v))
                continue
            if not _inside(key, v):
                problems.append("PRESETS.%s.%s=%s lies outside "
                                "panel_apply.RANGES['%s'] %s"
                                % (name, key, v, key, _range_text(key)))
            if key in sliders:
                lo, hi, step = sliders[key]
                if not lo <= v <= hi:
                    problems.append("PRESETS.%s.%s=%s lies outside slider "
                                    "'%s' [%s, %s]: the input would clamp it"
                                    % (name, key, v, key, lo, hi))
                elif not _on_grid(v, lo, step):
                    problems.append("PRESETS.%s.%s=%s is off slider '%s' "
                                    "step grid (min=%s, step=%s): the input "
                                    "would snap it to another value"
                                    % (name, key, v, key, lo, step))
        if (isinstance(p.get("mintile"), float)
                and isinstance(p.get("herocap"), float)
                and not p["mintile"] < p["herocap"]):
            problems.append("PRESETS.%s mintile=%s is not below herocap=%s"
                            % (name, p["mintile"], p["herocap"]))
    assert not problems, "%s: %s" % (PAGE_REL, "; ".join(problems))
