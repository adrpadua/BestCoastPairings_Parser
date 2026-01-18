"""
Scrape tournament placings/standings from BestCoastPairings.com
Input: events_links.csv
Output: placingsData.csv, ./armylist/event_{id}_placings.csv

Usage:
    python app_parsePlacings.py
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
import time
import os


def parsePlacingResults(driver, eventId, skipCountMax=6):
    """
    Parse placings/standings from an event's placings tab.

    Args:
        driver: WebDriver instance
        eventId: BCP event ID
        skipCountMax: Minimum number of placings required to process

    Returns:
        List of placing objects or None if not enough data
    """
    url = f"https://www.bestcoastpairings.com/event/{eventId}?active_tab=placings"
    driver.get(url)

    su.viewAllListResults(driver)
    placings = []

    try:
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.TAG_NAME, "hr"))
        )
    except:
        pass

    # Find player search bar to confirm we're on the right page
    searchBarList = driver.find_elements(By.XPATH, '//input[@placeholder="Search for a player"]')
    if len(searchBarList) == 0:
        print(f"Could not find placings page for event {eventId}")
        return None

    # Find all placement dividers (hr elements separate each placing)
    placeElements = driver.find_elements(By.XPATH, "//hr")

    if len(placeElements) < skipCountMax:
        print(f"Skipping event {eventId} - only {len(placeElements)} placings found")
        return None

    for elem in placeElements:
        placingObj = {}

        try:
            parentDivs = elem.find_elements(By.XPATH, "../div")
            if len(parentDivs) == 0:
                continue

            parentDiv = parentDivs[0]

            # Try to expand the placing details by clicking button
            buttonList = parentDiv.find_elements(By.XPATH, './*/*[@type="button"]')
            if len(buttonList) > 0:
                button = buttonList[0]
                try:
                    actions = ActionChains(driver)
                    actions.move_to_element(button)
                    actions.click(button)
                    actions.perform()
                    time.sleep(0.3)
                except:
                    pass

            # Re-find parent div after potential expansion
            parentDiv = elem.find_element(By.XPATH, "../div")

            # Extract army list link if available
            viewList = parentDiv.find_elements(By.XPATH, './/a')
            if len(viewList) > 0:
                link = viewList[0].get_attribute('href')
                if link and '/list/' in link:
                    listId = link.split('/list/')[-1]
                    placingObj['listId'] = listId

            # Parse text content
            lines = parentDiv.text.split('\n')

            if len(lines) < 2:
                continue

            placingObj['rank'] = lines[0]
            placingObj['playerName'] = lines[1]

            if len(lines) > 2 and 'TEAM NAME' in lines[2]:
                if len(lines) > 3:
                    placingObj['teamName'] = lines[3]

            # Parse additional stats
            for line in lines:
                if "Record:" in line:
                    placingObj["record_src"] = line.replace('Record:', '').strip()
                elif "SWISS POINTS" in line:
                    placingObj["swissPoints"] = line.replace('SWISS POINTS ', '').strip()
                elif "MARGIN OF VICTORY" in line:
                    placingObj["marginOfVictory"] = line.replace('MARGIN OF VICTORY ', '').strip()
                elif "BATTLE TACTICS" in line:
                    placingObj["countBattleTactic"] = line.replace('BATTLE TACTICS ', '').strip()
                elif "GRAND STRATEGIES" in line:
                    placingObj["countGrandStrategy"] = line.replace('GRAND STRATEGIES ', '').strip()
                else:
                    acceptedTags = ['WINS SOS', 'BATTLE POINTS SOS', 'WINS EXTENDED SOS', 'BATTLE POINTS EXTENDED SOS']
                    if any(tag in line for tag in acceptedTags):
                        spaceIndex = line.rfind(' ')
                        if spaceIndex > 0:
                            key = line[0:spaceIndex]
                            keyValue = line[spaceIndex + 1:]
                            placingObj[key] = keyValue

            if placingObj.get('playerName'):
                placings.append(placingObj)

        except Exception as e:
            print(f"Error parsing placing: {e}")
            continue

    # Save individual event file
    if len(placings) > 0:
        os.makedirs('./armylist', exist_ok=True)
        df = pd.json_normalize(placings)
        df.to_csv(f"./armylist/event_{eventId}_placings.csv", index=False)
        print(f'Added {len(df)} placings for event {eventId}')

    return placings


def main():
    print("Starting placings scraper...")

    driver = su.createDriver()

    # Login first
    print("Attempting login...")
    su.loginAndWait(driver, "settings.ini", 4)

    # Load event URLs
    event_df = pd.read_csv("events_links.csv")
    event_df.reset_index()
    total_events = len(event_df)

    print(f"Found {total_events} events to process")

    all_placings = []

    for index, row in event_df.iterrows():
        eventId = row["url"][40:]  # Extract event ID from URL
        print(f"Processing event {index + 1}/{total_events}: {eventId}")

        try:
            placings = parsePlacingResults(driver, eventId)
            if placings and len(placings) > 0:
                all_placings.extend(placings)

                # Save progress
                pairings_df = pd.json_normalize(all_placings)
                pairings_df.to_csv("placingsData_progress.csv", index=False)

        except Exception as e:
            print(f"Error processing event {eventId}: {e}")
            continue

    # Final save
    pairings_df = pd.json_normalize(all_placings)
    pairings_df.to_csv("placingsData.csv", index=False)

    print(f"\nScraping complete! Processed {len(all_placings)} placings.")
    print("Output saved to: placingsData.csv")

    driver.quit()


if __name__ == "__main__":
    main()
