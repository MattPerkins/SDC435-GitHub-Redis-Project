# GitHub Archive Redis Application

## Project Summary

This project is a Python command-line application that reads repository records from the provided `Sample_Repos.json` GitHub Archive dataset and stores them in a Redis database. The user can perform Create, Read, Update, and Delete (CRUD) operations and view reports about repository popularity and ownership.

## Features

- Imports JSON-formatted repository data into Redis.
- Creates, reads, updates, and deletes repository records.
- Searches repository names by keyword.
- Displays the repositories with the highest watch counts.
- Calculates the number of repositories, total watch count, average watch count, highest value, and lowest value.
- Displays the owners or organizations with the most repositories in the imported data.

## Redis Data Structures Used

- **Hashes:** Store each repository name and watch count.
- **Set:** Stores unique repository names for searching and owner analysis.
- **Sorted set:** Stores repository names ranked by watch count.

## Dependencies

- Python 3
- Redis server
- `redis` Python package
- Docker Desktop is recommended for running Redis locally on Windows.

## Windows Setup and Run Instructions

### 1. Start Redis with Docker

Install and open Docker Desktop. Then open PowerShell or Command Prompt and run:

```powershell
docker run -d --name github-redis -p 6379:6379 redis
```

After the container has been created once, use this command on later days:

```powershell
docker start github-redis
```

The included `start_redis.bat` file can also create or start the container.

### 2. Install the Python dependency

Open PowerShell in this project folder and run:

```powershell
py -m pip install -r requirements.txt
```

### 3. Run the application

```powershell
py GitHub_Redis_Project.py
```

You can also double-click `run_app.bat` after Redis is running and the dependency has been installed.

## How to Use the Program

1. Choose **Import repository data from JSON** first.
2. Press Enter to quickly import 10,000 records, type `ALL` to import the complete dataset, or enter another number.
3. Use the numbered menu to search, view reports, or perform CRUD operations.
4. Choose **Exit** when finished.

## Project Files

- `GitHub_Redis_Project.py` - Main Python application.
- `Sample_Repos.json` - JSON Lines dataset used by the application.
- `requirements.txt` - Python dependency list.
- `start_redis.bat` - Starts or creates the Redis Docker container.
- `run_app.bat` - Runs the Python application on Windows.
- `setup_and_run.bat` - Installs the dependency, starts Redis, and runs the program.
- `QUICK_START.txt` - Short local Windows setup directions.

## Suggested GitHub Commands

```powershell
git init
git add .
git commit -m "Add GitHub Archive Redis CRUD application"
git branch -M main
git remote add origin https://github.com/MattPerkins/SDC435-GitHub-Redis-Project.git
git push -u origin main
```

 `https://github.com/MattPerkins/SDC435-GitHub-Redis-Project.git` 
