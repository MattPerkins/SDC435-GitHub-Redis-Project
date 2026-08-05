@echo off
title Start Redis Docker Container
docker start github-redis >nul 2>&1
if errorlevel 1 (
    echo Creating a new Redis container...
    docker run -d --name github-redis -p 6379:6379 redis
) else (
    echo Redis container started.
)
pause
