"""
Scrape event URLs from BestCoastPairings.com events search page.
Outputs: events_links.csv

Usage:
    python app_scrapeWebData.py

Configuration:
    - Modify START_DATE and END_DATE below to set date range
    - Modify GAME_TYPE to filter by game system
"""

from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import selenium_utils as su
import time

# ============ CONFIGURATION ============
# Modify these dates as needed (MM/DD/YYYY format)
START_DATE = "01/01/2025"
END_DATE = "01/17/2026"
GAME_TYPE = "Age of Sigmar"  # Options: "Age of Sigmar", "Warhammer 40,000", etc.
# =======================================


def export_data(driver):
    """
    Parse current page source and extract event links.
    Saves to events_links.csv.
    """
    htmlCode = driver.page_source
    soup = BeautifulSoup(htmlCode, "html.parser")

    links = soup.find_all('a')
    event_links = []
    for li in links:
        if 'href' in li.attrs:
            url = li.attrs['href']
            if "/event/" in url:
                obj = {"url": f"https://www.bestcoastpairings.com{url}"}
                event_links.append(obj)

    # Deduplicate
    seen = set()
    unique_links = []
    for link in event_links:
        if link['url'] not in seen:
            seen.add(link['url'])
            unique_links.append(link)

    df = pd.DataFrame(unique_links)
    df.to_csv("events_links.csv", index=False)
    print(f'Exported {len(df)} unique event URLs')
    return df


def clear_and_type(element, text):
    """Clear an input field and type new text."""
    element.click()
    element.send_keys(Keys.CONTROL + "a")
    element.send_keys(Keys.BACKSPACE)
    time.sleep(0.2)
    element.send_keys(text)


def main():
    print("Starting BCP event scraper...")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Game type: {GAME_TYPE}")

    driver = su.createDriver()
    driver.get("https://www.bestcoastpairings.com/events")
    driver.implicitly_wait(7)

    print("Waiting for manual login if needed...")
    time.sleep(3)

    # === Set Location to "Any Location" ===
    try:
        loc_elem = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#mui-component-select-location"))
        )
        actions = ActionChains(driver)
        actions.move_to_element(loc_elem)
        actions.click(loc_elem)
        actions.pause(0.5)
        actions.send_keys("Any Location")
        actions.send_keys(Keys.ENTER)
        actions.perform()
        print('Set location to Any')
    except Exception as e:
        print(f"Could not set location: {e}")

    su.waitSync(driver, 1)

    # === Set Start Date ===
    try:
        # Find date inputs - they may have dynamic IDs
        date_inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="text"]')
        start_input = None
        end_input = None

        for inp in date_inputs:
            placeholder = inp.get_attribute('placeholder') or ''
            value = inp.get_attribute('value') or ''
            # Look for date-like inputs
            if 'date' in placeholder.lower() or '/' in value:
                if start_input is None:
                    start_input = inp
                else:
                    end_input = inp
                    break

        if start_input:
            actions = ActionChains(driver)
            actions.move_to_element(start_input)
            actions.click(start_input)
            actions.perform()
            time.sleep(0.3)
            start_input.send_keys(Keys.CONTROL + "a")
            start_input.send_keys(START_DATE)
            print(f'Set start date to {START_DATE}')

        su.waitSync(driver, 1)

        if end_input:
            actions = ActionChains(driver)
            actions.move_to_element(end_input)
            actions.click(end_input)
            actions.perform()
            time.sleep(0.3)
            end_input.send_keys(Keys.CONTROL + "a")
            end_input.send_keys(END_DATE)
            print(f'Set end date to {END_DATE}')

    except Exception as e:
        print(f"Could not set dates: {e}")

    su.waitSync(driver, 1)

    # === Set Game Type ===
    try:
        gameType = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "#mui-component-select-gameType"))
        )
        actions = ActionChains(driver)
        actions.move_to_element(gameType)
        actions.click(gameType)
        actions.perform()
        su.waitSync(driver, 1)

        # Find and click the game type option
        game_option = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.XPATH, f"//*[text()='{GAME_TYPE}']"))
        )
        game_option.click()
        print(f'Set game type to {GAME_TYPE}')
    except Exception as e:
        print(f"Could not set game type: {e}")

    su.waitSync(driver, 1)

    # === Click Search Button ===
    try:
        searchButton = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[type="submit"]'))
        )
        actions = ActionChains(driver)
        actions.move_to_element(searchButton)
        actions.click(searchButton)
        actions.perform()
        print('Clicked search')
    except Exception as e:
        print(f"Could not click search: {e}")

    su.waitSync(driver, 3)

    # === Load More Loop ===
    pagesLoaded = 0
    while True:
        try:
            su.waitSync(driver, 2)

            # Scroll to bottom
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)

            # Find and click "Load More" button
            loadMoreButton = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, "//*[text()='Load More']"))
            )

            actions = ActionChains(driver)
            actions.move_to_element(loadMoreButton)
            actions.click(loadMoreButton)
            actions.perform()

            pagesLoaded += 1
            print(f"Loaded page {pagesLoaded}")

            # Export progress
            export_data(driver)

        except Exception as e:
            print(f"No more 'Load More' button found or error: {e}")
            break

    # Final export
    df = export_data(driver)
    print(f"\nScraping complete! Found {len(df)} events.")
    print("Output saved to: events_links.csv")

    driver.quit()


if __name__ == "__main__":
    main()
