"""
Scrape army list URLs and full text from BestCoastPairings.com events.
Input: events_links.csv
Output: event_army_lists_progress.csv, ./armyList/event_{id}_armyLists.csv

Usage:
    python app_eventWebData.py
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
import os


def main():
    print("Starting army list scraper...")

    # Load event URLs
    event_df = pd.read_csv("events_links.csv")
    event_df.reset_index()
    total_events = len(event_df)

    print(f"Found {total_events} events to process")

    lists_df = pd.DataFrame()
    debugCount = 0
    debugMax = 2000  # Safety limit

    driver = su.createDriver()

    # Login on first event
    first_event = True

    for index, row in event_df.iterrows():
        eventUrl = row["url"]
        eventId = eventUrl[40:]  # Extract event ID from URL

        print(f"Processing event {index + 1}/{total_events}: {eventId}")

        # Login on first iteration
        if first_event:
            driver.get(eventUrl)
            su.waitSync(driver, 5)
            su.loginAndWait(driver, 'settings.ini', 5)
            first_event = False

        try:
            # Load army lists for this event
            linksList = su.loadEventList(driver, eventId)

            if len(linksList) > 6:
                # Scrape full text of each army list
                ret_df = su.scrapeArmyListFromURL(driver, linksList)

                prevLen = len(lists_df)
                lists_df = pd.concat([lists_df, ret_df], ignore_index=True)

                # Save individual event file
                os.makedirs('./armyList', exist_ok=True)
                ret_df.to_csv(f"./armyList/event_{eventId}_armyLists.csv", index=False)

                print(f"Appended {len(ret_df)} lists (total: {prevLen} -> {len(lists_df)})")

                # Save progress
                lists_df.to_csv("event_army_lists_progress.csv", index=False)
            else:
                print(f"Skipping {eventId} - only {len(linksList)} lists found")

        except Exception as e:
            print(f"Error processing event {eventId}: {e}")
            continue

        debugCount += 1
        if debugCount >= debugMax:
            print(f"Reached limit of {debugMax} events")
            break

    # Final save
    lists_df.to_csv("event_army_lists_events.csv", index=False)

    print(f"\nScraping complete! Processed {len(lists_df)} army lists.")
    print("Output saved to: event_army_lists_events.csv")

    driver.quit()


if __name__ == "__main__":
    main()
