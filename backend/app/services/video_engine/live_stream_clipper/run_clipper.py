"""CLI runner and entry point for live_stream_clipper."""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys

# Configure clean console logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("clipper_runner")


async def main():
    parser = argparse.ArgumentParser(description="Live Stream AI Highlight Clipper")
    parser.add_argument("channel", help="Twitch channel name or full Twitch URL (e.g. 'https://twitch.tv/ohnepixel')")
    parser.add_argument("--duration", type=int, default=0, help="Duration in minutes to monitor (0 = indefinitely)")
    parser.add_argument("--vertical", action="store_true", help="Render 9:16 vertical shorts with blurred background")
    parser.add_argument("--karaoke", action="store_true", help="Render word-by-word karaoke highlighted captions")
    args = parser.parse_args()

    from app.services.video_engine.live_stream_clipper.session import LiveStreamSession

    logger.info("Starting Clipper for: %s", args.channel)
    session = LiveStreamSession(
        channel=args.channel,
        duration_minutes=args.duration,
        vertical_reframe=args.vertical,
        word_captions=args.karaoke,
    )

    try:
        await session.start()
        # FIX Bug#7: Wait for Streamlink + IRC to fully warm up before logging stats.
        # First segment takes ~5-15s; logging immediately makes the terminal look stuck.
        logger.info("Pipeline warming up — first stats in 15 seconds...")
        await asyncio.sleep(15)
        # Keep process alive until interrupted or duration ends
        while session.is_running:
            await asyncio.sleep(10)
            logger.info(
                "[%s] Msgs: %d | Chatters: %d | Score: z=%.2f (chat=%.2f, audio=%.2f) [%s] | Spikes: %d | Clips: %d",
                session.channel,
                session.stats.messages_received,
                session.stats.last_chatters,
                session.stats.last_combined_z,
                session.stats.last_chat_z,
                session.stats.last_audio_z,
                session.stats.last_mode,
                session.stats.spikes_detected,
                session.stats.clips_created,
            )
    except KeyboardInterrupt:
        logger.info("Stopping clipper session on user request...")
    finally:
        session.stop()


if __name__ == "__main__":
    asyncio.run(main())
