"""
Movie Searcher - Helper functions for fetching movie data from TMDB API.
TMDB provides comprehensive movie data including title, overview, release date, and more.
"""

import requests
from typing import Optional, Dict, List
import os
from dotenv import load_dotenv
from io import BytesIO
from PIL import Image
import requests


load_dotenv(override=True)

# Movie API configuration
MOVIES_API_KEY = os.getenv("MOVIES_API_KEY")
MOVIES_BASE_URL = os.getenv("MOVIES_BASE_URL")

def _make_request(endpoint: str, params: Dict) -> Optional[Dict]:
    """Make a request to Movies API with error handling."""
    try:
        headers = {
            "Authorization": MOVIES_API_KEY
        }
        response = requests.get(
            f"{MOVIES_BASE_URL}/{endpoint}",
            headers=headers,
            params=params,
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"API request failed: {str(e)}")
        return {"error": f"API request failed: {str(e)}"}
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return {"error": f"Unexpected error: {str(e)}"}

def get_movie_details(move_name: str) -> Dict:
    """Get details of a movie by name."""
    params = {
        "q": move_name
    }
    return _make_request("justwatch", params)

def get_images_from_response(imdb_resp: Dict) -> List[str]:
    """Get images from a response."""
    images = []
    if len(imdb_resp["photo_url"]) !=0:
        images.extend(imdb_resp["photo_url"])
    if len(imdb_resp["backdrops"]) !=0:
        images.extend(imdb_resp["backdrops"])
    return images

def get_movie_details_from_imdb(imdb_resp: Dict) -> Dict:
    """Get details of a movie from IMDB response."""
    return {
        "title": imdb_resp.get("title"),
        "year": imdb_resp.get("year"),
        "runtime": imdb_resp.get("runtime"),
        "jwRating": imdb_resp.get("jwRating"),
        "tomatoMeter": imdb_resp.get("tomatoMeter")
    }


def fetch_and_display_image(url: str) -> Image.Image:
    # Fetch the image from the URL
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # Raises an error for bad status codes (404, 500, etc.)

    # Load the image bytes into Pillow and display it
    image = Image.open(BytesIO(response.content))
    image.show()
    return image