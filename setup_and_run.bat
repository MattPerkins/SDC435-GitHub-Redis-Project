@echo off
title GitHub Redis Project Setup

echo Installing the Python Redis package...
py -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Python setup failed. Make sure Python is installed and the "py" command works.
    pause
    exit /b 1
)

echo.
echo Starting Redis in Docker...
docker start github-redis >nul 2>&1
if errorlevel 1 (
    docker run -d --name github-redis -p 6379:6379 redis
    if errorlevel 1 (
        echo.
        echo Redis could not start. Install and open Docker Desktop, then try again.
        pause
        exit /b 1
    )
)

echo.
echo Starting the application...
py GitHub_Redis_Project.py
pause
