from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    app_name: str = "Amel QC System"
    database_url: str = "mysql+pymysql://root:@localhost:3306/amel_qc"
    storage_path: str = "./storage"
    dataset_path: str = "./storage/dataset"
    inspections_path: str = "./storage/inspections"
    cors_origins: str = "http://localhost:3000"

    class Config:
        env_file = ".env"

settings = Settings()

# Ensure directories exist
os.makedirs(f"{settings.dataset_path}/normal", exist_ok=True)
os.makedirs(f"{settings.dataset_path}/defect", exist_ok=True)
os.makedirs(settings.inspections_path, exist_ok=True)
