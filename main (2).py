!pip install isodate # Installing the isodate library
import json
import pandas as pd
import os
import datetime
from googleapiclient.discovery import build
import isodate  # To convert ISO 8601 duration to seconds
from dotenv import load_dotenv  # NEW IMPORT
load_dotenv()  # Load variables from .env

API_KEY = os.getenv("YOUTUBE_API_KEY")  # Securely get the API key
SEARCH_QUERY = "Hair oil for hair growth"  # Query to search for videos
MAX_VIDEOS = 50  # Number of videos to fetch
DATA_DIR = "./youtube_data"  # Directory to store raw API responses
CSV_FILE = "./youtube_video_details.csv"  # Final CSV file

# Ensure the data directory exists
os.makedirs(DATA_DIR, exist_ok=True)

def build_service():
    """Build and return the YouTube API service."""
    return build("youtube", "v3", developerKey=API_KEY)

def search_videos(query, max_results=50):
    """
    Searches YouTube for videos based on the query and returns a list of video IDs.
    Also stores the raw response in a JSON file.
    """
    service = build_service()
    video_ids = []

    search_response = service.search().list(
        part="id",
        q=query,
        maxResults=max_results,
        type="video"
    ).execute()

    # Save raw response with timestamp
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_file = os.path.join(DATA_DIR, f"search_response_{timestamp}.json")
    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(search_response, file, indent=4)

    for item in search_response.get("items", []):
        video_ids.append(item["id"]["videoId"])

    return video_ids

def get_video_details(video_ids):
    """
    Fetches detailed information for given video IDs.
    Also stores the raw response in a JSON file.
    """
    service = build_service()
    video_data = []

    # YouTube API allows querying up to 50 video IDs per request
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        response = service.videos().list(
            part="snippet,contentDetails,statistics",
            id=",".join(batch)
        ).execute()

        # Save raw response with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        raw_file = os.path.join(DATA_DIR, f"video_details_{timestamp}.json")
        with open(raw_file, "w", encoding="utf-8") as file:
            json.dump(response, file, indent=4)

        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            content_details = item.get("contentDetails", {})
            statistics = item.get("statistics", {})

            # Convert ISO 8601 duration to seconds
            duration = isodate.parse_duration(content_details.get("duration", "PT0S")).total_seconds()

            video_data.append({
                "fetch_time": timestamp,  # Timestamp of API call
                "title": snippet.get("title", ""),
                "description": snippet.get("description", ""),
                "categoryId": snippet.get("categoryId", ""),
                "defaultLanguage": snippet.get("defaultLanguage", ""),
                "tags": ", ".join(snippet.get("tags", [])) if "tags" in snippet else "",
                "duration": duration,
                "definition": content_details.get("definition", ""),
                "viewCount": statistics.get("viewCount", "0"),
                "likeCount": statistics.get("likeCount", "0"),
                "favoriteCount": statistics.get("favoriteCount", "0"),
                "commentCount": statistics.get("commentCount", "0")
            })

    return video_data

def append_to_csv(df, filename):
    """
    Appends new data to an existing CSV file or creates a new one if it doesn't exist.
    """
    if os.path.exists(filename):
        df.to_csv(filename, mode="a", index=False, header=False)  # Append without header
    else:
        df.to_csv(filename, index=False, header=True)  # Create new CSV with header

if __name__ == "__main__":
    # Step 1: Search for videos
    video_ids = search_videos(SEARCH_QUERY, max_results=MAX_VIDEOS)

    # Step 2: Get video details
    video_data = get_video_details(video_ids)

    # Step 3: Create a Pandas DataFrame
    df = pd.DataFrame(video_data)

    # Step 4: Append new data to CSV
    append_to_csv(df, CSV_FILE)

    # Display sample data
    print(df.head())
    print(f"✅ Video details appended to {CSV_FILE}")