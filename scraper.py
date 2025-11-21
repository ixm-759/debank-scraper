from scraperToken import scrape_token
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import unicodedata
import re
import requests

def clean_value(value):
    # Remove commas and special characters
    return value.replace(",", "").replace("$", "").replace("<", "").strip()

def replace_subscripts_with_zeros(text):
    result = []
    buffer = ""

    for char in text:
        if unicodedata.name(char, "").startswith("SUBSCRIPT"):
            buffer += char  
        else:
            if buffer:
                numeric_value = "".join(str(int(unicodedata.numeric(c))) for c in buffer if unicodedata.numeric(c, None) is not None)
                if numeric_value.isdigit():
                    result.append("0" * int(numeric_value))
                buffer = ""  # Reset buffer

            result.append(char)

    if buffer:
        numeric_value = "".join(str(int(unicodedata.numeric(c))) for c in buffer if unicodedata.numeric(c, None) is not None)
        if numeric_value.isdigit():
            result.append("0" * int(numeric_value))

    return "".join(result)

def is_address(address: str) -> bool:
    pattern = r"^0x[a-fA-F0-9]{40}$"
    return bool(re.match(pattern, address))
def scrape_data(owner_address, accList=[], envProd: bool = False):
    stablesList = ['USDC', 'USDT', 'USDC.e (Bridged)', 'USDe', 'DAI']
    
    try:
        url = f"https://debank.com/profile/{owner_address}"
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
        
        try:
            show_all_button = driver.find_element(By.XPATH, "//span[text()='Show all']")
            show_all_button.click()
        except:
            print("The 'Show all' button is not available.")
        
        rows = driver.find_elements(By.CLASS_NAME, "db-table-wrappedRow")
        
        data = []

        for row in rows:
            try:
                token = row.find_element(By.XPATH, ".//a[contains(@class, 'TokenWallet_detailLink')]").text
                price = replace_subscripts_with_zeros(clean_value(row.find_element(By.XPATH, ".//div[contains(@class, 'db-table-cell')][2]").text.strip()))
                amount = replace_subscripts_with_zeros(clean_value(row.find_element(By.XPATH, ".//div[contains(@class, 'db-table-cell')][3]").text.strip()))
                usdvalue = clean_value(row.find_element(By.XPATH, ".//div[contains(@class, 'db-table-cell')][4]").text.strip())
                
                if not usdvalue:
                    usdvalue = str(float(price) * float(amount))

                usdvalue = clean_value(usdvalue)
                usdvalue_numeric = float(usdvalue) if usdvalue else 0
                
                if usdvalue_numeric < 5:
                    continue

                first_cell = row.find_element(By.XPATH, ".//div[contains(@class, 'db-table-cell')][1]")
                links = first_cell.find_elements(By.TAG_NAME, "a")
                last_link = links[-1]
                href = last_link.get_attribute("href")
                match = re.search(r'/token/([^/]+)/', href)
                chain = match.group(1) if match else 'Not identified'
                token_link = row.find_element(By.XPATH, ".//a[contains(@class, 'TokenWallet_detailLink')]")
                href = token_link.get_attribute("href")
                match = re.search(r'/token/[^/]+/([^/]+)', href)
                if match:
                    address = match.group(1)
                else:
                    address = None

                item = {
                    "token0_name": token,
                    "token0_address": address,
                    "token0_amount": amount,
                    "token0_usdvalue": usdvalue,
                    "token0_price": price,
                    "token1_name": "",
                    "token1_address": "",
                    "token1_amount": "",
                    "token1_usdvalue": "",
                    "token1_price": "",
                    "usdvalue": usdvalue,
                    "type_": "wallet",
                    "chain": chain,
                }

                data.append(item)
            except Exception as e:
                print(f"Error extracting data from a row: {e}")

        project_elements = driver.find_elements(By.XPATH, "//*[contains(@class, 'Project_project')]")
        
        
        for i, project in enumerate(project_elements):
            
            try:
                chain_element = project.find_element(By.XPATH, ".//div[contains(@class, 'ProjectTitle_projectTitle')]")
                chain = chain_element.get_attribute("id").split("_")[0]
                
                
                panels = project.find_elements(By.XPATH, ".//div[contains(@class, 'Panel_container')]")
                
                
                for j, panel in enumerate(panels):
                    type_element = panel.find_element(By.XPATH, ".//div[contains(@class, 'BookMark_bookmark')]")
                    type_ = type_element.text
                    
                    
                    rows_contents = panel.find_elements(By.XPATH, ".//div[contains(@class, 'table_contentRow')]")
                    
                    
                    # DEBUG: If rows not found, search for similar classes
                    if len(rows_contents) == 0:
                        
                        
                        # Search for all classes containing 'contentRow'
                        alt_rows1 = panel.find_elements(By.XPATH, ".//div[contains(@class, 'contentRow')]")
                        
                        
                        # Search for all classes containing 'table_content'
                        alt_rows2 = panel.find_elements(By.XPATH, ".//div[contains(@class, 'table_content')]")
                        
                        
                        # Search by structure - divs inside table_content
                        table_content = panel.find_elements(By.XPATH, ".//div[contains(@class, 'table_content')]")
                        if len(table_content) > 0:
                            direct_divs = table_content[0].find_elements(By.XPATH, "./div")
                            
                            if len(direct_divs) > 0:
                                
                                rows_contents = direct_divs  # Use these as rows
                                
                        
                        # If still not found, show the entire HTML structure of the panel
                        if len(rows_contents) == 0:
                            print(f"    🚨 DEBUG: Panel HTML structure:")
                            print(f"        {panel.get_attribute('outerHTML')[:500]}...")  # First 500 chars
                    
                    for k, row in enumerate(rows_contents):
                        
                        
                        # Different logic for "Locked" type
                        if type_ == "Locked":
                            
                            # In Locked, there is only one token per row
                            labels = row.find_element(By.XPATH, ".//div[contains(@class, 'LabelWithIcon_container')]")
                            tokens = labels.find_elements(By.TAG_NAME, "a")
                            token0 = tokens[0].text if len(tokens) > 0 else ""
                            token1 = ""  # There is no second token in Locked
                            address0 = (
                                tokens[0].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 0 and tokens[0].get_attribute("href")
                                else ""
                            )
                            address1 = ""
                            
                        elif type_ == "Yield":
                            
                            # In Yield, there are two tokens per row (similar to Liquidity)
                            labels = row.find_element(By.XPATH, ".//div[contains(@class, 'LabelWithIcon_container')]")
                            tokens = labels.find_elements(By.TAG_NAME, "a")
                            token0 = tokens[0].text if len(tokens) > 0 else ""
                            token1 = tokens[1].text if len(tokens) > 1 else ""
                            address0 = (
                                tokens[0].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 0 and tokens[0].get_attribute("href")
                                else ""
                            )
                            address1 = (
                                tokens[1].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 1 and tokens[1].get_attribute("href")
                                else ""
                            )
                            
                        elif type_ == "Liquidity Pool":
                            
                            # In Liquidity Pool, there are two tokens per row
                            labels = row.find_element(By.XPATH, ".//div[contains(@class, 'LabelWithIcon_container')]")
                            tokens = labels.find_elements(By.TAG_NAME, "a")
                            token0 = tokens[0].text if len(tokens) > 0 else ""
                            token1 = tokens[1].text if len(tokens) > 1 else ""
                            address0 = (
                                tokens[0].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 0 and tokens[0].get_attribute("href")
                                else ""
                            )
                            address1 = (
                                tokens[1].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 1 and tokens[1].get_attribute("href")
                                else ""
                            )
                            
                        elif type_ == "Farming":
                            
                            # In Farming, there are two tokens per row (similar to Liquidity Pool)
                            labels = row.find_element(By.XPATH, ".//div[contains(@class, 'LabelWithIcon_container')]")
                            tokens = labels.find_elements(By.TAG_NAME, "a")
                            token0 = tokens[0].text if len(tokens) > 0 else ""
                            token1 = tokens[1].text if len(tokens) > 1 else ""
                            address0 = (
                                tokens[0].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 0 and tokens[0].get_attribute("href")
                                else ""
                            )
                            address1 = (
                                tokens[1].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 1 and tokens[1].get_attribute("href")
                                else ""
                            )
                            
                        else:
                            # Lógica original para otros tipos
                            labels = row.find_element(By.XPATH, ".//div[contains(@class, 'LabelWithIcon_container')]")
                            tokens = labels.find_elements(By.TAG_NAME, "a")
                            findTokens = type_ != "Rewards"
                            token0 = tokens[0].text if len(tokens) > 0 and findTokens else ""
                            token1 = tokens[1].text if len(tokens) > 1 and findTokens else ""
                            address0 = (
                                tokens[0].get_attribute("href").split("/")[-1] 
                                if len(tokens) > 0 and tokens[0].get_attribute("href") and findTokens
                                else tokens[0].text if len(tokens) > 0 
                                else ""
                            )
                            address1 = tokens[1].get_attribute("href").split("/")[-1] if len(tokens) > 1 and findTokens else ""
                            
                        
                        divs = row.find_elements(By.XPATH, "./div")
                        if token0 == "":
                            token0 = divs[0].text.strip()
                        
                        # Different logic to extract amounts according to type
                        if type_ == "Locked":
                            
                            
                            
                            # Show content of each div for debug
                            for idx, div in enumerate(divs):
                                div_text = div.text.strip()
                                div_html = div.get_attribute('outerHTML')[:200]  # First 200 chars
                                
                                
                            
                            # Para Locked: div[0]=Pool, div[1]=Balance, div[2]=USD Value
                            if len(divs) >= 3:
                                amount_div = divs[1]  # Balance
                                usdvalue_div = divs[2]  # USD Value
                                
                                
                                
                                
                                # Search for spans inside divs (actual HTML structure)
                                amount_spans = amount_div.find_elements(By.TAG_NAME, "span")
                                usdvalue_spans = usdvalue_div.find_elements(By.TAG_NAME, "span")
                                
                                
                                
                                
                                if amount_spans:
                                    amount_text = amount_spans[0].text.strip()
                                    
                                    
                                    # If span is empty, search for divs inside the span
                                    if not amount_text:
                                        inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                        if inner_divs:
                                            amount_text = inner_divs[0].text.strip()
                                            
                                else:
                                    amount_text = amount_div.text.strip()
                                    
                                
                                if usdvalue_spans:
                                    usdvalue_text = usdvalue_spans[0].text.strip()
                                    
                                    
                                    # If span is empty, try to get innerHTML or search for text inside
                                    if not usdvalue_text:
                                        # Try with innerHTML
                                        innerHTML = usdvalue_spans[0].get_attribute('innerHTML')
                                        
                                        
                                        # If innerHTML directly contains the text
                                        if innerHTML and '$' in innerHTML:
                                            # Extract only the text, without HTML tags
                                            text_match = re.search(r'\$[\d,]+\.?\d*', innerHTML)
                                            if text_match:
                                                usdvalue_text = text_match.group()
                                                
                                        
                                        # If we still don't have text, search for divs inside the span
                                        if not usdvalue_text:
                                            inner_divs = usdvalue_spans[0].find_elements(By.TAG_NAME, "div")
                                            if inner_divs:
                                                usdvalue_text = inner_divs[0].text.strip()
                                                
                                        
                                        # If it still doesn't work, try with textContent from the parent div
                                        if not usdvalue_text:
                                            textContent = usdvalue_div.get_attribute('textContent')
                                            
                                            if textContent and '$' in textContent:
                                                usdvalue_text = textContent.strip()
                                                
                                else:
                                    usdvalue_text = usdvalue_div.text.strip()
                                    
                                    
                            else:
                                
                                continue
                                
                            usdvalue = clean_value(usdvalue_text)
                            usdvalue_numeric = float(usdvalue) if usdvalue else 0
                            

                            if usdvalue_numeric < 5:
                                
                                continue
                            
                            # For Locked, extract only the token amount
                            
                            
                            # Extract only the number (before the token name)
                            amount_parts = amount_text.split()
                            
                            amount0 = replace_subscripts_with_zeros(clean_value(amount_parts[0])) if len(amount_parts) > 0 else ""
                            amount1 = ""  # There is no second token in Locked
                            
                            
                        elif type_ == "Yield":
                            
                            
                            
                            # For Yield: div[0]=Pool Name, div[1]=Pool Tokens, div[2]=Balance, div[3]=USD Value
                            if len(divs) >= 4:
                                amount_div = divs[2]  # Balance (contains both tokens)
                                usdvalue_div = divs[3]  # USD Value
                            else:
                                
                                continue
                            
                            # Extract USD value (same as in Locked)
                            usdvalue_spans = usdvalue_div.find_elements(By.TAG_NAME, "span")
                            if usdvalue_spans:
                                usdvalue_text = usdvalue_spans[0].text.strip()
                                if not usdvalue_text:
                                    innerHTML = usdvalue_spans[0].get_attribute('innerHTML')
                                    if innerHTML and '$' in innerHTML:
                                        text_match = re.search(r'\$[\d,]+\.?\d*', innerHTML)
                                        if text_match:
                                            usdvalue_text = text_match.group()
                                            
                            else:
                                usdvalue_text = usdvalue_div.text.strip()
                            
                            usdvalue = clean_value(usdvalue_text)
                            usdvalue_numeric = float(usdvalue) if usdvalue else 0
                            
                            
                            if usdvalue_numeric < 5:
                                
                                continue
                            
                            # For Yield, extract amounts from both tokens in the span
                            amount_spans = amount_div.find_elements(By.TAG_NAME, "span")
                            if amount_spans:
                                # Search for divs inside the span that contain the amounts
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                
                                
                                if len(inner_divs) >= 2:
                                    # First div contains the first token
                                    amount0_text = inner_divs[0].text.strip()
                                    amount0_parts = amount0_text.split()
                                    amount0 = replace_subscripts_with_zeros(clean_value(amount0_parts[0])) if len(amount0_parts) > 0 else ""
                                    
                                    # Second div contains the second token
                                    amount1_text = inner_divs[1].text.strip()
                                    amount1_parts = amount1_text.split()
                                    amount1 = replace_subscripts_with_zeros(clean_value(amount1_parts[0])) if len(amount1_parts) > 0 else ""
                                    
                                    
                                    
                                else:
                                    
                                    amount0 = ""
                                    amount1 = ""
                            else:
                                
                                amount0 = ""
                                amount1 = ""
                        elif type_ == "Liquidity Pool":
                            
                            
                            
                            # For Liquidity Pool: div[0]=Pool, div[1]=Balance, div[2]=Rewards, div[3]=USD Value
                            if len(divs) >= 4:
                                amount_div = divs[1]  # Balance (contains both tokens)
                                usdvalue_div = divs[3]  # USD Value
                            else:
                                
                                continue
                            
                            # Extract USD value (same as in Yield)
                            usdvalue_spans = usdvalue_div.find_elements(By.TAG_NAME, "span")
                            if usdvalue_spans:
                                usdvalue_text = usdvalue_spans[0].text.strip()
                                if not usdvalue_text:
                                    innerHTML = usdvalue_spans[0].get_attribute('innerHTML')
                                    if innerHTML and '$' in innerHTML:
                                        text_match = re.search(r'\$[\d,]+\.?\d*', innerHTML)
                                        if text_match:
                                            usdvalue_text = text_match.group()
                                            
                            else:
                                usdvalue_text = usdvalue_div.text.strip()
                            
                            usdvalue = clean_value(usdvalue_text)
                            usdvalue_numeric = float(usdvalue) if usdvalue else 0
                            
                            
                            if usdvalue_numeric < 5:
                                
                                continue
                            
                            # For Liquidity Pool, extract amounts from both tokens in the span (same as Yield)
                            amount_spans = amount_div.find_elements(By.TAG_NAME, "span")
                            if amount_spans:
                                # Search for divs inside the span that contain the amounts
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                
                                
                                if len(inner_divs) >= 2:
                                    # First div contains the first token
                                    amount0_text = inner_divs[0].text.strip()
                                    amount0_parts = amount0_text.split()
                                    amount0 = replace_subscripts_with_zeros(clean_value(amount0_parts[0])) if len(amount0_parts) > 0 else ""
                                    
                                    # Second div contains the second token
                                    amount1_text = inner_divs[1].text.strip()
                                    amount1_parts = amount1_text.split()
                                    amount1 = replace_subscripts_with_zeros(clean_value(amount1_parts[0])) if len(amount1_parts) > 0 else ""
                                    
                                    
                                    
                                else:
                                    
                                    amount0 = ""
                                    amount1 = ""
                            else:
                                
                                amount0 = ""
                                amount1 = ""
                        elif type_ == "Farming":
                            
                            
                            
                            # For Farming: div[0]=Pool, div[1]=Balance, div[2]=Rewards, div[3]=USD Value
                            if len(divs) >= 4:
                                amount_div = divs[1]  # Balance (contains both tokens)
                                usdvalue_div = divs[3]  # USD Value
                            else:
                                
                                continue
                            
                            # Extract USD value (same as in Liquidity Pool)
                            usdvalue_spans = usdvalue_div.find_elements(By.TAG_NAME, "span")
                            if usdvalue_spans:
                                usdvalue_text = usdvalue_spans[0].text.strip()
                                if not usdvalue_text:
                                    innerHTML = usdvalue_spans[0].get_attribute('innerHTML')
                                    if innerHTML and '$' in innerHTML:
                                        text_match = re.search(r'\$[\d,]+\.?\d*', innerHTML)
                                        if text_match:
                                            usdvalue_text = text_match.group()
                                            
                            else:
                                usdvalue_text = usdvalue_div.text.strip()
                            
                            usdvalue = clean_value(usdvalue_text)
                            usdvalue_numeric = float(usdvalue) if usdvalue else 0
                            
                            
                            if usdvalue_numeric < 5:
                                
                                continue
                            
                            # For Farming, extract amounts from both tokens in the span (same as Liquidity Pool)
                            amount_spans = amount_div.find_elements(By.TAG_NAME, "span")
                            if amount_spans:
                                # Search for divs inside the span that contain the amounts
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                
                                
                                if len(inner_divs) >= 2:
                                    # First div contains the first token
                                    amount0_text = inner_divs[0].text.strip()
                                    amount0_parts = amount0_text.split()
                                    amount0 = replace_subscripts_with_zeros(clean_value(amount0_parts[0])) if len(amount0_parts) > 0 else ""
                                    
                                    # Second div contains the second token
                                    amount1_text = inner_divs[1].text.strip()
                                    amount1_parts = amount1_text.split()
                                    amount1 = replace_subscripts_with_zeros(clean_value(amount1_parts[0])) if len(amount1_parts) > 0 else ""
                                    
                                    
                                    
                                else:
                                    
                                    amount0 = ""
                                    amount1 = ""
                            else:
                                
                                amount0 = ""
                                amount1 = ""
                        else:
                            # Original logic for other types
                            if len(divs) == 4:
                                amount_div = divs[1] if type_ != "Rewards" else divs[2]
                                usdvalue_div = divs[3]
                            elif len(divs) == 3:
                                amount_div = divs[1] if type_ != "Rewards" else divs[2]
                                usdvalue_div = divs[2]
                            else:
                                continue  # If it doesn't have 3 or 4 divs, skip this row
                        
                            usdvalue = clean_value(usdvalue_div.text.strip())
                            usdvalue_numeric = float(usdvalue) if usdvalue else 0

                            if usdvalue_numeric < 5:
                                continue
                            
                            if type_ == "Yield":
                                amount_div = divs[2]
                            
                            amounts = amount_div.find_elements(By.TAG_NAME, "div")
                            amount0 = replace_subscripts_with_zeros(clean_value(amounts[0].text.split()[0])) if len(amounts) > 0 else ""
                            amount1 = replace_subscripts_with_zeros(clean_value(amounts[1].text.split()[0])) if len(amounts) > 1 else ""
                            
                        # Check images according to type
                        if type_ == "Locked":
                            # For Locked, check images in amount_div directly
                            has_img0 = len(amount_div.find_elements(By.TAG_NAME, "img")) > 0
                            has_img1 = False  # There is no second token in Locked
                        elif type_ == "Yield":
                            # For Yield, check images in inner divs
                            has_img0 = False
                            has_img1 = False
                            if amount_spans and len(amount_spans) > 0:
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                if len(inner_divs) >= 1:
                                    has_img0 = len(inner_divs[0].find_elements(By.TAG_NAME, "img")) > 0
                                if len(inner_divs) >= 2:
                                    has_img1 = len(inner_divs[1].find_elements(By.TAG_NAME, "img")) > 0
                        elif type_ == "Liquidity Pool":
                            # For Liquidity Pool, check images in inner divs (same as Yield)
                            has_img0 = False
                            has_img1 = False
                            if amount_spans and len(amount_spans) > 0:
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                if len(inner_divs) >= 1:
                                    has_img0 = len(inner_divs[0].find_elements(By.TAG_NAME, "img")) > 0
                                if len(inner_divs) >= 2:
                                    has_img1 = len(inner_divs[1].find_elements(By.TAG_NAME, "img")) > 0
                        elif type_ == "Farming":
                            # For Farming, check images in inner divs (same as Liquidity Pool)
                            has_img0 = False
                            has_img1 = False
                            if amount_spans and len(amount_spans) > 0:
                                inner_divs = amount_spans[0].find_elements(By.TAG_NAME, "div")
                                if len(inner_divs) >= 1:
                                    has_img0 = len(inner_divs[0].find_elements(By.TAG_NAME, "img")) > 0
                                if len(inner_divs) >= 2:
                                    has_img1 = len(inner_divs[1].find_elements(By.TAG_NAME, "img")) > 0
                        else:
                            # Original logic for other types
                            has_img0 = len(amounts[0].find_elements(By.TAG_NAME, "img")) > 0 if len(amounts) > 0 else False
                            has_img1 = len(amounts[1].find_elements(By.TAG_NAME, "img")) > 0 if len(amounts) > 1 else False
                        
                        token0_price = ""
                        token0_usdvalue = ""
                        token1_price = ""
                        token1_usdvalue = ""
                        if token0 in stablesList:
                            token0_price = "1"
                            token0_usdvalue = float(amount0) * float(token0_price)
                        if token1 in stablesList:
                            token1_price = "1"
                            token1_usdvalue = float(amount1) * float(token1_price)
                        
                        oldToken0 = ""
                        oldToken1 = ""
                        oldAddress0 = ""
                        oldAddress1 = ""
                        
                        if "abcLYNX" in token0 or has_img0:
                            token0_price = "0"
                        
                        if "abcLYNX" in token1 or has_img1:
                            token1_price = "0"
                        
                        if "veLYNX" in token0:
                            oldAddress0 = address0
                            address0 = "0x1a51b19ce03dbe0cb44c1528e34a7edd7771e9af"
                            oldToken0 = token0
                            token0 = "LYNX"

                        if "veLYNX" in token1:
                            oldAddress1 = address1
                            address1 = "0x1a51b19ce03dbe0cb44c1528e34a7edd7771e9af"
                            oldToken1 = token1
                            token1 = "LYNX"
                        
                        # if "BTC" in token0:
                        #     oldToken0 = token0
                        #     oldAddress0 = address0
                        #     token0 = "WBTC"
                        #     address0 = "0x0555e30da8f98308edb960aa94c0db47230d2b9c"
                        
                        # if "BTC" in token1:
                        #     oldToken1 = token1
                        #     oldAddress1 = address1
                        #     token1 = "WBTC"
                        #     address1 = "0x0555e30da8f98308edb960aa94c0db47230d2b9c"
                        
                        if token0_price == "":
                            findToken0 = next((item for item in data if item["token0_name"] == token0), None)
                            if findToken0 and findToken0["token0_price"] != "":
                                token0_price = findToken0["token0_price"]
                                token0_usdvalue = float(amount0) * float(token0_price)
                            else:
                                findToken0 = next((item for item in data if item["token1_name"] == token0), None)
                                if findToken0 and findToken0["token1_price"] != "":
                                    token0_price = findToken0["token1_price"]
                                    token0_usdvalue = float(amount0) * float(token0_price)
                        if token1_price == "":
                            findToken1 = next((item for item in data if item["token0_name"] == token1), None)
                            if findToken1 and findToken1["token0_price"] != "":
                                token1_price = findToken1["token0_price"]
                                token1_usdvalue = float(amount1) * float(token1_price)
                            else:
                                findToken1 = next((item for item in data if item["token1_name"] == token1), None)
                                if findToken1 and findToken1["token1_price"] != "":
                                    token1_price = findToken1["token1_price"]
                                    token1_usdvalue = float(amount1) * float(token1_price)
                        
                        if token0_price == "":
                            findToken0 = next((item for item in accList if item["token0_name"] == token0), None)
                            if findToken0 and findToken0["token0_price"] != "":
                                token0_price = findToken0["token0_price"]
                                token0_usdvalue = float(amount0) * float(token0_price)
                            else:
                                findToken0 = next((item for item in accList if item["token1_name"] == token0), None)
                                if findToken0 and findToken0["token1_price"] != "":
                                    token0_price = findToken0["token1_price"]
                                    token0_usdvalue = float(amount0) * float(token0_price)
                        
                        if token1_price == "":
                            findToken1 = next((item for item in accList if item["token0_name"] == token1), None)
                            if findToken1 and findToken1["token0_price"] != "":
                                token1_price = findToken1["token0_price"]
                                token1_usdvalue = float(amount1) * float(token1_price)
                            else:
                                findToken1 = next((item for item in accList if item["token1_name"] == token1), None)
                                if findToken1 and findToken1["token1_price"] != "":
                                    token1_price = findToken1["token1_price"]
                                    token1_usdvalue = float(amount1) * float(token1_price)
                        
                        if token0_price == "" and token0 != "" and is_address(address0):
                            price = get_price_usd(address0)
                            if price != "":
                                token0_price = price
                                token0_usdvalue = float(amount0) * float(token0_price)
                        
                        if token1_price == "" and token1 != "" and is_address(address1):
                            price = get_price_usd(address1)
                            if price != "":
                                token1_price = price
                                token1_usdvalue = float(amount1) * float(token1_price)
                        
                        if token0_price == "" and token0 != "" and is_address(address0):
                            priceScraper = scrape_token(address0, chain, token0, clean_value, envProd)
                            if priceScraper != "":
                                token0_price = clean_value(priceScraper)
                                token0_usdvalue = float(amount0) * float(token0_price)
                        
                        if token1_price == "" and token1 != "" and is_address(address1):
                            priceScraper = scrape_token(address1, chain, token1, clean_value, envProd)
                            if priceScraper != "":
                                token1_price = clean_value(priceScraper)
                                token1_usdvalue = float(amount1) * float(token1_price)
                        
                        if token0_usdvalue != "" and token1_usdvalue != "":
                            usdvalue = str(token0_usdvalue + token1_usdvalue)
                            
                        
                        if oldToken0 != "":
                            token0 = oldToken0
                            address0 = oldAddress0
                        if oldToken1 != "":
                            token1 = oldToken1
                            address1 = oldAddress1

                        # Build the JSON for this project
                        project_data = {
                            "token0_name": token0,
                            "token0_address": address0,
                            "token0_amount": amount0,
                            "token0_usdvalue": str(token0_usdvalue),
                            "token0_price": token0_price,
                            "token1_name": token1,
                            "token1_address": address1,
                            "token1_amount": amount1,
                            "token1_usdvalue": str(token1_usdvalue),
                            "token1_price": token1_price,
                            "usdvalue": usdvalue,
                            "type_": type_,
                            "chain": chain,
                        }
                        data.append(project_data)
                        print(f"      ✅ DEBUG: Token added - {token0} {'+' + token1 if token1 else ''} | ${usdvalue}")

            except Exception as e:
                print(f"❌ DEBUG: Error processing a project: {type(e).__name__}: {e}")

        # print(f"🏁 DEBUG: Total data extracted: {len(data)} items")
        wallet_items = len([item for item in data if item.get('type_') == 'wallet'])
        project_items = len([item for item in data if item.get('type_') != 'wallet'])
        # print(f"  💼 Wallet items: {wallet_items}")
        # print(f"  🏗️ Project items: {project_items}")

        return data
    except Exception as e:
        print(f"Error getting data from: {owner_address} {type(e).__name__}: {e}")
        return []
    finally:
        driver.quit()

def get_price_usd(token):
    try:
        response = requests.get(
            f"https://api.dexscreener.com/latest/dex/tokens/{token}",
            headers={},
        )
        response.raise_for_status()
        data = response.json()

        if 'pairs' in data and data['pairs'] and isinstance(data['pairs'], list) and len(data['pairs']) > 0:
            first_pair = data['pairs'][0]
            
            if 'priceUsd' in first_pair:
                return first_pair['priceUsd']
            else:
                return ""
        else:
            return ""

    except requests.exceptions.RequestException as e:
        print(f"Error in HTTP request: {e}")
        return ""
    except Exception as e:
        print(f"Error getting price from dexscreener: {e}")
        return ""