# GitHub Archive Redis Project

## Project Description

For this project, I created a Python command-line application that connects to a Redis database. The program reads repository information from the provided `Sample_Repos.json` GitHub Archive file and stores the information in Redis.

After the data is imported, the user can search the data, view different reports, and perform Create, Read, Update, and Delete operations.

## Current Features

The application currently allows the user to:

- Import repository data from a JSON file into Redis.
- Create a new repository record.
- Read and display one repository.
- Update the watch count of a repository.
- Delete a repository.
- Search for repositories using a keyword.
- Display the repositories with the highest watch counts.
- Display statistics about the imported repositories.
- Display the owners or organizations with the most repositories.

## Redis Data Structures

I used the following Redis data structures in the application:

- **Hashes** store the repository name and watch count.
- **Sets** store unique repository names for searching.
- **Sorted sets** rank repositories by their watch counts.

## Requirements

The following programs and tools are needed to run the project:

- Python 3
- Docker Desktop
- Redis
- The Python `redis` package
- Visual Studio Code or another Python editor

## How to Set Up the Project

### 1. Start Docker Desktop

Open Docker Desktop and wait until the Docker engine is running.

### 2. Install the Python dependency

Open a terminal in the project folder and run:

```powershell
py -m pip install -r requirements.txt