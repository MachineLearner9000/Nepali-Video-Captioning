import base64
import io
import json
import logging
import os
import random
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path
from PIL import Image

# Absolute paths to executables so subprocesses can find them
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent.parent
YTDLP_EXE = str(BASE_DIR / ".venv" / "Scripts" / "yt-dlp.exe")
FFMPEG_EXE = r"D:\ffmpeg\bin\ffmpeg.exe"
COOKIES_FILE = str(BASE_DIR / "cookies.txt")

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import connection

from apps.annotations.models import LabelOption
from apps.annotations.services.assignment import (
    get_or_create_task_for_user,
    submit_annotation,
    flag_task,
)

from groq import Groq
from openai import OpenAI

logger = logging.getLogger(__name__)

# Default model, can be overridden by env variable
DEFAULT_MODEL = "qwen/qwen3.6-27b"


class Command(BaseCommand):
    help = "Runs the autonomous AI annotation agent using Groq API."

    def add_arguments(self, parser):
        parser.add_argument(
            "--bot-name",
            type=str,
            default="ai_agent_bot_1",
            help="Unique username for this bot instance",
        )

    def extract_keyframes_from_stream(
        self, youtube_url: str, start_time: float, end_time: float
    ) -> list[Image.Image]:
        try:
            cmd_ytdlp = [
                YTDLP_EXE,
                "-g",
                "-f",
                "bestvideo[ext=mp4][height<=720]/mp4",
            ]
            if Path(COOKIES_FILE).exists():
                cmd_ytdlp += ["--cookies", COOKIES_FILE]
            cmd_ytdlp.append(youtube_url)
            res_ytdlp = subprocess.run(
                cmd_ytdlp, capture_output=True, text=True, check=True
            )
            stream_url = res_ytdlp.stdout.strip().split("\n")[0]

            duration = end_time - start_time
            timestamps = [
                start_time + (duration / 2.0),
            ]

            images = []
            for ts in timestamps:
                cmd_ffmpeg = [
                    FFMPEG_EXE,
                    "-ss",
                    str(ts),
                    "-i",
                    stream_url,
                    "-vframes",
                    "1",
                    "-f",
                    "image2pipe",
                    "-vcodec",
                    "mjpeg",
                    "pipe:1",
                ]
                res_ffmpeg = subprocess.run(
                    cmd_ffmpeg, capture_output=True, check=True
                )
                img = Image.open(io.BytesIO(res_ffmpeg.stdout))
                images.append(img)

            return images
        except Exception as e:
            self.stderr.write(
                f"Keyframe extraction failed for {youtube_url}: {e}"
            )
            return []

    def image_to_base64(self, img: Image.Image) -> str:
        """Convert a PIL Image to a base64-encoded JPEG string."""
        buffer = io.BytesIO()
        img.convert("RGB").save(buffer, format="JPEG", quality=80)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    def get_system_prompt(self) -> str:
        prompt = f"""You are an expert Nepali video annotator. Analyze the provided video frames and assign highly descriptive labels for 3 distinct slots.
CRITICAL: You MUST write your annotations in Romanized Nepali (Nepali language written using the English alphabet). Do NOT use Devanagari script.

Strict Rules:
1. Slot 1 (background_object): Describe the environment, setting, and background objects in detail. (e.g., "Hariyo ghaans ra rukh biruwa bhayeko pahadi prasthabhumi")
2. Slot 2 (subject): Describe the primary subject (person, animal, vehicle) in detail including their clothing or appearance. (e.g., "Dhaka topi ra seto daura suruwal lagayeko purush")
3. Slot 3 (action): Describe the primary action being performed in detail. (e.g., "Purushle hat phailayera nachdai ra gaudai gareko")

You MUST respond ONLY with a valid JSON object in this exact format, no other text:
{{"background_object": "<Detailed Romanized Nepali description>", "subject": "<Detailed Romanized Nepali description>", "action": "<Detailed Romanized Nepali description>"}}

/no_think
"""
        return prompt

    def handle(self, *args, **options):
        bot_name = options["bot_name"]

        # Enforce WAL mode on SQLite for high-throughput concurrent writes
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA journal_mode=WAL;")

        agent_user, _ = User.objects.get_or_create(
            username=bot_name,
            defaults={"email": f"{bot_name}@agent.local", "is_staff": False},
        )

        # Setup API clients
        openrouter_key = os.environ.get("OPENROUTER_API_KEY")
        bytez_key = os.environ.get("BYTEZ_API_KEY")
        groq_key = os.environ.get("GROQ_API_KEY")
        model = os.environ.get("MODEL_ID", DEFAULT_MODEL)

        if bytez_key:
            client = OpenAI(
                base_url="https://api.bytez.com/models/v2/openai/v1",
                api_key=bytez_key,
            )
            provider = "Bytez"
        elif openrouter_key:
            client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=openrouter_key,
            )
            provider = "OpenRouter"
        elif groq_key:
            client = Groq(api_key=groq_key)
            provider = "Groq"
        else:
            self.stderr.write(
                self.style.ERROR("Either BYTEZ_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY must be set!")
            )
            return

        system_prompt = self.get_system_prompt()

        self.stdout.write(
            self.style.SUCCESS(f"AI Agent [{bot_name}] initialized ({provider}/{model}). Starting loop...")
        )
        processed = 0

        while True:
            task = get_or_create_task_for_user(agent_user)
            if not task:
                self.stdout.write(
                    self.style.SUCCESS("No more clips available for annotation. Finished!")
                )
                break

            clip = task.clip
            source_video = clip.source_video
            self.stdout.write(
                f"[{bot_name} - {processed+1}] Processing Clip {clip.scene_index} ({clip.start_time}s - {clip.end_time}s)"
            )

            images = self.extract_keyframes_from_stream(
                source_video.youtube_url, clip.start_time, clip.end_time
            )
            if not images:
                self.stdout.write(
                    self.style.WARNING(f"Extraction failed. Flagging task {task.id}...")
                )
                flag_task(
                    task, reason="bad_quality", note="Keyframe extraction failed."
                )
                continue

            # Build the multimodal message content for Groq (OpenAI-compatible format)
            user_content = []
            for img in images:
                b64 = self.image_to_base64(img)
                user_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{b64}",
                    },
                })
            user_content.append({
                "type": "text",
                "text": "Analyze these video frames and provide the Nepali annotation JSON.",
            })

            success = False
            retries = 0

            while not success and retries < 10:
                try:
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_content},
                        ],
                        temperature=0.2,
                        max_tokens=2048,
                    )

                    raw_text = response.choices[0].message.content.strip()
                    # Strip <think>...</think> tags if present
                    cleaned = re.sub(r'<think>.*?</think>', '', raw_text, flags=re.DOTALL).strip()
                    # Strip markdown code fences if present
                    cleaned = re.sub(r'```(?:json)?\s*', '', cleaned).strip()
                    # Extract JSON object from the response
                    json_match = re.search(r'\{[^}]+\}', cleaned)
                    if not json_match:
                        raise ValueError(f"No JSON found in response: {cleaned[:100]}")
                    data = json.loads(json_match.group())
                    bg_obj = data.get("background_object", "").strip()
                    subject = data.get("subject", "").strip()
                    action = data.get("action", "").strip()

                    if bg_obj and subject and action:
                        submit_annotation(
                            task=task,
                            background_object=bg_obj,
                            subject=subject,
                            action=action,
                            note=f"Auto-annotated by {bot_name} ({provider} {model})",
                        )
                        processed += 1
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"Saved annotation for task {task.id}"
                            )
                        )
                        success = True
                    else:
                        raise ValueError("Model output missing required slots.")

                except Exception as e:
                    retries += 1
                    with open(r"d:\video_system\agent_error_trace.log", "a") as f:
                        f.write(f"Attempt {retries} failed:\n")
                        traceback.print_exc(file=f)
                    
                    self.stdout.write(
                        self.style.WARNING(f"Attempt {retries} failed: {e}")
                    )
                    if "429" in str(e) or "rate" in str(e).lower():
                        time.sleep((2**retries) * 5)
                    else:
                        time.sleep(2)

            if not success:
                flag_task(
                    task,
                    reason="bad_quality",
                    note="AI inference failed after max retries.",
                )

            # Sleep 36 seconds to respect Groq's 8000 Tokens Per Minute limit
            # (Each request uses ~4700 tokens, so 60 * 4700/8000 = ~35.25s)
            time.sleep(36.0 + random.uniform(0.1, 1.0))

        self.stdout.write(
            self.style.SUCCESS(
                f"Completed! Total clips annotated by {bot_name}: {processed}"
            )
        )
