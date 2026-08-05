"""
GitHub Redis Project

This command-line program reads repository data from Sample_Repos.json,
stores it in Redis, and lets the user perform CRUD operations and view
several reports about the data.
"""

import json
import os
from collections import Counter
from pathlib import Path
from typing import Optional

import redis
from redis import Redis
from redis.exceptions import RedisError


# Redis connection settings can be changed with environment variables.
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# All keys use a prefix so the project does not affect unrelated Redis data.
KEY_PREFIX = "github_project"
REPO_KEY_PREFIX = f"{KEY_PREFIX}:repo:"
REPO_NAMES_KEY = f"{KEY_PREFIX}:repo_names"
WATCH_RANK_KEY = f"{KEY_PREFIX}:watch_rank"

DATA_FILE = Path(__file__).with_name("Sample_Repos.json")


def connect_to_redis() -> Redis:
    """Connect to Redis and verify that the server is running."""
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=True,
    )
    client.ping()
    return client


def repo_key(repo_name: str) -> str:
    """Return the Redis hash key for a repository."""
    return f"{REPO_KEY_PREFIX}{repo_name}"


def get_positive_integer(prompt: str, allow_zero: bool = False) -> Optional[int]:
    """Read an integer from the user and return None when the entry is invalid."""
    try:
        value = int(input(prompt).strip())
        minimum = 0 if allow_zero else 1
        if value < minimum:
            print(f"Please enter a number that is {minimum} or greater.")
            return None
        return value
    except ValueError:
        print("Please enter a valid whole number.")
        return None


def clear_project_data(client: Redis) -> None:
    """Delete only the Redis keys created by this project."""
    print("Clearing old project data...")
    pipe = client.pipeline(transaction=False)
    queued = 0

    for key in client.scan_iter(match=f"{REPO_KEY_PREFIX}*"):
        pipe.delete(key)
        queued += 1
        if queued >= 1000:
            pipe.execute()
            pipe = client.pipeline(transaction=False)
            queued = 0

    if queued:
        pipe.execute()

    client.delete(REPO_NAMES_KEY, WATCH_RANK_KEY)
    print("Old project data was cleared.")


def choose_import_limit() -> Optional[int]:
    """Ask how many JSON records to load. None means load all records."""
    print("\nImport size:")
    print("- Press Enter for a quick 10,000-record import")
    print("- Type ALL to import the complete file")
    print("- Or enter a different record count")

    choice = input("Records to import: ").strip()
    if not choice:
        return 10_000
    if choice.lower() == "all":
        return None

    try:
        value = int(choice)
        if value < 1:
            raise ValueError
        return value
    except ValueError:
        print("Invalid choice. The quick 10,000-record import will be used.")
        return 10_000


def import_json_data(client: Redis) -> None:
    """Read JSON Lines data and store repository information in Redis."""
    if not DATA_FILE.exists():
        print(f"Dataset not found: {DATA_FILE}")
        return

    clear_choice = input("Clear existing project data before importing? (Y/n): ").strip().lower()
    if clear_choice in ("", "y", "yes"):
        clear_project_data(client)

    limit = choose_import_limit()
    processed = 0
    skipped = 0
    batch_size = 1000
    pipe = client.pipeline(transaction=False)

    print("\nImporting repository data...")

    try:
        with DATA_FILE.open("r", encoding="utf-8") as data_file:
            for line_number, line in enumerate(data_file, start=1):
                if limit is not None and processed >= limit:
                    break

                line = line.strip()
                if not line:
                    continue

                try:
                    record = json.loads(line)
                    repo_name = str(record["repo_name"]).strip()
                    watch_count = int(record["watch_count"])

                    if not repo_name or watch_count < 0:
                        raise ValueError("Invalid repository data")

                    pipe.hset(
                        repo_key(repo_name),
                        mapping={
                            "repo_name": repo_name,
                            "watch_count": watch_count,
                        },
                    )
                    pipe.sadd(REPO_NAMES_KEY, repo_name)
                    pipe.zadd(WATCH_RANK_KEY, {repo_name: watch_count})
                    processed += 1

                    if processed % batch_size == 0:
                        pipe.execute()
                        pipe = client.pipeline(transaction=False)

                    if processed % 25_000 == 0:
                        print(f"  {processed:,} records processed...")

                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    skipped += 1
                    print(f"Skipped invalid record on line {line_number}.")

        pipe.execute()
        unique_repos = client.zcard(WATCH_RANK_KEY)
        print("\nImport complete.")
        print(f"Records processed: {processed:,}")
        print(f"Unique repositories stored: {unique_repos:,}")
        print(f"Invalid records skipped: {skipped:,}")

    except OSError as error:
        print(f"The data file could not be read: {error}")
    except RedisError as error:
        print(f"Redis error during import: {error}")


def create_repository(client: Redis) -> None:
    """Create a new repository record in Redis."""
    repo_name = input("Repository name (owner/repository): ").strip()
    if not repo_name:
        print("Repository name cannot be blank.")
        return

    if client.exists(repo_key(repo_name)):
        print("That repository already exists. Use Update instead.")
        return

    watch_count = get_positive_integer("Watch count: ", allow_zero=True)
    if watch_count is None:
        return

    pipe = client.pipeline(transaction=True)
    pipe.hset(
        repo_key(repo_name),
        mapping={"repo_name": repo_name, "watch_count": watch_count},
    )
    pipe.sadd(REPO_NAMES_KEY, repo_name)
    pipe.zadd(WATCH_RANK_KEY, {repo_name: watch_count})
    pipe.execute()
    print("Repository created successfully.")


def read_repository(client: Redis) -> None:
    """Read and display one repository record."""
    repo_name = input("Enter the exact repository name: ").strip()
    repository = client.hgetall(repo_key(repo_name))

    if not repository:
        print("Repository not found. Try the keyword search option.")
        return

    print("\nRepository Information")
    print("----------------------")
    print(f"Name: {repository['repo_name']}")
    print(f"Watch count: {int(repository['watch_count']):,}")


def update_repository(client: Redis) -> None:
    """Update the watch count for an existing repository."""
    repo_name = input("Repository name to update: ").strip()
    key = repo_key(repo_name)

    if not client.exists(key):
        print("Repository not found.")
        return

    current_count = int(client.hget(key, "watch_count") or 0)
    print(f"Current watch count: {current_count:,}")
    new_count = get_positive_integer("New watch count: ", allow_zero=True)
    if new_count is None:
        return

    pipe = client.pipeline(transaction=True)
    pipe.hset(key, "watch_count", new_count)
    pipe.zadd(WATCH_RANK_KEY, {repo_name: new_count})
    pipe.execute()
    print("Repository updated successfully.")


def delete_repository(client: Redis) -> None:
    """Delete a repository record from Redis."""
    repo_name = input("Repository name to delete: ").strip()
    key = repo_key(repo_name)

    if not client.exists(key):
        print("Repository not found.")
        return

    confirmation = input(f"Delete {repo_name}? (y/N): ").strip().lower()
    if confirmation not in ("y", "yes"):
        print("Delete canceled.")
        return

    pipe = client.pipeline(transaction=True)
    pipe.delete(key)
    pipe.srem(REPO_NAMES_KEY, repo_name)
    pipe.zrem(WATCH_RANK_KEY, repo_name)
    pipe.execute()
    print("Repository deleted successfully.")


def search_repositories(client: Redis) -> None:
    """Search repository names for a keyword."""
    keyword = input("Keyword to search for: ").strip().lower()
    if not keyword:
        print("Search keyword cannot be blank.")
        return

    matches = []
    for name in client.sscan_iter(REPO_NAMES_KEY, count=1000):
        if keyword in name.lower():
            score = client.zscore(WATCH_RANK_KEY, name) or 0
            matches.append((name, int(score)))

    matches.sort(key=lambda item: item[1], reverse=True)

    if not matches:
        print("No matching repositories were found.")
        return

    print(f"\nFound {len(matches):,} matching repositories.")
    print("Showing up to 20 results:")
    print("-" * 72)
    for number, (name, count) in enumerate(matches[:20], start=1):
        print(f"{number:>2}. {name:<55} {count:>10,}")


def show_top_repositories(client: Redis) -> None:
    """Display the repositories with the highest watch counts."""
    amount = get_positive_integer("How many top repositories should be shown? (example: 10): ")
    if amount is None:
        return

    results = client.zrevrange(WATCH_RANK_KEY, 0, amount - 1, withscores=True)
    if not results:
        print("No repository data is stored. Import the dataset first.")
        return

    print(f"\nTop {len(results)} Repositories by Watch Count")
    print("-" * 76)
    for number, (name, score) in enumerate(results, start=1):
        print(f"{number:>2}. {name:<58} {int(score):>10,}")


def show_repository_statistics(client: Redis) -> None:
    """Calculate and display summary statistics from the Redis sorted set."""
    total_repositories = client.zcard(WATCH_RANK_KEY)
    if total_repositories == 0:
        print("No repository data is stored. Import the dataset first.")
        return

    total_watches = 0
    for _, score in client.zscan_iter(WATCH_RANK_KEY, count=2000):
        total_watches += int(score)

    highest = client.zrevrange(WATCH_RANK_KEY, 0, 0, withscores=True)[0]
    lowest = client.zrange(WATCH_RANK_KEY, 0, 0, withscores=True)[0]
    average = total_watches / total_repositories

    print("\nRepository Statistics")
    print("---------------------")
    print(f"Repositories stored: {total_repositories:,}")
    print(f"Combined watch count: {total_watches:,}")
    print(f"Average watch count: {average:,.2f}")
    print(f"Highest: {highest[0]} ({int(highest[1]):,})")
    print(f"Lowest: {lowest[0]} ({int(lowest[1]):,})")


def show_top_owners(client: Redis) -> None:
    """Display owners or organizations with the most stored repositories."""
    owner_counts: Counter[str] = Counter()

    for repo_name in client.sscan_iter(REPO_NAMES_KEY, count=1000):
        owner = repo_name.split("/", 1)[0]
        owner_counts[owner] += 1

    if not owner_counts:
        print("No repository data is stored. Import the dataset first.")
        return

    print("\nTop Repository Owners/Organizations")
    print("----------------------------------")
    for number, (owner, count) in enumerate(owner_counts.most_common(10), start=1):
        print(f"{number:>2}. {owner:<45} {count:>8,} repositories")


def display_menu() -> None:
    """Display the main application menu."""
    print("\n" + "=" * 58)
    print("GITHUB ARCHIVE REDIS APPLICATION")
    print("=" * 58)
    print("1. Import repository data from JSON")
    print("2. Read one repository")
    print("3. Search repositories by keyword")
    print("4. Display top repositories")
    print("5. Display repository statistics")
    print("6. Display top owners/organizations")
    print("7. Create a repository")
    print("8. Update a repository")
    print("9. Delete a repository")
    print("10. Exit")


def main() -> None:
    """Run the program until the user chooses Exit."""
    print("Connecting to Redis...")
    try:
        client = connect_to_redis()
        print(f"Connected to Redis at {REDIS_HOST}:{REDIS_PORT}.")
    except RedisError:
        print("\nCould not connect to Redis.")
        print("Start the Redis server and then run the program again.")
        print("Docker command:")
        print("docker run -d --name github-redis -p 6379:6379 redis")
        return

    actions = {
        "1": import_json_data,
        "2": read_repository,
        "3": search_repositories,
        "4": show_top_repositories,
        "5": show_repository_statistics,
        "6": show_top_owners,
        "7": create_repository,
        "8": update_repository,
        "9": delete_repository,
    }

    try:
        while True:
            display_menu()
            choice = input("Choose an option: ").strip()

            if choice == "10":
                print("Goodbye!")
                break

            action = actions.get(choice)
            if action:
                try:
                    action(client)
                except RedisError as error:
                    print(f"Redis operation failed: {error}")
            else:
                print("Please choose a menu option from 1 through 10.")

    except KeyboardInterrupt:
        print("\nProgram closed by user.")
    finally:
        client.close()


if __name__ == "__main__":
    main()
