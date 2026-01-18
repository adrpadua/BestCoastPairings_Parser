"""
Scrape round-by-round pairings from BestCoastPairings.com
Input: events_links.csv
Output: pairingsData.csv, ./armylist/event_{id}_round{n}.csv

Usage:
    python app_parseRounds.py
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


def parseRoundResults(driver, eventId, round_num, prevRoundTitle):
    """
    Parse pairings from a specific round of an event.

    Args:
        driver: WebDriver instance
        eventId: BCP event ID
        round_num: Round number to parse
        prevRoundTitle: Title of previous round (to detect duplicates)

    Returns:
        Tuple of (pairings list, round title)
    """
    url = f"https://www.bestcoastpairings.com/event/{eventId}?active_tab=pairings&round={round_num}"
    driver.get(url)

    su.viewAllListResults(driver)
    pairingRound = []
    roundTitle = "No Title"

    try:
        WebDriverWait(driver, 4).until(
            EC.presence_of_element_located((By.LINK_TEXT, "View List"))
        )
    except Exception as e:
        print(f"Warning: {e}")

    # Get round title
    try:
        roundTitleElem = driver.find_element(By.XPATH, '//div[contains(@id, "tabpanel")]//p')
        roundTitle = roundTitleElem.text
    except:
        roundTitle = f"Round {round_num}"

    # Find game pairings
    try:
        headTag = driver.find_element(By.TAG_NAME, "h6")
        pHeadTag = headTag.find_element(By.XPATH, "../../../../div")
        games = pHeadTag.find_elements(By.XPATH, "./div/div/a")
    except:
        print(f"Could not find pairings for round {round_num}")
        return pairingRound, roundTitle

    for g in games:
        try:
            # Get table number
            tableNumber = g.find_element(By.XPATH, ".//div/p").text

            # Get player info
            child_divs = g.find_elements(By.XPATH, './/div/div/a')

            pairing_obj = {
                "round": round_num,
                "eventId": eventId,
                "tableNumber": tableNumber
            }

            playerName = ""
            nameEnd = 0

            for child in child_divs:
                lines = child.text.split('\n')
                pairingId = child.get_attribute("href")
                if pairingId and '/pairing/' in pairingId:
                    pairingId = pairingId.split('/pairing/')[-1]
                    pairing_obj['pairingId'] = pairingId

                for line in lines:
                    if nameEnd == 0:
                        if "-----" not in line:
                            playerName = (playerName + " " + line).strip()
                            pairing_obj['playerName'] = playerName
                        else:
                            playerName = ""
                            nameEnd = 1

                    elif "Loss:" in line:
                        pairing_obj["playerResult"] = 'Loss'
                        pairing_obj["score"] = line[5:].strip()

                    elif "Win:" in line:
                        pairing_obj["playerResult"] = 'Win'
                        pairing_obj["score"] = line[4:].strip()

                    elif "Draw:" in line:
                        pairing_obj["playerResult"] = 'Draw'
                        pairing_obj["score"] = line[5:].strip()

                    elif line in ("View List", "No List"):
                        if line == "View List":
                            try:
                                c2 = child.find_element(By.TAG_NAME, 'a')
                                listUrl = c2.get_attribute('href')
                                if listUrl and '/list/' in listUrl:
                                    pairing_obj["playerListId"] = listUrl.split('/list/')[-1]
                            except:
                                pass

                        # Save this player and reset for next
                        if pairing_obj.get('playerName'):
                            pairingRound.append(pairing_obj.copy())

                        pairing_obj = {
                            "round": round_num,
                            "eventId": eventId,
                            "tableNumber": tableNumber,
                            "pairingId": pairing_obj.get('pairingId', '')
                        }
                        playerName = ""
                        nameEnd = 0

                    elif '------' in line and nameEnd == 1:
                        pass  # End of player section

        except Exception as e:
            print(f"Error parsing game: {e}")
            continue

    # Save individual round file
    if len(pairingRound) > 0:
        os.makedirs('./armylist', exist_ok=True)
        df = pd.json_normalize(pairingRound)
        df.to_csv(f"./armylist/event_{eventId}_round{round_num}.csv", index=False)
        print(f'Added {len(pairingRound)} pairings for round {round_num}')

    return pairingRound, roundTitle


def main():
    print("Starting pairings scraper...")

    driver = su.createDriver()

    # Login first
    print("Attempting login...")
    su.loginAndWait(driver, "settings.ini", 4)

    # Load event URLs
    event_df = pd.read_csv("events_links.csv")
    event_df.reset_index()
    total_events = len(event_df)

    print(f"Found {total_events} events to process")

    all_pairings = []

    for index, row in event_df.iterrows():
        eventId = row["url"][40:]  # Extract event ID from URL
        print(f"Processing event {index + 1}/{total_events}: {eventId}")

        roundTitle = ""
        prevRoundTitle = ""
        round_num = 1

        # Iterate through rounds until we hit a duplicate or error
        while True:
            print(f"  Parsing round {round_num}")

            try:
                pairings, roundTitle = parseRoundResults(driver, eventId, round_num, prevRoundTitle)
            except Exception as e:
                print(f"  Could not parse round {round_num}: {e}")
                break

            if roundTitle == prevRoundTitle:
                print(f"  Duplicate round detected, moving to next event")
                break

            if pairings:
                all_pairings.extend(pairings)

            prevRoundTitle = roundTitle
            round_num += 1

            # Safety limit - most events have < 10 rounds
            if round_num > 15:
                print("  Reached round limit, moving to next event")
                break

        # Save progress after each event
        if all_pairings:
            pairings_df = pd.json_normalize(all_pairings)
            pairings_df.to_csv("pairingsData_progress.csv", index=False)

    # Final save
    pairings_df = pd.json_normalize(all_pairings)
    pairings_df.to_csv("pairingsData.csv", index=False)

    print(f"\nScraping complete! Processed {len(all_pairings)} pairings.")
    print("Output saved to: pairingsData.csv")

    driver.quit()


if __name__ == "__main__":
    main()
