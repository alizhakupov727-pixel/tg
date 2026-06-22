import os

API_ID = int(os.getenv("TG_API_ID"))
API_HASH = os.getenv("TG_API_HASH")

SOURCE_CHANNELS = os.getenv(
    "SOURCE_CHANNELS", 
    "itvacancykz,jobkz_1,careerstation_pm,workitkz"
).split(",")

DB_DSN = os.getenv("DB_DSN")
SERVICE_NAME = "tg-parser"