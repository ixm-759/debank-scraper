from models import Stats, scraped_data_collection, ScrapedData, addresses_collection, stats_collection
from bson import ObjectId

async def save_to_mongo(data: list[str], owner_address: str):
    total_value = sum(float(item["usdvalue"]) for item in data)
    stats = Stats(owner_address=owner_address, tokens=data, total_value=str(total_value))

    await stats_collection.insert_one(stats.dict())
    # documents = [{"data": item} for item in data]
    # result = await scraped_data_collection.insert_many(documents)

# Obtener todos los documentos
async def fetch_all_data():
    cursor = scraped_data_collection.find()
    return [ScrapedData(**doc) async for doc in cursor]

# Buscar documento por ID
async def fetch_data_by_id(doc_id: str):
    document = await scraped_data_collection.find_one({"_id": ObjectId(doc_id)})
    return ScrapedData(**document) if document else None
  
async def fetch_addresses():
    cursor = await addresses_collection.find_one()
    return cursor