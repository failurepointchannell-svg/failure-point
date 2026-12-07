# Failure Point

This repository builds the videos for the Failure Point channel. Every run takes one episode and turns it into a long video (16:9) and 2 Shorts (9:16). The long video goes to YouTube, the Shorts to YouTube Shorts and Instagram Reels.

## How it works

1. `episodes/*.json` is the episode queue. Each file holds the script, visuals, Shorts, title and sources. The status `ready` means it is waiting to be built.
2. `.github/workflows/daily.yml` picks the oldest `ready` episode. It generates the voice, graphics, captions and music, then saves the result as an artifact.
3. When publishing is turned on, `pipeline/publish.py` sends the videos through [Upload-Post](https://docs.upload-post.com/api/upload-video/) and marks the episode as uploaded.

| File | What it does |
| --- | --- |
| `pipeline/build.py` | Builds the video, Shorts, thumbnail and `manifest.json` |
| `pipeline/render.py` | Graphic templates (titles, timers, diagrams...) |
| `pipeline/tts.py` | Voice: ElevenLabs when a key is set, otherwise the free offline Kokoro voice |
| `pipeline/brand.py` | Logo, banner, watermark, end screen (`assets/`) |
| `pipeline/publish.py` | Upload to YouTube and Instagram via Upload-Post |
| `pipeline/episodes.py` | Picks the next episode and marks it as published |

## Settings (Settings → Secrets and variables → Actions)

Secrets (passwords, nobody else can see them):

| Name | Value |
| --- | --- |
| `ELEVENLABS_API_KEY` | API key from ElevenLabs (optional; without it the free voice is used) |
| `UPLOAD_POST_API_KEY` | API key from Upload-Post |

Variables:

| Name | Value |
| --- | --- |
| `ELEVENLABS_VOICE_ID` | ID of the chosen voice in ElevenLabs |
| `UPLOAD_POST_USER` | Profile name in Upload-Post |
| `PUBLISH_MODE` | `private` (default: YouTube private, Instagram skipped) or `public` |
| `PUBLISH_ENABLED` | `true` = runs every day at 5:00. Without it, it only runs manually |

## Manual run

Actions → Daily episode → Run workflow. With "publish" unticked it only builds the videos. You can download them from the run page under Artifacts.

## Local run

```
sudo apt-get install ffmpeg fonts-inter fonts-dejavu-core
pip install -r requirements.txt
python pipeline/build.py episodes/0001-ariane-5.json out/
```
