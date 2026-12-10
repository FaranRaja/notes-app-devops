import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("BASE_URL", "http://webapp:5000")


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.binary_location = "/usr/bin/chromium"
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,800")
    drv = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=options)
    yield drv
    drv.quit()


def add_note(driver, title, content):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "content").send_keys(content)
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "notes-list"))
    )


def test_homepage_loads(driver):
    driver.get(BASE_URL)
    heading = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "page-title"))
    )
    assert heading.text == "Notes Manager"
    assert "Notes Manager" in driver.title


def test_add_note_is_saved_in_database(driver):
    title = "Note-" + uuid.uuid4().hex[:8]
    add_note(driver, title, "created by selenium")
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title in titles


def test_note_persists_after_reload(driver):
    title = "Persist-" + uuid.uuid4().hex[:8]
    add_note(driver, title, "persistence check")
    driver.refresh()
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title in titles


def test_delete_note(driver):
    title = "Delete-" + uuid.uuid4().hex[:8]
    add_note(driver, title, "to be deleted")
    items = driver.find_elements(By.CLASS_NAME, "note-item")
    target = [i for i in items if title in i.text][0]
    target.find_element(By.CLASS_NAME, "delete-btn").click()
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "notes-list"))
    )
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "note-title")]
    assert title not in titles