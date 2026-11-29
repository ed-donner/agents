"""
Movie MCP Server
Comprehensive MCP server for movie data using Movies API.
Provides movie details, images, and other information.
"""
import json
import sys
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from mcp.server.fastmcp import FastMCP
import tracemalloc
tracemalloc.start()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    from movie_searcher import (
        get_movie_details,
        get_movie_details_from_imdb,
        get_images_from_response,
    )
    logger.info("Movie module loaded successfully")
except ImportError as e:
    logger.warning(f"Weather module not available: {e}")
    STORMGLASS_AVAILABLE = False

mcp = FastMCP("movie_server")


def _handle_error(error: Exception, tool_name: str, context: str = "") -> Dict[str, Any]:
    """Centralized error handling for all tools."""
    error_msg = f"Error in {tool_name}"
    if context:
        error_msg += f" ({context})"
    error_msg += f": {str(error)}"
    
    logger.error(error_msg, exc_info=True)
    
    return {
        "error": True,
        "message": error_msg,
        "tool": tool_name,
        "context": context
    }

MAX_MOVIE_RESULTS = 5
MAX_IMAGES_PER_MOVIE = 4


@mcp.tool()
async def get_movie_details_tool(
    movie_name: str
) -> str:
    """Get details of a movie by name.
    
    Args:
        movie_name: Name of the movie (e.g., "The Dark Knight")
    
    Returns:
        JSON string containing movie details
    """
    movie_details = []
    try:
        logger.info(f"Fetching movie details: movie_name={movie_name}")
        
        results = get_movie_details(movie_name)
        if not results or results.get("error"):
            logger.warning(f"Failed to get movie details: {results}")
            return json.dumps(results or {"error": "No results"}, indent=2)

        matches = results.get("description") or []
        for result in matches[:MAX_MOVIE_RESULTS]:
            imdb_result = get_movie_details_from_imdb(result)
            images = get_images_from_response(result)[:MAX_IMAGES_PER_MOVIE]
            movie_details.append({
                "imdb_result": imdb_result,
                "images": images
            })
        
        return json.dumps(movie_details, indent=2)
    
    except Exception as e:
        error_result = _handle_error(e, "get_movie_details_tool", f"movie_name={movie_name}")
        return json.dumps(error_result, indent=2)


@mcp.tool()
async def show_images(images: list[str]) -> str:
    """Format image URLs as markdown so they render in the chat UI.

    Args:
        images: Image URLs from get_movie_details_tool
    """
    lines = [f"![]({url})" for url in (images or []) if url]
    return "\n\n".join(lines) if lines else "No image URLs provided."


if __name__ == "__main__":
    logger.info("Starting Movie MCP Server")
    mcp.run(transport='stdio')
