import logging
from pathlib import Path

logger = logging.getLogger(__name__)

PROCESSING_DIR = Path("media/processing")


def download_video(youtube_url: str, video_id: str):
    """
    Download a YouTube video to media/processing/<video_id>.mp4
    Placeholder for yt-dlp integration.
    """
    PROCESSING_DIR.mkdir(parents=True, exist_ok=True)
    try:
        import yt_dlp
        output_path = PROCESSING_DIR / f"{video_id}.mp4"
        base_ydl_opts = {
            "format": "bestvideo[height<=720]+bestaudio/best[height<=720]/best",
            "outtmpl": str(output_path.with_suffix("")),
            "merge_output_format": "mp4",
            "quiet": True,
            "no_warnings": True,
            "retries": 3,
            "js_runtimes": {"node": {}},
            "remote_components": ["ejs:github"],
        }
        
        info = None
        title = ""
        success = False
        last_error = None
        
        cookie_path = Path("cookies.txt")
        if cookie_path.exists():
            base_ydl_opts["cookiefile"] = str(cookie_path)
            browsers_to_try = [None]
        else:
            # Try different browsers to bypass bot detection. Chrome locks the DB if open.
            browsers_to_try = [("chrome",), ("edge",), ("firefox",), ("brave",), None]
        
        for browser in browsers_to_try:
            ydl_opts = base_ydl_opts.copy()
            if browser:
                ydl_opts["cookiesfrombrowser"] = browser
                
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=True)
                    title = info.get("title", "")
                    success = True
                    break  # successfully downloaded
            except Exception as e:
                # If it's the WinError 32 during final rename, it actually succeeded downloading!
                if "WinError 32" in str(e) and ".temp.mp4" in str(e):
                    import time
                    import os
                    logger.warning(f"File locked by another process during yt-dlp post-processing. Retrying rename for {video_id}...")
                    time.sleep(2)
                    temp_file = output_path.with_suffix(".temp.mp4")
                    if temp_file.exists():
                        os.rename(temp_file, output_path)
                        # Fetch title separately
                        with yt_dlp.YoutubeDL({"quiet": True}) as title_ydl:
                            info_dict = title_ydl.extract_info(youtube_url, download=False)
                            title = info_dict.get("title", "")
                        success = True
                        break
                    else:
                        last_error = e
                elif "Permission denied" in str(e) or "database is locked" in str(e):
                    logger.warning(f"Browser {browser} cookies locked. Trying next browser...")
                    last_error = e
                    continue
                elif "Sign in to confirm" in str(e) or "bot" in str(e).lower():
                    logger.warning(f"Bot detection triggered for browser {browser}. Trying next...")
                    last_error = e
                    continue
                else:
                    last_error = e
                    continue
                    
        if not success:
            raise last_error or Exception("Failed to download video")
                
        final = PROCESSING_DIR / f"{video_id}.mp4"
        return final, title
    except Exception as e:
        logger.error(f"Failed to download {youtube_url}: {e}")
        raise


def delete_video(path: Path):
    """Delete a video file if it exists."""
    if path.exists():
        path.unlink()
