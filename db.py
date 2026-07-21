import os
import motor.motor_asyncio
from dotenv import load_dotenv
import certifi

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "resume_builder")

# Pass the tlsCAFile parameter pointing to certifi's secure certificate bundle
client = motor.motor_asyncio.AsyncIOMotorClient(
    MONGO_URI,
    tls=True,
    tlsCAFile=certifi.where()
)
db = client[DB_NAME]

resumes_collection = db["resumes"]
users_collection = db["users"]
