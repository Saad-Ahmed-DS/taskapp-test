import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE = os.environ.get("BASE_URL", "http://localhost:5000")
PASSWORD = "secret123"


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"):
        options.add_argument(arg)
    browser = webdriver.Chrome(options=options)
    yield browser
    browser.quit()


def find(d, css):
    return d.find_element(By.CSS_SELECTOR, css)


def text(d):
    return find(d, "body").text


def click(d, css):
    old = find(d, "html")
    find(d, css).click()
    WebDriverWait(d, 10).until(EC.staleness_of(old))
    WebDriverWait(d, 10).until(lambda x: x.execute_script("return document.readyState") == "complete")


def submit_auth(d, page, username, password):
    d.get(f"{BASE}/{page}")
    find(d, "[name=username]").send_keys(username)
    find(d, "[name=password]").send_keys(password)
    click(d, "#submit")


def new_user():
    return "u" + uuid.uuid4().hex[:8]


def sign_in(d):
    user = new_user()
    submit_auth(d, "register", user, PASSWORD)
    submit_auth(d, "login", user, PASSWORD)
    return user


def add_task(d, title):
    find(d, "[name=title]").send_keys(title)
    click(d, "#add")


def titles(d):
    return [e.text for e in d.find_elements(By.CSS_SELECTOR, ".task .title")]


def test_01_login_page_loads(driver):
    driver.get(f"{BASE}/login")
    assert driver.title == "Task Manager - Login"


def test_02_home_requires_login(driver):
    driver.get(BASE)
    assert "/login" in driver.current_url


def test_03_link_to_register(driver):
    driver.get(f"{BASE}/login")
    click(driver, "#to-register")
    assert "/register" in driver.current_url


def test_04_register_success(driver):
    submit_auth(driver, "register", new_user(), PASSWORD)
    assert "Account created" in text(driver)


def test_05_short_username_rejected(driver):
    submit_auth(driver, "register", "ab", PASSWORD)
    assert "Username must be at least 3" in text(driver)


def test_06_short_password_rejected(driver):
    submit_auth(driver, "register", new_user(), "123")
    assert "Password must be at least 6" in text(driver)


def test_07_duplicate_username_rejected(driver):
    user = new_user()
    submit_auth(driver, "register", user, PASSWORD)
    submit_auth(driver, "register", user, PASSWORD)
    assert "Username already taken" in text(driver)


def test_08_login_success(driver):
    user = sign_in(driver)
    assert find(driver, "#who").text == user


def test_09_wrong_password(driver):
    user = new_user()
    submit_auth(driver, "register", user, PASSWORD)
    submit_auth(driver, "login", user, "wrongpass")
    assert "Invalid username or password" in text(driver)


def test_10_unknown_user(driver):
    submit_auth(driver, "login", new_user(), PASSWORD)
    assert "Invalid username or password" in text(driver)


def test_11_logout(driver):
    sign_in(driver)
    click(driver, "#logout")
    assert "/login" in driver.current_url


def test_12_no_access_after_logout(driver):
    sign_in(driver)
    click(driver, "#logout")
    driver.get(BASE)
    assert "/login" in driver.current_url


def test_13_add_task(driver):
    sign_in(driver)
    add_task(driver, "Buy milk")
    assert titles(driver) == ["Buy milk"]


def test_14_empty_task_rejected(driver):
    sign_in(driver)
    click(driver, "#add")
    assert "Task title is required" in text(driver)
    assert titles(driver) == []


def test_15_mark_done(driver):
    sign_in(driver)
    add_task(driver, "Finish report")
    click(driver, ".toggle")
    assert "done" in find(driver, ".task").get_attribute("class")


def test_16_undo_done(driver):
    sign_in(driver)
    add_task(driver, "Finish report")
    click(driver, ".toggle")
    click(driver, ".toggle")
    assert "done" not in find(driver, ".task").get_attribute("class")


def test_17_delete_task(driver):
    sign_in(driver)
    add_task(driver, "Temporary")
    click(driver, ".delete")
    assert titles(driver) == []


def test_18_search_filters_tasks(driver):
    sign_in(driver)
    add_task(driver, "Alpha task")
    add_task(driver, "Beta task")
    find(driver, "[name=q]").send_keys("alpha")
    click(driver, "#search")
    assert titles(driver) == ["Alpha task"]


def test_19_task_persists_after_relogin(driver):
    user = sign_in(driver)
    add_task(driver, "Stored in database")
    click(driver, "#logout")
    submit_auth(driver, "login", user, PASSWORD)
    assert titles(driver) == ["Stored in database"]


def test_20_users_cannot_see_others_tasks(driver):
    sign_in(driver)
    add_task(driver, "Private task")
    click(driver, "#logout")
    sign_in(driver)
    assert titles(driver) == []
