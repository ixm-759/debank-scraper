import asyncio
import datetime
import os
import random
import sys
import argparse

from dotenv import load_dotenv
from scraper import scrape_data
# from scraperToken import scrape_token
load_dotenv(override=True)

ENV = os.getenv("ENV", "prod")

async def main():
    parser = argparse.ArgumentParser(description='Debank Scraper - Extract tokens data from DeBankcom')
    parser.add_argument('--test', '-t', type=str, help='Test mode: specify an address to test without using database')
    parser.add_argument('--no-save', '-n', action='store_true', help='No save in database (only show results)')
    
    args = parser.parse_args()
    
    envProd = ENV == 'prod'
    accList = []
    
    if args.test:
        test_address = args.test
        print(f"🧪 TEST MODE - Testing with address: {test_address}")
        print(f"Start of testing at {datetime.datetime.now()}")
        
        scraped_data = scrape_data(test_address, accList, envProd)
        print(f"✅ Data extracted: {len(scraped_data)}")
        
        if scraped_data:
            total_value = sum(float(item["usdvalue"]) for item in scraped_data)
            print(f"💰 Total value found: ${total_value:.2f}")
            print("\n📊 Summary of found tokens:")
            print("-" * 80)
            
            for i, item in enumerate(scraped_data, 1):
                token0 = item.get("token0_name", "")
                token1 = item.get("token1_name", "")
                type_ = item.get("type_", "")
                chain = item.get("chain", "")
                usd_value = item.get("usdvalue", "0")
                
                if token1:
                    print(f"{i:2d}. {token0} + {token1} | {type_} | {chain} | ${usd_value}")
                else:
                    print(f"{i:2d}. {token0} | {type_} | {chain} | ${usd_value}")
            
            if not args.no_save:
                try:
                    from database import save_to_mongo
                    await save_to_mongo(scraped_data, test_address)
                    print(f"💾 Data saved in MongoDB")
                except Exception as e:
                    print(f"❌ Error saving in MongoDB: {e}")
                    print(f"💡 Use --no-save to avoid saving in database")
            else:
                print(f"⏭️  Data NOT saved (mode --no-save)")
        else:
            print("❌ No data found for this address")
            
        print(f"End of testing at {datetime.datetime.now()}")
        return
    
    try:
        from database import fetch_addresses, save_to_mongo
        addresses_cursor = await fetch_addresses()
        print("Addresses recovered", len(addresses_cursor['addresses']))
        print(f"Start of process in {envProd} of scraping and saving in MongoDB at {datetime.datetime.now()}")
        
        for owner_address in addresses_cursor['addresses']:
            scraped_data = scrape_data(owner_address, accList, envProd)
            accList.extend(scraped_data)
            print("Data extracted", len(scraped_data))
            if scraped_data:
                await save_to_mongo(scraped_data, owner_address)
            else:
                print("No saved in mongo")
            numero_random = random.randint(10, 25)
            await asyncio.sleep(numero_random)
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        print(f"💡 Make sure the variables MONGO_URI and DATABASE_NAME are configured")
        print(f"💡 Or use the test mode: python main.py --test ADDRESS --no-save")
    
    print("End of process of scraping and saving in MongoDB at {datetime.datetime.now()}")

if __name__ == "__main__":
    asyncio.run(main())