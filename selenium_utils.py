from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time


def createDriver(headless=False):
    """
    Create a Selenium WebDriver using Edge or Chrome.
    Selenium 4+ automatically manages driver downloads.

    Args:
        headless: Run browser in headless mode (no visible window)

    Returns:
        WebDriver instance
    """
    # Try Edge first (common on Windows/Mac), fall back to Chrome
    try:
        options = webdriver.EdgeOptions()
        if headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        driver = webdriver.Edge(options=options)
        return driver
    except Exception as e:
        print(f"Edge not available ({e}), trying Chrome...")

    try:
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        driver = webdriver.Chrome(options=options)
        return driver
    except Exception as e:
        raise RuntimeError(f"Could not create WebDriver. Install Edge or Chrome. Error: {e}")


def viewAllListResults(driver):
    """
    Click the results dropdown and select 'All' to show all results on page.
    """
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, 'input'))
        )
    except Exception as e:
        print(f"Warning: {e}")
    finally:
        waitSync(driver, 2)
        inputs = driver.find_elements(By.TAG_NAME, 'input')
        if len(inputs) > 1:
            resultsButton = inputs[1]
            actions = ActionChains(driver)
            actions.move_to_element(resultsButton)
            actions.click()
            actions.pause(0.25)
            actions.send_keys('A')
            actions.send_keys(Keys.ENTER)
            actions.perform()
        print('time pass - view all')


def waitSync(driver, waitInSeconds=3):
    """
    Wait for a specified number of seconds using WebDriverWait.
    Uses a dummy element that won't be found to create the delay.
    """
    try:
        WebDriverWait(driver, waitInSeconds).until(
            EC.presence_of_element_located((By.ID, "Element_to_be_found_dummy"))
        )
    except:
        pass
    finally:
        print('time pass')


def waitForManualLogin(driver, timeout_seconds=120):
    """
    Navigate to login page and wait for user to manually log in.

    Args:
        driver: WebDriver instance
        timeout_seconds: How long to wait for manual login
    """
    driver.get('https://www.bestcoastpairings.com/login')
    print(f">>> Please log in manually in the browser window.")
    print(f">>> Waiting up to {timeout_seconds} seconds for login...")

    # Wait for login to complete by checking if we're redirected away from login page
    # or if certain logged-in elements appear
    start_time = time.time()
    while time.time() - start_time < timeout_seconds:
        current_url = driver.current_url
        if '/login' not in current_url:
            print(">>> Login detected! Continuing...")
            waitSync(driver, 2)
            return True
        time.sleep(2)

    print(">>> Login timeout. Continuing anyway...")
    return False


def loginAndWait(driver, config_path, waitInSeconds=3):
    """
    Attempt automated login using credentials from config file.
    Falls back to manual login if automated login fails.

    Args:
        driver: WebDriver instance
        config_path: Path to settings.ini with [bcp] user and pw
        waitInSeconds: Timeout for element waits
    """
    import configparser

    driver.get('https://www.bestcoastpairings.com/login')
    waitSync(driver, 2)

    # Try to find and click login button - website structure may have changed
    try:
        # Look for common login button patterns
        login_selectors = [
            (By.XPATH, '//button[contains(text(), "Log")]'),
            (By.XPATH, '//button[contains(text(), "Sign")]'),
            (By.CSS_SELECTOR, 'button[type="submit"]'),
            (By.XPATH, '//*[@id="root"]//header//button'),
        ]

        login_button = None
        for by, selector in login_selectors:
            try:
                login_button = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable((by, selector))
                )
                break
            except:
                continue

        if login_button:
            login_button.click()
            waitSync(driver, 1)
    except Exception as e:
        print(f"Could not find login button: {e}")

    # Try to fill in credentials
    try:
        config = configparser.ConfigParser()
        config.read(config_path)

        user = WebDriverWait(driver, waitInSeconds).until(
            EC.presence_of_element_located((By.NAME, "email"))
        )
        pw = WebDriverWait(driver, waitInSeconds).until(
            EC.presence_of_element_located((By.NAME, "password"))
        )

        user.clear()
        user.send_keys(config['bcp']['user'])
        pw.clear()
        pw.send_keys(config['bcp']['pw'])

        # Find and click submit button
        submit_btn = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_btn.click()

        waitSync(driver, waitInSeconds)
        print('Automated login attempted')

    except Exception as e:
        print(f"Automated login failed: {e}")
        print("Falling back to manual login...")
        waitForManualLogin(driver)


def loadEventList(driver, eventId):
    """
    Load event roster and extract army list URLs.

    Args:
        driver: WebDriver instance
        eventId: BCP event ID

    Returns:
        List of army list objects with event, list_url, and date
    """
    url = f"https://www.bestcoastpairings.com/event/{eventId}"
    driver.get(url)
    waitSync(driver, 2)

    date = '1970-01-01'
    try:
        # Try to get event date
        date_elem = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, '//h5[contains(text(), "202")]'))
        )
        date = date_elem.text
    except:
        pass

    # Navigate to roster tab
    url = f"https://www.bestcoastpairings.com/event/{eventId}?active_tab=roster"
    driver.get(url)
    viewAllListResults(driver)
    waitSync(driver, 5)

    htmlCode = driver.page_source
    soup = BeautifulSoup(htmlCode, "html.parser")

    list_links = soup.find_all('a')
    army_lists = []
    for li in list_links:
        if 'href' in li.attrs:
            url = li.attrs['href']
            if "list" in url:
                obj = {
                    "event": eventId,
                    "list_url": f"https://www.bestcoastpairings.com{url}",
                    "date": date
                }
                army_lists.append(obj)
    return army_lists


def scrapeArmyListFromURL(driver, army_lists):
    """
    Visit each army list URL and scrape the full list text.

    Args:
        driver: WebDriver instance
        army_lists: List of army list objects with list_url

    Returns:
        DataFrame with army list data including full_list_text
    """
    objList = []
    for al in army_lists:
        driver.get(al["list_url"])
        try:
            elem = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.CLASS_NAME, "list"))
            )
            full_list_text = elem.text
            al["full_list_text"] = full_list_text
            objList.append(al)
        except Exception as e:
            print(f"Could not scrape list: {e}")
        finally:
            print('time pass')

    df = pd.DataFrame(pd.json_normalize(objList))
    return df


def getEventDetails(driver, eventId):
    """
    Scrape event metadata from event page.

    Args:
        driver: WebDriver instance
        eventId: BCP event ID

    Returns:
        Dictionary with event details
    """
    eventObj = {'eventId': eventId}
    driver.get(f'https://www.bestcoastpairings.com/event/{eventId}')
    waitSync(driver, 2)

    try:
        # Get event name from page title or header
        title_selectors = [
            (By.TAG_NAME, 'h1'),
            (By.TAG_NAME, 'h2'),
            (By.TAG_NAME, 'h3'),
            (By.CSS_SELECTOR, '[class*="title"]'),
        ]

        for by, selector in title_selectors:
            try:
                title_elem = driver.find_element(by, selector)
                if title_elem.text:
                    eventObj["eventName"] = title_elem.text
                    break
            except:
                continue

        # Get page text and parse for details
        page_text = driver.find_element(By.TAG_NAME, 'body').text
        lines = page_text.split('\n')

        prevLine = ''
        for line in lines:
            if "EVENT STARTS" in prevLine:
                eventObj["startDate"] = line
            elif "EVENT END" in prevLine:
                eventObj["endDate"] = line
            elif "LOCATION" in prevLine:
                eventObj["location"] = line
            elif "EVENT OWNER" in prevLine:
                eventObj["eventOwner"] = line
            elif "TICKET PRICE" in prevLine:
                eventObj["ticketPrice"] = line
            prevLine = line

    except Exception as e:
        print(f"Error getting event details: {e}")
    finally:
        print('time pass')
        return eventObj
