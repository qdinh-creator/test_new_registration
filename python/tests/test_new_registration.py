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
    overlay = page.locator("div.loading-overlay")
    if overlay.count() > 0:
        overlay.first.wait_for(state="hidden", timeout=15000)


def _login_if_needed(page) -> None:
    email = os.getenv("ADMIN_EMAIL", "kimtran@bravesoft.com.vn")
    password = os.getenv("ADMIN_PASSWORD", "brave0404")

    if "/login" not in page.url and page.get_by_text("マスター管理者ログイン").count() == 0:
        return

    form = page.locator("form.login-form").first
    form.wait_for(state="visible", timeout=10000)

    page.locator("input[name='email']").first.fill(email)
    page.locator("input[name='password']").first.fill(password)
    form.evaluate("f => (f.requestSubmit ? f.requestSubmit() : f.submit())")

    page.wait_for_url("**/account-management**", timeout=20000)
    _wait_loading(page)


def _goto_account_management_list(page, account_management_url: str) -> None:
    page.goto(account_management_url, wait_until="domcontentloaded")
    _wait_loading(page)
    _login_if_needed(page)
    if "/login" in page.url:
        pytest.fail(f"Login chưa thành công, vẫn ở {page.url}")


def _open_new_account_modal(page, account_management_url: str):
    _goto_account_management_list(page, account_management_url)
    page.get_by_role("button").filter(has_text="新規追加").first.click()
    _wait_loading(page)
    modal = page.locator("div.modify-account-modal-content").first
    modal.wait_for(state="visible", timeout=15000)
    modal.get_by_text("新規アカウント追加").first.wait_for(state="visible", timeout=15000)
    return modal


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

