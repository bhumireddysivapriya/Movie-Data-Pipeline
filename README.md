# Movie-Data-Pipeline
Movie Data ETL Pipeline (MovieLens + OMDb)
Project Overview
This project implements an ETL (Extract, Transform, Load) pipeline that integrates movie metadata
from the MovieLens dataset with additional details fetched from the OMDb API. The processed data
is stored in a SQLite database for structured querying and analysis.
Architecture & Data Flow
MovieLens CSV ® ETL Script ® OMDb API ® SQLite Database
**Prerequisites**
- Python 3.9+
- VS Code
- OMDb API Key
**Setup Instructions**
1. Clone the repository
2. Create and activate a virtual environment
3. Install dependencies
4. Add OMDb API key to .env file
**How to Run**
Run the ETL pipeline using:
python etl.py
Run queries using:
python run_queries.py
Database
SQLite database file: movies.db
Design Choices
- SQLite for lightweight storage
- Idempotent ETL design
- Modular structure
  

