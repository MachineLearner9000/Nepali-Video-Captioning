import os
import re
import subprocess
import pandas as pd
import shutil
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "annotations_with_ne_caption.csv"
TEMP_DIR = BASE_DIR / "temp_downloads"
OUTPUT_DIR = BASE_DIR / "dataset_clips_fixed"
COOKIES_FILE = BASE_DIR / "cookies.txt"

# Executables
YTDLP_EXE = str(BASE_DIR / ".venv" / "Scripts" / "yt-dlp.exe")
FFMPEG_EXE = r"D:\ffmpeg\bin\ffmpeg.exe"

def get_video_id(url):
    m = re.search(r'youtu\.be/([^?]+)', url)
    if m:
        return m.group(1)
    m = re.search(r'v=([^&]+)', url)
    return m.group(1) if m else 'unknown'

def main():
    if not CSV_PATH.exists():
        print(f"Error: {CSV_PATH} not found.")
        return

    TEMP_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    df = pd.read_csv(CSV_PATH)
    
    # Add a global index column so we know exactly which clip_XXX this is
    df['global_idx'] = df.index
    print(f"Total annotations loaded: {len(df)}")
    
    df['video_id'] = df['Clip URL'].apply(get_video_id)
    grouped = df.groupby('video_id')
    print(f"Total unique videos to process: {len(grouped)}")

    for vid, group in grouped:
        print(f"\n--- Processing Video ID: {vid} ({len(group)} clips) ---")
        vid_url = f"https://www.youtube.com/watch?v={vid}"
        
        temp_video_path = TEMP_DIR / f"{vid}.mp4"
        
        # 1. Download full video if not exists
        if not temp_video_path.exists():
            print(f"Downloading {vid}...")
            cmd_ytdlp = [
                YTDLP_EXE,
                "-f", "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/mp4",
                "--merge-output-format", "mp4",
                "-o", str(temp_video_path),
            ]
            if COOKIES_FILE.exists():
                cmd_ytdlp.extend(["--cookies", str(COOKIES_FILE)])
            
            cmd_ytdlp.append(vid_url)
            
            try:
                subprocess.run(cmd_ytdlp, check=True, capture_output=False)
            except subprocess.CalledProcessError as e:
                print(f"Failed to download {vid}: {e}")
                continue

        # 2. Extract clips
        for _, row in group.iterrows():
            start_time = row['Start Time']
            end_time = row['End Time']
            duration = end_time - start_time
            
            # Map directly to clip_XXX.mp4
            out_filename = f"clip_{row['global_idx']:03d}.mp4"
            out_filepath = OUTPUT_DIR / out_filename
                
            print(f"  Extracting {out_filename} (Duration: {duration:.2f}s)...")
            
            # Use re-encoding to fix rendering/glitching issues (frame-accurate cuts)
            # -ss before -i seeks fast, -t limits duration. -c:v libx264 re-encodes.
            cmd_ffmpeg = [
                FFMPEG_EXE,
                "-y",  # overwrite
                "-ss", str(start_time),
                "-i", str(temp_video_path),
                "-t", str(duration),
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-c:a", "aac",
                str(out_filepath)
            ]
            
            try:
                subprocess.run(cmd_ffmpeg, check=True, capture_output=True)
            except subprocess.CalledProcessError as e:
                print(f"  Failed to extract {out_filename}: {e.stderr.decode('utf-8', errors='ignore') if e.stderr else str(e)}")
                
        # 3. Clean up full video
        print(f"Finished extracting clips for {vid}. Cleaning up temp video...")
        try:
            if temp_video_path.exists():
                temp_video_path.unlink()
        except Exception as e:
            pass

    print("\nBatch extraction complete! All glitch-free clips are in the 'dataset_clips' folder.")

if __name__ == "__main__":
    main()
