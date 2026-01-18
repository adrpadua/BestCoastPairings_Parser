"""
Load and process a single event (legacy/test script).
This is a simpler version for testing individual events.

Usage:
    python script_parseEvent.py
"""

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import selenium_utils as su
import ParserUtilities as pu


def main():
    # Test with a single event
    TEST_EVENT_ID = "Dv3LDfBRAU"  # Modify this to test different events

    print(f"Loading event: {TEST_EVENT_ID}")

    lists_df = pd.DataFrame()

    driver = su.createDriver()

    # Navigate to event and login
    driver.get(f'https://www.bestcoastpairings.com/event/{TEST_EVENT_ID}')
    su.waitSync(driver, 2)

    # Load event list
    army_lists = su.loadEventList(driver, TEST_EVENT_ID)
    print(f"Found {len(army_lists)} army lists")

    if army_lists:
        print("First few lists:")
        for al in army_lists[:3]:
            print(f"  - {al['list_url']}")

    driver.quit()


if __name__ == "__main__":
    main()
