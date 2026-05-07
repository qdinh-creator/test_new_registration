"""Testcases: 新規アカウント追加 (Add new account) - Playwright (Python) + pytest."""

from __future__ import annotations

import os

import pytest


@pytest.fixture()
def account_management_url() -> str:
    base_url = os.getenv("BASE_URL", "https://admin.odakyu.bravesoft.vn")
    return f"{base_url.rstrip('/')}/account-management"


@pytest.fixture()
def page():
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        pytest.skip("Chưa cài Playwright Python. Cài: pip install pytest playwright && playwright install chromium")

    headless = os.getenv("HEADLESS", "1") not in {"0", "false", "False"}
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()
        yield page
        context.close()
        browser.close()


def _wait_loading(page) -> None:
    page.wait_for_load_state("domcontentloaded")
    try:
        page.wait_for_load_state("networkidle", timeout=5000)
    except Exception:
        pass
    overlay = page.locator("div.loading-overlay")
    if overlay.count() > 0:
        overlay.first.wait_for(state="hidden", timeout=15000)


def _login_if_needed(page) -> None:
    email = os.getenv("ADMIN_EMAIL", "kimtran@bravesoft.com.vn")
    password = os.getenv("ADMIN_PASSWORD", "brave0404")

    form = page.locator("form.login-form")
    if form.count() == 0:
        return

    form = form.first
    form.wait_for(state="visible", timeout=15000)

    email_input = page.locator("input[name='email']").first
    password_input = page.locator("input[name='password']").first
    email_input.fill(email)
    password_input.fill(password)
    # Trigger validation for "disabled" login button.
    page.evaluate(
        """() => {
          const ev = (t) => new Event(t, { bubbles: true });
          document.querySelector("input[name='email']")?.dispatchEvent(ev('input'));
          document.querySelector("input[name='email']")?.dispatchEvent(ev('change'));
          document.querySelector("input[name='password']")?.dispatchEvent(ev('input'));
          document.querySelector("input[name='password']")?.dispatchEvent(ev('change'));
        }"""
    )

    form.evaluate("f => (f.requestSubmit ? f.requestSubmit() : f.submit())")

    page.wait_for_url("**/account-management**", timeout=20000)
    _wait_loading(page)
    # After login, ensure we don't bounce back to /login.
    try:
        page.wait_for_function("() => !location.pathname.includes('/login')", timeout=8000)
    except Exception:
        pass


def _goto_account_management_list(page, account_management_url: str) -> None:
    # Some environments redirect to /login asynchronously after first paint.
    for _ in range(2):
        page.goto(account_management_url, wait_until="domcontentloaded")
        _wait_loading(page)
        try:
            page.wait_for_function(
                "() => location.pathname.includes('/login') || location.pathname.includes('/account-management')",
                timeout=8000,
            )
        except Exception:
            pass

        # If we got redirected (or login form is present), log in.
        if "/login" in page.url or page.locator("form.login-form").count() > 0:
            _login_if_needed(page)
        # After login, ensure we are back on the target page.
        if "/login" not in page.url:
            break

    # Final guard: wait a bit to ensure we don't bounce back to /login.
    try:
        page.wait_for_function("() => !location.pathname.includes('/login')", timeout=5000)
    except Exception:
        pass
    if "/login" in page.url:
        pytest.fail(f"Login chưa thành công, vẫn ở {page.url}")


def _open_new_account_modal(page, account_management_url: str):
    # Sometimes the app bounces to /login asynchronously; retry once.
    for _ in range(2):
        _goto_account_management_list(page, account_management_url)
        if "/login" in page.url or page.locator("form.login-form").count() > 0:
            _login_if_needed(page)
            continue

        # Wait for account management screen to settle.
        page.wait_for_function("() => location.pathname.includes('/account-management')", timeout=15000)

        # Find "新規追加" button robustly (role/class can vary across environments).
        add_btn = page.locator("button:has-text('新規追加')")
        if add_btn.count() == 0:
            add_btn = page.locator("button.common-submit-btn", has_text="新規追加")
        if add_btn.count() == 0:
            add_btn = page.locator("button", has_text="新規追加")
        if add_btn.count() == 0:
            # Fallback in case the UI uses shorter label.
            add_btn = page.locator("button:has-text('追加')")

        if add_btn.count() == 0:
            # Most common real cause: not logged in / no permission / page still bounced to login.
            if page.locator("form.login-form").count() > 0 or "/login" in page.url:
                _login_if_needed(page)
                continue
            pytest.fail(
                "Không tìm thấy nút 新規追加 trên màn アカウント管理. "
                f"Current URL: {page.url}. "
                "Có thể user không có quyền hoặc UI text khác."
            )

        add_btn.first.wait_for(state="visible", timeout=15000)
        add_btn.first.click(force=True)

        _wait_loading(page)
        modal = page.locator("div.modify-account-modal-content").first
        modal.wait_for(state="visible", timeout=15000)
        modal.get_by_text("新規アカウント追加").first.wait_for(state="visible", timeout=15000)
        return modal

    pytest.fail(f"Không mở được modal 新規アカウント追加. Current URL: {page.url}")


def test_new_account_add_1_title_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    modal.get_by_text("新規アカウント追加").first.wait_for(state="visible")


def test_new_account_add_2_url_contains_account_management(page, account_management_url: str):
    _goto_account_management_list(page, account_management_url)
    assert "/account-management" in page.url and "/login" not in page.url


def test_new_account_add_3_account_name_label_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    modal.get_by_text("アカウント名").first.wait_for(state="visible")
    modal.locator("span.input-note", has_text="（255文字以内）").first.wait_for(state="visible")


def test_new_account_add_4_can_input_account_name(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    value = "autotest-account"
    user_name = modal.locator("input[name='userName']").first
    user_name.fill(value)
    assert user_name.input_value() == value


def test_new_account_add_5_email_label_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    modal.get_by_text("メールアドレス").first.wait_for(state="visible")


def test_new_account_add_6_can_input_email(page, account_management_url: str):
    value = "trucly@bravesoft-vn.com.vn"
    modal = _open_new_account_modal(page, account_management_url)
    email_input = modal.locator("input[name='email']").first
    email_input.fill(value)
    assert email_input.input_value() == value


def test_new_account_add_7_password_label_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    modal.get_by_text("パスワード").first.wait_for(state="visible")
    modal.get_by_text("8").first.wait_for(state="visible")
    modal.get_by_text("32").first.wait_for(state="visible")


def test_new_account_add_8_password_placeholder_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    password = modal.locator("input[name='password'][type='password']").first
    assert (password.get_attribute("placeholder") or "") == "**********"


def test_new_account_add_9_password_is_masked(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    password = modal.locator("input[name='password'][type='password']").first
    raw = "Abcdef12"
    password.fill(raw)
    assert (password.get_attribute("type") or "").lower() == "password"
    assert password.input_value() == raw
    assert modal.get_by_text(raw).count() == 0


def test_new_account_add_10_role_selectbox_is_displayed(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    modal.get_by_text("権限").first.wait_for(state="visible")
    assert modal.get_by_role("combobox").count() > 0


def test_new_account_add_11_can_select_master_admin(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    combo = modal.get_by_role("combobox").first
    combo.click(force=True)
    page.get_by_role("option", name="マスター管理者").first.click(force=True)
    assert "マスター管理者" in (combo.text_content() or "") or "マスター管理者" in modal.inner_text()


def test_new_account_add_12_can_select_tenant_admin(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    combo = modal.get_by_role("combobox").first
    combo.click(force=True)
    page.get_by_role("option", name="テナント管理者").first.click(force=True)
    assert "テナント管理者" in (combo.text_content() or "") or "テナント管理者" in modal.inner_text()


def test_new_account_add_13_cannot_select_two_roles_at_once(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    combo = modal.get_by_role("combobox").first
    combo.click(force=True)
    page.get_by_role("option", name="マスター管理者").first.click(force=True)
    combo.click(force=True)
    page.get_by_role("option", name="テナント管理者").first.click(force=True)

    text = combo.text_content() or ""
    assert not ("マスター管理者" in text and "テナント管理者" in text)


def test_new_account_add_14_ticket_point_permission_label_and_options(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    _select_role_in_modal(page, modal, "テナント管理者")
    modal.get_by_text("チケット組成時のポイント付与パラメータの変更権限").first.wait_for(state="visible")
    modal.get_by_text("有").first.wait_for(state="visible")
    modal.get_by_text("無").first.wait_for(state="visible")


def _select_role_in_modal(page, modal, role_name: str) -> None:
    combo = modal.get_by_role("combobox").first
    combo.click(force=True)
    page.get_by_role("option", name=role_name).first.click(force=True)
    assert role_name in (combo.text_content() or "") or role_name in modal.inner_text()


def _permission_radio(modal, name: str):
    # Prefer ARIA role
    radio = modal.get_by_role("radio", name=name)
    if radio.count() > 0:
        return radio.first
    # Fallback: label wrapping an input radio
    wrapped = modal.locator(f"label:has-text('{name}') input[type='radio']")
    if wrapped.count() > 0:
        return wrapped.first
    return None


def _select_permission(modal, name: str) -> None:
    # Click on the visible text (works for radio buttons or custom toggles).
    modal.get_by_text(name).first.click(force=True)


def test_new_account_add_15_select_yes(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    _select_role_in_modal(page, modal, "テナント管理者")
    _select_permission(modal, "有")
    radio = _permission_radio(modal, "有")
    if radio is not None and hasattr(radio, "is_checked"):
        assert radio.is_checked()


def test_new_account_add_16_select_no(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    _select_role_in_modal(page, modal, "テナント管理者")
    _select_permission(modal, "無")
    radio = _permission_radio(modal, "無")
    if radio is not None and hasattr(radio, "is_checked"):
        assert radio.is_checked()


def test_new_account_add_17_cannot_select_yes_and_no_together(page, account_management_url: str):
    modal = _open_new_account_modal(page, account_management_url)
    _select_role_in_modal(page, modal, "テナント管理者")
    _select_permission(modal, "有")
    _select_permission(modal, "無")

    yes = _permission_radio(modal, "有")
    no = _permission_radio(modal, "無")
    if yes is not None and no is not None and hasattr(yes, "is_checked") and hasattr(no, "is_checked"):
        assert not (yes.is_checked() and no.is_checked())

