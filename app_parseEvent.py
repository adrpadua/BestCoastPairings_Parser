"""
Scrape event metadata (name, dates, location, owner) from BestCoastPairings.com
Input: events_links.csv
Output: event_meta.csv

Usage:
    python app_parseEvent.py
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
    print("Starting event metadata scraper...")

    driver = su.createDriver()

    # Login first
    print("Attempting login...")
    su.loginAndWait(driver, "settings.ini", 4)

    eventObjs = []

    # Load event URLs
    event_df = pd.read_csv("events_links.csv")
    event_df.reset_index()
    total_events = len(event_df)

    print(f"Found {total_events} events to process")

    for index, row in event_df.iterrows():
        eventId = row["url"][40:]  # Extract event ID from URL
        print(f"Processing event {index + 1}/{total_events}: {eventId}")

        try:
            obj = su.getEventDetails(driver, eventId)
            eventObjs.append(obj)

            # Save progress periodically
            if (index + 1) % 10 == 0:
                progress_df = pd.json_normalize(eventObjs)
                progress_df.to_csv("event_meta_progress.csv", index=False)
                print(f"Progress saved: {index + 1}/{total_events}")

        except Exception as e:
            print(f"Error processing event {eventId}: {e}")
            continue

    # Final save
    event_df = pd.json_normalize(eventObjs)
    event_df.to_csv("event_meta.csv", index=False)

    print(f"\nScraping complete! Processed {len(eventObjs)} events.")
    print("Output saved to: event_meta.csv")

    driver.quit()


if __name__ == "__main__":
    main()
