from __future__ import annotations

import os
from datetime import datetime

import pytest


def _artifact_dir() -> str:
    d = os.path.join(os.path.dirname(__file__), "artifacts")
    os.makedirs(d, exist_ok=True)
    return d


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """
    Nếu test fail và test có fixture `page` (Playwright), tự lưu:
    - screenshot PNG
    - page HTML
    """
    outcome = yield
    rep = outcome.get_result()

    if rep.when != "call" or rep.passed:
        return

    page = item.funcargs.get("page")
    if page is None:
        return

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_name = "".join(c if c.isalnum() or c in {"-", "_", "."} else "_" for c in item.nodeid)
    base = os.path.join(_artifact_dir(), f"{safe_name}-{ts}")

    try:
        page.screenshot(path=f"{base}.png", full_page=True)
    except Exception:
        pass

    try:
        html = page.content()
        with open(f"{base}.html", "w", encoding="utf-8") as f:
            f.write(html)
    except Exception:
        pass

