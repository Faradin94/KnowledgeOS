"""Start the built SPA and a fresh API on loopback. Optional SCREENSHOTS=1."""

import os
import socket
import subprocess
import sys
import time

import httpx
import pytest
from playwright.sync_api import expect, sync_playwright


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    data = tmp_path_factory.mktemp("ui") / "demo.db"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--port",
            str(port),
            "--no-access-log",
        ],
        env={
            **os.environ,
            "DEMO": "1",
            "DATABASE_URL": str(data),
            "SECURE_COOKIE": "0",
            "LLM_MODEL": "",
        },
    )
    try:
        with httpx.Client(trust_env=False) as client:
            for i in range(100):
                try:
                    if client.get(base + "/api/me").status_code == 200:
                        break
                except httpx.ConnectError:
                    time.sleep(0.15)
        yield base
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.fixture
def page(url):
    with sync_playwright() as p:
        b = p.chromium.launch(
            executable_path=os.getenv("CHROME_BIN"), args=["--disable-dev-shm-usage"]
        )
        tab = b.new_page(viewport=dict(width=1440, height=960))
        tab.set_default_timeout(6500)
        errors = []
        tab.on("pageerror", lambda err: errors.append(str(err)))
        tab.goto(url, wait_until="networkidle")
        yield tab
        b.close()
        assert not errors


def shot(t, name):
    if os.getenv("SCREENSHOTS"):
        t.screenshot(path="docs/" + name + ".png", full_page=True)


def button(t, name):
    return t.get_by_role("button", name=name, exact=True)


def test_conversation(page):
    t = page
    expect(t.locator("h1")).to_have_text("Dashboard")
    shot(t, "dashboard")
    button(t, "What’s our remote work policy?").click()
    expect(t.locator(".answer")).to_contain_text("three remote days")
    t.locator(".source").first.click()
    expect(t.locator("#active")).to_contain_text("manager approval")
    t.get_by_label("Version history").select_option("1")
    expect(t.locator("article").first).to_contain_text("one remote day")
    button(t, "Back to AI Assistant").click()
    t.get_by_label("Question", exact=True).fill(
        "What is the learning budget and how many paid sick days do we get?"
    )
    button(t, "Send question").click()
    expect(t.locator(".source")).to_have_count(3)
    shot(t, "assistant")
    with t.expect_download() as dl:
        t.get_by_label("Export answer").last.click()
    assert "Learning Benefits" in dl.value.path().read_text()
    button(t, "New chat").click()
    button(t, "History").click()
    t.locator("dialog .passage").first.click()
    expect(t.locator(".answer")).to_have_count(2)
    button(t, "Analytics").click()
    expect(t.locator("main")).to_contain_text("hybrid")
    button(t, "System Status").click()
    expect(t.locator("main")).to_contain_text("Connected")


def test_library(page):
    t = page
    button(t, "Upload document").click()
    t.locator("input[type=file]").set_input_files(
        dict(
            name="Demo.txt",
            mimeType="text/plain",
            buffer=b"The lighthouse project ships in November.",
        )
    )
    button(t, "Upload and index").click()
    expect(t.locator("tbody")).to_contain_text("Demo.txt")
    button(t, "Knowledge Search").click()
    t.get_by_label("Search query").fill("lighthouse")
    button(t, "Run search").click()
    t.locator(".passage").first.click()
    button(t, "Reindex current").click()
    expect(t.get_by_role("alert")).to_contain_text("reindexed")
    button(t, "Delete").click()
    button(t, "Delete permanently").click()
    expect(t.locator("h1")).to_have_text("Document Library")
    expect(t.locator("tbody")).not_to_contain_text("Demo.txt")
    button(t, "Settings").click()
    button(t, "Sign out").click()
    expect(t.locator("h2")).to_contain_text("Sign in")


def test_mobile(page):
    t = page
    t.set_viewport_size(dict(width=390, height=844))
    shot(t, "mobile")
    assert t.evaluate("document.documentElement.scrollWidth<=innerWidth")
    button(t, "Toggle navigation").click()
    button(t, "AI Assistant").click()
    button(t, "Toggle color theme").click()
    expect(t.locator("html")).to_have_class("dark")
    t.get_by_label("Question", exact=True).fill("What is Jupiter made of?")
    button(t, "Send question").click()
    expect(t.locator(".answer")).to_contain_text("supported answer")
    assert t.evaluate("document.documentElement.scrollWidth<=innerWidth")
