"""
Blender Python Script (bpy): Load generated anime voice line into Blender's Video Sequence Editor (VSE).
Can be run inside Blender or passed via command line:
    blender scene.blend --python scripts/add_voice_to_blender.py -- path/to/voice.wav
"""
import os
from pathlib import Path
import sys

try:
    import bpy
except ImportError:
    print("[ERROR] This script must be run inside Blender's Python environment (bpy).")
    sys.exit(1)


def add_sound_strip_to_vse(audio_file_path: str, start_frame: int = 1, channel: int = 1):
    """Adds a sound strip to the Blender Video Sequence Editor at the given frame and channel."""
    p = Path(audio_file_path).resolve()
    if not p.exists():
        print(f"[ERROR] Audio file not found: {p}")
        return False

    scene = bpy.context.scene

    # Ensure sequence editor exists
    if not scene.sequence_editor:
        scene.sequence_editor_create()

    # Add sound strip
    strip_name = p.stem
    strip = scene.sequence_editor.sequences.new_sound(
        name=strip_name,
        filepath=str(p),
        channel=channel,
        frame_start=start_frame,
    )

    # Adjust scene timeline end if needed
    sound_end = strip.frame_final_end
    if sound_end > scene.frame_end:
        scene.frame_end = int(sound_end) + 24  # 1 second buffer
        print(f"[INFO] Extended scene frame_end to {scene.frame_end} to fit audio.")

    # Enable audio syncing during playback
    scene.sync_mode = "AUDIO_SYNC"

    print(f"[SUCCESS] Added sound strip '{strip_name}' to Channel {channel} at Frame {start_frame}.")
    print(f"          Audio Duration: {strip.frame_final_duration} frames.")
    return True


if __name__ == "__main__":
    # Check for CLI arguments after '--'
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
        if args:
            audio_path = args[0]
            start_f = int(args[1]) if len(args) > 1 else 1
            add_sound_strip_to_vse(audio_path, start_frame=start_f)
        else:
            print("[INFO] Usage: blender scene.blend --python add_voice_to_blender.py -- <audio_path> [start_frame]")
    else:
        # Default fallback to latest render
        default_path = Path(__file__).resolve().parent.parent / "renders" / "audio" / "test_voice_output.wav"
        if default_path.exists():
            add_sound_strip_to_vse(str(default_path), start_frame=1)
        else:
            print(f"[INFO] Default audio file not found: {default_path}")
