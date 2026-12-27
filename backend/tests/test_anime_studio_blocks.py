"""Tests for Anime Studio 3D & Voice Cloning Tool Blocks."""
from __future__ import annotations

import pytest
from pathlib import Path
from app.blocks._base import BlockRegistry
from app.blocks.anime_studio_blocks import (
    Anime3DSceneSetupBlock,
    Anime3DSceneSetupInput,
    AnimeVoiceCloneBlock,
    AnimeVoiceCloneInput,
)
from app.services.dots_engine import DOTS


def test_anime_blocks_registered():
    assert "anime_3d_scene_setup" in BlockRegistry._registry
    assert "anime_voice_clone" in BlockRegistry._registry


def test_dots_empowered_with_anime_blocks():
    # Exactly 32 dots maintained in swarm
    assert len(DOTS) == 32
    assert "anime_3d_scene_setup" in DOTS["spatial"].block_ids
    assert "anime_voice_clone" in DOTS["spatial"].block_ids
    assert "anime_3d_scene_setup" in DOTS["build"].block_ids
    assert "anime_voice_clone" in DOTS["build"].block_ids


def test_anime_3d_scene_setup_block_run():
    block = Anime3DSceneSetupBlock()
    inp = Anime3DSceneSetupInput(scene_name="TestScene", character_model="main_character_base.blend")
    out = block.run(inp)

    assert out.success is True
    assert out.scene_name == "TestScene"
    assert "blender.exe" in out.blender_executable.lower()
    assert "anime_scene_setup.py" in out.script_path


def test_anime_voice_clone_block_run():
    block = AnimeVoiceCloneBlock()
    inp = AnimeVoiceCloneInput(text="Konnichiwa, Ashfaq-san!", language="ja", speaker="female")
    out = block.run(inp)

    assert out.success is True
    assert out.language == "ja"
    assert "Konnichiwa" in out.text
    assert "female_latents.pt" in out.message

