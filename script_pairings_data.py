"""
Parse pairings data from a single event (legacy/test script).
This is a simpler version for testing individual events.

Usage:
    python script_pairings_data.py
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


def parseRoundResults(driver, eventId, round_num):
    """
    Parse pairings from a specific round using BeautifulSoup.
    This is an alternative approach to the Selenium-only method.
    """
    url = f"https://www.bestcoastpairings.com/event/{eventId}?active_tab=pairings&round={round_num}"
    driver.get(url)
    su.waitSync(driver, 1)

    # Click to show all results
    try:
        inputs = driver.find_elements(By.TAG_NAME, 'input')
        if len(inputs) > 0:
            resultsButton = inputs[0]
            actions = ActionChains(driver)
            actions.move_to_element(resultsButton)
            actions.click()
            actions.pause(1)
            actions.send_keys('A')
            actions.send_keys(Keys.ENTER)
            actions.perform()
    except:
        pass

    su.waitSync(driver, 2)

    # Scroll to load all content
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

    htmlCode = driver.page_source
    soup = BeautifulSoup(htmlCode, "html.parser")

    list_links = soup.find_all('a')

    pairings = []
    for elem in list_links:
        if "href" in elem.attrs and "/pairing/" in elem.attrs['href']:
            pairings_list = elem.find_all('p')
            pairing_obj = {}
            elem_index = 0

            if len(pairings_list) in (8, 9):
                player2NameKeyIndex = 5 if len(pairings_list) == 9 else 4
                player1ListKeyIndex = 4 if len(pairings_list) == 9 else 3

                for sub_elem in pairings_list:
                    if elem_index == 1:
                        pairing_obj["Player1"] = sub_elem.text.replace("--------", "")
                    elif elem_index == 3:
                        result = sub_elem.text
                        colon_index = result.find(":")
                        if colon_index > 1:
                            game_result = result[:colon_index]
                            game_points = result[colon_index + 1:]
                            pairing_obj['player1_result'] = game_points
                            pairing_obj['player1_score'] = game_result.strip()
                    elif elem_index == player1ListKeyIndex:
                        try:
                            htmlCode = sub_elem.contents[0]['href']
                            href_index = htmlCode.find('/list/')
                            if href_index > -1:
                                pairing_obj['Player1_list_id'] = htmlCode[href_index + 6:]
                        except:
                            pairing_obj['Player1_list_id'] = ""
                    elif elem_index == player2NameKeyIndex:
                        pairing_obj["Player2"] = sub_elem.text
                    elif elem_index == player2NameKeyIndex + 2:
                        result = sub_elem.text
                        colon_index = result.find(":")
                        if colon_index > 1:
                            game_result = result[:colon_index]
                            game_points = result[colon_index + 1:]
                            pairing_obj['player2_result'] = game_points
                            pairing_obj['player2_score'] = game_result.strip()
                    elif elem_index == player2NameKeyIndex + 3:
                        try:
                            pairing_obj['Player2_list_id'] = ""
                            htmlCode = sub_elem.contents[0]['href']
                            href_index = htmlCode.find('/list/')
                            if href_index > -1:
                                pairing_obj['Player2_list_id'] = htmlCode[href_index + 6:]
                        except:
                            pairing_obj['Player2_list_id'] = ""
                    elem_index += 1

            if pairing_obj:
                pairing_obj["round"] = round_num
                pairing_obj["game_index"] = len(pairings)
                pairings.append(pairing_obj)
                print('Added a pairing')

    return pairings


def main():
    # Test with a single event
    TEST_EVENT_ID = "ZMe2dZaoUv"  # Modify this to test different events

    print(f"Testing pairings parser with event: {TEST_EVENT_ID}")

    driver = su.createDriver()

    # Navigate to event and login
    url = f"https://www.bestcoastpairings.com/event/{TEST_EVENT_ID}?active_tab=pairings&round=1"
    driver.get(url)
    driver.maximize_window()
    su.loginAndWait(driver, 'settings.ini', 3)

    games_df = pd.DataFrame()

    # Parse multiple rounds
    for round_num in range(1, 6):
        print(f"\nParsing round {round_num}...")
        games = parseRoundResults(driver, TEST_EVENT_ID, round_num)
        if games:
            round_df = pd.json_normalize(games)
            games_df = pd.concat([games_df, round_df], ignore_index=True)
            print(f"Found {len(games)} pairings in round {round_num}")
        else:
            print(f"No pairings found in round {round_num}, stopping")
            break

    if not games_df.empty:
        games_df.to_csv("pairings_test.csv", index=False)
        print(f"\nTotal pairings found: {len(games_df)}")
        print("Output saved to: pairings_test.csv")

    driver.quit()


if __name__ == "__main__":
    main()
