from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient
import os

MONGO_URI = os.getenv("MONGO_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")
client = AsyncIOMotorClient(MONGO_URI)
database = client[DATABASE_NAME]
scraped_data_collection = database["scrapedData"]
stats_collection = database["stats"]
addresses_collection = database["addresses"]

class ScrapedData(BaseModel):
    id: str = Field(..., alias="_id")
    data: str

class Addresses(BaseModel):
    addresses: List[str]
    blacklist: Optional[List[str]] = None

class Tokens(BaseModel):
        token0_name: str
        token0_address: str = Field(alias='token0_address', default_factory=str.lower)
        token0_amount: str
        token0_usdvalue: str
        token0_price: str
        token1_name: str
        token1_address: str = Field(alias='token1_address', default_factory=str.lower)
        token1_amount: str
        token1_usdvalue: str
        token1_price: str
        usdvalue: str
        type_: str
        chain: str

class Stats(BaseModel):
    owner_address: str
    tokens: List[Tokens]
    total_value: str
    created_at: Optional[datetime] = Field(default_factory=datetime.now)
