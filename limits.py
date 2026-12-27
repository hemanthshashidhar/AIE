"""Shared admission limits for the benchmark CLI and zero-network preview."""

SIZES = {"smoke": 1, "pilot": 6, "tools": 12, "development": 30, "heldout": 90}
PINNED = {"tools", "development", "heldout"}


def preview(name, cap=None):
    if name not in SIZES:
        raise ValueError("Unknown benchmark")
    if cap is not None and (type(cap) is not int or not 1 <= cap <= 540):
        raise ValueError("Choose an integer attempt ceiling from 1 to 540")
    count = SIZES[name]
    # E01 per case: one raw, one prompt, two fixed and one or two selective.
    minimum, maximum = (count, count) if name == "tools" else (count * 5, count * 6)
    return dict(benchmark=name, questions=count, jobs=count if name == "tools" else count * 4,
                minimum_for_completion=minimum, maximum_attempts=maximum,
                pinned_route_required=name in PINNED, request_cap=cap,
                fits_cap=cap is None or maximum <= cap, requests_sent=0)
