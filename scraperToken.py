import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def scrape_token(tokenAddress, chain, tokenName, clean_value, envProd):
    
    
    try:
        url = f"https://debank.com/token/{chain}/{tokenAddress}/overview"
        print('URL:', url)
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--no-sandbox')

        if envProd:
            service = Service('/usr/bin/chromedriver')
        else:
            service = Service(ChromeDriverManager().install())

        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.get(url)

        WebDriverWait(driver, 120).until(EC.presence_of_element_located((By.CLASS_NAME, "db-table-main")))

        parent_div = driver.find_elements(By.XPATH, ".//div[contains(@class, 'TokenDetailHeader_desc')]")
        
        if parent_div:
            price_span = parent_div[0].find_element(By.XPATH, ".//span[contains(@class, 'TokenDetailHeader_descVal')]")
            try:
                monetary_value = price_span.find_element(By.XPATH, ".//div/span[contains(text(), '$')]").text.strip()
                if '<$' in monetary_value:
                    raise ValueError("Contains <$")

                return monetary_value
            except Exception as e:
                try:
                    time.sleep(10)
                    WebDriverWait(driver, 120).until(EC.presence_of_element_located((By.CLASS_NAME, "db-table-body")))
                    db_table_body = driver.find_element(By.CLASS_NAME, "db-table-body")
                    first_row = db_table_body.find_element(By.XPATH, ".//div[contains(@class, 'db-table-wrappedRow')]")

                    time.sleep(10)
                    second_cell = first_row.find_elements(By.XPATH, ".//div[contains(@class, 'db-table-cell')]")[1]
                    text_divs = second_cell.find_elements(By.XPATH, ".//div")
                    if len(text_divs) >= 2:
                        value1 = clean_value(second_cell.find_element(By.XPATH, ".//div/div[1]").text.split()[0])
                        value2 = clean_value(second_cell.find_element(By.XPATH, ".//div[contains(@class, 'HolderList_followerCount')]").text.strip())
                        return str(float(value2) / float(value1))
                    else:
                        print("Expected values not found in the second db-table-cell.")
                        return ""
                except Exception as inner_e:
                    print("Error searching in 'db-table-body':", inner_e)
                    return ""
        else:
            return ""
    except Exception as e:
        print(f"Error getting the monetary amount: {tokenAddress} {chain} {tokenName}", e)
        return ""
    finally:
        driver.quit()