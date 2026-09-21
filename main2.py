#!/usr/bin/env python3
"""
auto_next.py — opens lessons from the course start page, clicks NEXT
(#js-next-but) whenever it becomes available, and closes each tab once the
QUIZ button appears.

QUICK START
-----------
    pip install --upgrade selenium

    python auto_next.py --diagnose     # see what it can find
    python auto_next.py                # run it

How it works:
  1. Launches Edge (or attaches to one already on port 9222).
  2. You log in and navigate to the page with your lesson list.
  3. The script finds that tab automatically, reads every incomplete lesson,
     and works through them MAX_TABS at a time.
  4. Each lesson tab: click NEXT whenever it un-hides. When QUIZ appears,
     the lesson is done -> close the tab, start the next lesson.

Ctrl+C stops it. The browser stays open.
"""

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    NoSuchElementException,
    NoSuchWindowException,
    StaleElementReferenceException,
    WebDriverException,
)

# ----------------------------- CONFIG ---------------------------------------

BROWSER = "edge"                 # "edge" or "chrome"

# How many lessons to run at the same time. Raise for speed, lower if the
# site complains about concurrent sessions or your machine bogs down.
MAX_TABS = 5

# Where the lesson list lives. The script finds the tab containing these.
LESSON_LINK_SELECTOR = "div.lessons-row.incomplete a.lesson-link"

# Optional: only run lessons whose title contains one of these (case
# insensitive). Empty list = all of them.
ONLY_TITLES = []
# Optional: skip lessons whose title contains one of these.
SKIP_TITLES = []

DEBUG_PORT = 9222
PROFILE_DIR = Path.home() / ".auto_next_profile"

NEXT_ID = "js-next-but"
QUIZ_ID = "js-quiz-but"
PROGRESS_ID = "js-progbar-wrap"

POLL_SECONDS = 1.0
PAUSE_BEFORE_CLICK = 0.4
MIN_SECONDS_BETWEEN_CLICKS = 2.0
LESSON_LOAD_TIMEOUT = 30         # seconds to wait for a lesson player to appear
MAX_FRAME_DEPTH = 3
VERBOSE = True

# ---------------------- BROWSER DISCOVERY / LAUNCH --------------------------

EDGE_PATHS = {
    "darwin": ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"],
    "win32": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
    ],
    "linux": ["microsoft-edge", "microsoft-edge-stable"],
}

CHROME_PATHS = {
    "darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
    "win32": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ],
    "linux": ["google-chrome", "google-chrome-stable", "chromium"],
}


def log(msg):
    if VERBOSE:
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def plat():
    return "darwin" if sys.platform == "darwin" else ("win32" if os.name == "nt" else "linux")


def find_browser():
    paths = (EDGE_PATHS if BROWSER == "edge" else CHROME_PATHS)[plat()]
    for path in paths:
        if os.path.sep in path or ":" in path:
            if os.path.exists(path):
                return path
        else:
            found = shutil.which(path)
            if found:
                return found
    sys.exit(f"Couldn't find {BROWSER}. Looked in:\n  " + "\n  ".join(paths))


def port_open(port, host="127.0.0.1"):
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex((host, port)) == 0


def launch_browser():
    if port_open(DEBUG_PORT):
        log(f"Attaching to the browser already on port {DEBUG_PORT}.")
        return
    exe = find_browser()
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        exe,
        f"--remote-debugging-port={DEBUG_PORT}",
        f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run",
        "--no-default-browser-check",
        "--new-window",
        # keep background tabs running at full speed — without these, Chrome
        # and Edge throttle timers in tabs you aren't looking at, and the
        # lesson players stall.
        "--disable-background-timer-throttling",
        "--disable-backgrounding-occluded-windows",
        "--disable-renderer-backgrounding",
    ]
    log(f"Launching {os.path.basename(exe)}")
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        if port_open(DEBUG_PORT):
            log("Browser is up.")
            return
        if proc.poll() is not None:
            sys.exit("Browser exited immediately — quit any running copy and retry.")
        time.sleep(0.5)
    sys.exit(f"Browser started but never opened port {DEBUG_PORT}.")


def attach():
    addr = f"127.0.0.1:{DEBUG_PORT}"
    try:
        if BROWSER == "edge":
            opts = EdgeOptions()
            opts.add_experimental_option("debuggerAddress", addr)
            return webdriver.Edge(options=opts)
        opts = ChromeOptions()
        opts.add_experimental_option("debuggerAddress", addr)
        return webdriver.Chrome(options=opts)
    except WebDriverException as e:
        sys.exit(f"Could not attach on {addr}.\n\n{e}")


# ------------------------------ PAGE LOGIC ----------------------------------

def enter_player_context(driver, depth=0):
    """Focus the document that actually holds the player header (top or iframe)."""
    if driver.find_elements(By.ID, NEXT_ID):
        return True
    if depth >= MAX_FRAME_DEPTH:
        return False
    for i in range(len(driver.find_elements(By.TAG_NAME, "iframe"))):
        try:
            frames = driver.find_elements(By.TAG_NAME, "iframe")
            if i >= len(frames):
                break
            driver.switch_to.frame(frames[i])
        except WebDriverException:
            continue
        try:
            if enter_player_context(driver, depth + 1):
                return True
        finally:
            try:
                driver.switch_to.parent_frame()
            except WebDriverException:
                return False
    return False


def progress(driver):
    try:
        return driver.find_element(By.ID, PROGRESS_ID).get_attribute("data-amount")
    except (NoSuchElementException, StaleElementReferenceException):
        return None


def clickable(driver, element_id):
    """Exists, no .hide/.disabled, genuinely visible."""
    try:
        el = driver.find_element(By.ID, element_id)
    except (NoSuchElementException, StaleElementReferenceException):
        return None
    try:
        classes = (el.get_attribute("class") or "").split()
        if "hide" in classes or "disabled" in classes:
            return None
        if not el.is_displayed() or not el.is_enabled():
            return None
        hidden = driver.execute_script(
            "const s=getComputedStyle(arguments[0]);"
            "return s.display==='none'||s.visibility==='hidden'||s.opacity==='0';",
            el,
        )
        return None if hidden else el
    except StaleElementReferenceException:
        return None


def click(driver, el):
    """Native click first (counts as a real user gesture), JS click as backup."""
    try:
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        el.click()
    except WebDriverException:
        driver.execute_script("arguments[0].click();", el)


# --------------------------- START PAGE / QUEUE -----------------------------

def find_start_page(driver):
    """Return (handle, url) of the tab showing the lesson list, or (None, None)."""
    for h in driver.window_handles:
        try:
            driver.switch_to.window(h)
            driver.switch_to.default_content()
            if driver.find_elements(By.CSS_SELECTOR, LESSON_LINK_SELECTOR):
                return h, driver.current_url
        except WebDriverException:
            continue
    return None, None


def read_lessons(driver):
    """Scrape [{lid, enrid, title}] from the current (start) page."""
    lessons = []
    for el in driver.find_elements(By.CSS_SELECTOR, LESSON_LINK_SELECTOR):
        try:
            lid = el.get_attribute("data-lid")
            if not lid:
                continue
            title = " ".join((el.text or "").split()) or f"lesson {lid}"
            lessons.append(
                {"lid": lid, "enrid": el.get_attribute("data-enrid"), "title": title}
            )
        except StaleElementReferenceException:
            continue

    def keep(t):
        low = t.lower()
        if ONLY_TITLES and not any(s.lower() in low for s in ONLY_TITLES):
            return False
        if any(s.lower() in low for s in SKIP_TITLES):
            return False
        return True

    return [l for l in lessons if keep(l["title"])]


def open_lesson(driver, start_url, lesson):
    """
    Open a lesson in its own tab by loading the start page there and clicking
    its link — the site's own handler does the navigating, so we never have to
    guess the player URL.  Returns the tab handle, or None.
    """
    before = set(driver.window_handles)
    driver.switch_to.new_window("tab")
    worker = driver.current_window_handle
    try:
        driver.get(start_url)
    except WebDriverException as e:
        log(f"  could not load start page in new tab: {e}")
        return None

    sel = f"a.lesson-link[data-lid='{lesson['lid']}']"
    link = None
    for _ in range(int(LESSON_LOAD_TIMEOUT * 2)):
        try:
            found = driver.find_elements(By.CSS_SELECTOR, sel)
            if found:
                link = found[0]
                break
        except WebDriverException:
            pass
        time.sleep(0.5)
    if link is None:
        log(f"  couldn't find link for '{lesson['title']}' on the start page")
        return None

    time.sleep(0.5)          # let the page's own JS finish binding handlers
    handles_pre = set(driver.window_handles)
    try:
        click(driver, link)
    except WebDriverException as e:
        log(f"  click failed for '{lesson['title']}': {e}")
        return None

    # The click either navigates this tab or pops a new one.
    deadline = time.time() + LESSON_LOAD_TIMEOUT
    while time.time() < deadline:
        time.sleep(0.5)
        try:
            extra = set(driver.window_handles) - handles_pre
            if extra:
                h = extra.pop()
                driver.switch_to.window(h)
                driver.switch_to.default_content()
                if enter_player_context(driver):
                    # close the now-useless start-page copy we made
                    try:
                        driver.switch_to.window(worker)
                        if worker not in before:
                            driver.close()
                    except WebDriverException:
                        pass
                    return h
                continue
            driver.switch_to.window(worker)
            driver.switch_to.default_content()
            if enter_player_context(driver):
                return worker
        except WebDriverException:
            continue

    log(f"  '{lesson['title']}' never showed a player — skipping")
    try:
        driver.switch_to.window(worker)
        driver.close()
    except WebDriverException:
        pass
    return None


def close_tab(driver, handle, fallback):
    try:
        driver.switch_to.window(handle)
        driver.close()
    except WebDriverException:
        pass
    try:
        driver.switch_to.window(fallback)
    except WebDriverException:
        for h in driver.window_handles:
            try:
                driver.switch_to.window(h)
                break
            except WebDriverException:
                continue


# ------------------------------ DIAGNOSE ------------------------------------

def diagnose(driver):
    print("\n" + "=" * 70)
    print("DIAGNOSTIC — open your lesson-list page, then watch. Ctrl+C to quit.")
    print("=" * 70)
    try:
        while True:
            start_h, start_url = find_start_page(driver)
            if start_h:
                driver.switch_to.window(start_h)
                lessons = read_lessons(driver)
                print(f"\nSTART PAGE: {start_url}")
                print(f"  {len(lessons)} lesson(s) queued:")
                for l in lessons[:6]:
                    print(f"    - [{l['lid']}] {l['title']}")
                if len(lessons) > 6:
                    print(f"    ... and {len(lessons) - 6} more")
            else:
                print(f"\nNo tab matched {LESSON_LINK_SELECTOR!r}")

            for h in driver.window_handles:
                try:
                    driver.switch_to.window(h)
                    url = driver.current_url
                    driver.switch_to.default_content()
                except WebDriverException:
                    continue
                if h == start_h:
                    continue
                if not enter_player_context(driver):
                    print(f"\n  tab {h[-6:]}: no player  ({url[:70]})")
                    continue
                el = driver.find_element(By.ID, NEXT_ID)
                print(f"\n  tab {h[-6:]}: player found  progress={progress(driver)}")
                print(f"    NEXT class={el.get_attribute('class')!r} "
                      f"would_click={clickable(driver, NEXT_ID) is not None}")
                print(f"    QUIZ visible={clickable(driver, QUIZ_ID) is not None}")
            print("\n" + "-" * 70)
            time.sleep(3)
    except KeyboardInterrupt:
        print("\nDiagnostic stopped.")


# -------------------------------- MAIN --------------------------------------

def main():
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    launch_browser()
    driver = attach()

    if "--diagnose" in flags:
        diagnose(driver)
        return

    # --- locate the start page ---------------------------------------------
    start_h = start_url = None
    log("Looking for the lesson-list page…")
    while start_h is None:
        start_h, start_url = find_start_page(driver)
        if start_h is None:
            log("  not found yet — log in and open your lesson list. Retrying…")
            time.sleep(5)
    log(f"Start page: {start_url}")

    driver.switch_to.window(start_h)
    queue = read_lessons(driver)
    log(f"{len(queue)} lesson(s) queued. Running {MAX_TABS} at a time.")
    for l in queue:
        log(f"   • {l['title']}")

    active = {}          # handle -> {lesson, last_click, clicks, prog}
    completed = 0
    total = len(queue)

    try:
        while queue or active:
            # --- top up the running tabs ---------------------------------
            while queue and len(active) < MAX_TABS:
                lesson = queue.pop(0)
                log(f"Opening: {lesson['title']}")
                h = open_lesson(driver, start_url, lesson)
                if h is None:
                    continue
                active[h] = {
                    "lesson": lesson, "last_click": 0.0, "clicks": 0, "prog": None
                }
                log(f"  -> tab {h[-6:]} running ({len(active)}/{MAX_TABS} busy)")

            # --- service each running tab --------------------------------
            for h in list(active.keys()):
                st = active[h]
                name = st["lesson"]["title"][:38]

                try:
                    driver.switch_to.window(h)
                    driver.switch_to.default_content()
                except (NoSuchWindowException, WebDriverException):
                    log(f"tab {h[-6:]} vanished ({name})")
                    active.pop(h, None)
                    continue

                if not enter_player_context(driver):
                    continue

                pct = progress(driver)
                if pct and pct != st["prog"]:
                    log(f"[{name}] {st['prog']} -> {pct}")
                    st["prog"] = pct

                # QUIZ available == lesson finished -> close the tab.
                if clickable(driver, QUIZ_ID) is not None:
                    completed += 1
                    log(f"[{name}] QUIZ reached — closing tab "
                        f"({completed}/{total} done)")
                    close_tab(driver, h, start_h)
                    active.pop(h, None)
                    continue

                if time.time() - st["last_click"] < MIN_SECONDS_BETWEEN_CLICKS:
                    continue
                if clickable(driver, NEXT_ID) is None:
                    continue
                time.sleep(PAUSE_BEFORE_CLICK)
                btn = clickable(driver, NEXT_ID)
                if btn is None:
                    continue
                try:
                    click(driver, btn)
                except (StaleElementReferenceException, WebDriverException):
                    continue
                st["last_click"] = time.time()
                st["clicks"] += 1
                log(f"[{name}] NEXT #{st['clicks']}  ({pct})")

            time.sleep(POLL_SECONDS)

        log(f"All done — {completed}/{total} lessons finished.")

    except KeyboardInterrupt:
        log(f"Stopped by user. {completed}/{total} finished, "
            f"{len(active)} tab(s) left open.")


if __name__ == "__main__":
    main()