"""Download all needed videos locally to avoid YouTube 429 rate limiting."""
import os, sys, subprocess, time
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'apps.config.settings')
sys.path.insert(0, r'D:\video_system')
import django; django.setup()

from apps.annotations.models import AnnotationTask

YTDLP_EXE = r"D:\video_system\.venv\Scripts\yt-dlp.exe"
COOKIES_FILE = r"D:\video_system\cookies.txt"
OUTPUT_DIR = r"D:\video_system\local_videos"

# Get all unique video URLs for pending clips
pending = AnnotationTask.objects.filter(status='pending')
urls = set()
for t in pending:
    urls.add((t.clip.source_video.youtube_url, t.clip.source_video.youtube_id))

print(f"Need to download {len(urls)} unique videos")

for url, vid_id in sorted(urls):
    output_path = os.path.join(OUTPUT_DIR, f"{vid_id}.mp4")
    if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
        print(f"[SKIP] {vid_id} already downloaded ({os.path.getsize(output_path)} bytes)")
        continue
    
    print(f"[DOWNLOADING] {vid_id} from {url}...")
    cmd = [
        YTDLP_EXE,
        "-f", "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/mp4",
        "-o", output_path,
        "--no-warnings",
    ]
    if os.path.exists(COOKIES_FILE):
        cmd += ["--cookies", COOKIES_FILE]
    cmd.append(url)
    
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if res.returncode == 0:
            size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            print(f"  [OK] Downloaded {size} bytes")
        else:
            print(f"  [FAIL] {res.stderr[:200]}")
    except Exception as e:
        print(f"  [ERROR] {e}")
    
    time.sleep(2)  # Be gentle with YouTube

print("\nDone!")
