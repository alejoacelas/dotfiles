---
name: use-youtube
description: Find YouTube videos, filter channels or playlists, rank talks by views, retrieve transcripts or captions, inspect a video at a timestamp, or collect audio, video and frames. Use for YouTube links during research.
---

Use `yt-collect` on alejo-m4. For captions check that `youtube-pp-cli` is installed. Choose a fresh output folder per batch. Start with metadata or captions and add media where the visuals or audio matter.

- Discover and filter with `yt-collect --search 'TOPIC' --limit 30 --min-views 1000 --min-seconds 120 --list-only --out DIR`. The limit applies before filters. Remove `--list-only` for timed captions. Use `--feed 'https://www.youtube.com/@HANDLE/videos'` instead of search for a channel.
- Read one or several with `yt-collect --video URL1 URL2 --out DIR`. Use `--lang es` for Spanish. Check the track language, automatic captions, sound-only cues, gaps and uncaptioned tail before quoting.
- Where downloading is permitted, add `--media --frames 8 --at 1:02.500 90` for MP4, M4A, evenly spaced frames and exact moments paired with captions. Inspect the images and listen around unclear passages. For a follow-up use the same folder and `--media --frames 0 --at TIME` to reuse downloaded media.

Check `index.json` for exclusions and per-video errors. Exit 1 can leave usable results, exit 2 can mean no matches. Each run replaces the index. Keep the batch index before a narrower rerun. The collector uses yt-dlp for discovery and youtube-pp-cli for captions. Missing captions do not mean silence.
