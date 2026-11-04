"""Unit & Integration Tests for ReverseEngDot (REA & Ghidra Integration).

Validates:
1. ReverseEngDot registration in DOTS specification map.
2. Fast-path and slash command intent routing.
3. REABinaryInspectBlock: PE & ELF header parsing, security mitigations, string extraction.
4. REABundleDecompileBlock: Minified bundle AST deconstruction, route & IPC extraction.
5. REANetworkReverseBlock: HAR/traffic parsing & OpenAPI 3.0 synthesis.
6. REACleanroomSynthesizeBlock: Clean-room implementation & contract test synthesis.
7. DevTeamPipeline reverse engineering integration.
"""
from __future__ import annotations

import json
import struct
import pytest

from app.blocks.reverse_engineering_blocks import (
    REABinaryInspectBlock,
    REABinaryInspectInput,
    REABundleDecompileBlock,
    REABundleDecompileInput,
    REANetworkReverseBlock,
    REANetworkReverseInput,
    REACleanroomSynthesizeBlock,
    REACleanroomSynthesizeInput,
)
from app.services.dev_team_pipeline import dev_team_pipeline
from app.services.dots_engine import DOTS, classify_intent


# ==============================================================================
# 1. SPECIFICATION & REGISTRATION TESTS
# ==============================================================================

def test_reverse_eng_dot_registered_in_dots():
    """Verify ReverseEngDot is registered in DOTS dictionary with required capabilities."""
    assert "reverse_engineer" in DOTS, "reverse_engineer must be present in DOTS"
    dot = DOTS["reverse_engineer"]
    assert dot.name == "reverse_engineer"
    assert "ReverseEngDot" in dot.title
    assert "REA" in dot.title
    assert "morluto/rea" in dot.persona
    assert "Ghidra" in dot.persona

    # Required blocks
    required_blocks = {
        "rea_binary_inspect",
        "rea_bundle_decompile",
        "rea_network_reverse",
        "rea_cleanroom_synthesize",
        "read_code_file",
        "write_code_file",
        "code_search",
        "run_automated_tests",
    }
    assert required_blocks.issubset(set(dot.block_ids))
    assert dot.default_model_provider == "opencode"
    assert dot.max_steps >= 5


# ==============================================================================
# 2. ROUTING & INTENT CLASSIFICATION TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_reverse_eng_slash_command_routing():
    """Verify all reverse engineering slash command aliases route to reverse_engineer."""
    slash_commands = [
        "/reverse-engineer Analyze target executable",
        "/rea decompile bundle.js",
        "/reverse inspect network.har",
        "/decompile app.asar",
    ]
    for cmd in slash_commands:
        intent = await classify_intent(cmd)
        assert intent == "reverse_engineer", f"Command '{cmd}' routed to '{intent}', expected 'reverse_engineer'"


@pytest.mark.asyncio
async def test_reverse_eng_fast_path_natural_language():
    """Verify natural language reverse engineering queries route via fast-path."""
    queries = [
        "Reverse engineer this compiled binary and extract symbols",
        "Decompile this minified react bundle to find the API routes",
        "Perform a clean-room reconstruction using Ghidra analysis",
        "Inspect this PE header and extract mitigations like ASLR and DEP",
        "Unpack this electron bundle and find the ipc channels",
    ]
    for q in queries:
        intent = await classify_intent(q)
        assert intent == "reverse_engineer", f"Query '{q}' routed to '{intent}', expected 'reverse_engineer'"


# ==============================================================================
# 3. REA BINARY INSPECT BLOCK TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_rea_binary_inspect_pe_format():
    """Verify PE header parsing, architecture detection, section headers, and strings."""
    # Construct a synthetic PE binary in memory
    # 0x00: "MZ" header
    # 0x3C: e_lfanew = 0x80
    # 0x80: "PE\0\0"
    # 0x84: Machine = 0x8664 (x86_64), NumSections = 1
    # 0x98: OptionalHeader magic = 0x20B (PE32+), EP = 0x1000
    # 0xDE: DllCharacteristics = 0x0140 (DYNAMIC_BASE/ASLR + NX_COMPAT/DEP)
    pe_bytes = bytearray(512)
    pe_bytes[0:2] = b"MZ"
    struct.pack_into("<I", pe_bytes, 0x3C, 0x80)
    pe_bytes[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HH", pe_bytes, 0x84, 0x8664, 1)  # Machine x86_64, 1 section
    struct.pack_into("<H", pe_bytes, 0x98, 0x20B)       # PE32+
    struct.pack_into("<I", pe_bytes, 0x98 + 16, 0x1000) # EntryPoint
    struct.pack_into("<H", pe_bytes, 0x98 + 70, 0x0140) # DllCharacteristics

    # Section table at 0x98 + 240 = 0x188
    sec_name = b".text\0\0\0"
    pe_bytes[0x188:0x190] = sec_name
    struct.pack_into("<IIII", pe_bytes, 0x190, 0x500, 0x1000, 0x600, 0x200)

    # Embed sample strings
    pe_bytes[0x1F0:0x220] = b"VirtualAlloc\0LoadLibraryA\0HelloREA\0"

    block = REABinaryInspectBlock()
    res = await block.run(REABinaryInspectInput(raw_bytes=bytes(pe_bytes)))

    assert res.success is True
    assert "PE/COFF" in res.file_format
    assert "x86_64" in res.architecture
    assert res.bits == 64
    assert res.entry_point == "0x00001000"
    assert res.mitigations.get("aslr") is True
    assert res.mitigations.get("dep_nx") is True
    assert len(res.sections) == 1
    assert res.sections[0]["name"] == ".text"
    assert any("VirtualAlloc" in s for s in res.extracted_strings)


@pytest.mark.asyncio
async def test_rea_binary_inspect_elf_format():
    """Verify ELF header parsing, 64-bit detection, and architecture mapping."""
    elf_bytes = bytearray(128)
    elf_bytes[0:4] = b"\x7fELF"
    elf_bytes[4] = 2  # 64-bit
    elf_bytes[5] = 1  # Little endian
    struct.pack_into("<H", elf_bytes, 18, 0x3E)  # x86_64
    struct.pack_into("<Q", elf_bytes, 24, 0x401000)  # Entry point

    block = REABinaryInspectBlock()
    res = await block.run(REABinaryInspectInput(raw_bytes=bytes(elf_bytes)))

    assert res.success is True
    assert "ELF" in res.file_format
    assert res.architecture == "x86_64"
    assert res.bits == 64
    assert "401000" in res.entry_point


# ==============================================================================
# 4. REA BUNDLE & ELECTRON DECOMPILE BLOCK TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_rea_bundle_decompile_block():
    """Verify JS bundle deconstruction, IPC channel discovery, routes, and sourcemap."""
    sample_bundle = """
    /*! react-vendor.min.js */
    function _interopRequire(e){return e&&e.__esModule?e:{default:e}}
    ipcRenderer.send("app:window-minimize");
    ipcRenderer.invoke("app:get-auth-token", { userId: 42 });
    fetch("/api/v1/billing/invoices");
    axios.post("/api/v1/auth/login", { user: "admin" });
    const config = { route: "/dashboard/analytics" };
    import axios from "axios";
    import { format } from "date-fns";
    //# sourceMappingURL=bundle.js.map
    """

    block = REABundleDecompileBlock()
    res = await block.run(REABundleDecompileInput(source_code=sample_bundle))

    assert res.success is True
    assert "Electron" in res.detected_framework or "React" in res.detected_framework
    assert "app:window-minimize" in res.ipc_channels
    assert "app:get-auth-token" in res.ipc_channels
    assert "/api/v1/billing/invoices" in res.routes
    assert "/api/v1/auth/login" in res.routes
    assert "/dashboard/analytics" in res.routes
    assert "axios" in res.dependencies
    assert "date-fns" in res.dependencies
    assert res.has_sourcemap is True
    assert res.sourcemap_url == "bundle.js.map"


# ==============================================================================
# 5. REA NETWORK REVERSE BLOCK TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_rea_network_reverse_block():
    """Verify HAR parsing, endpoint extraction, auth scheme detection, and OpenAPI 3.0 generation."""
    har_payload = json.dumps({
        "log": {
            "entries": [
                {
                    "request": {
                        "method": "GET",
                        "url": "https://api.example.com/v1/leads?status=NEW",
                        "headers": [
                            {"name": "Authorization", "value": "Bearer eyJhbGciOi..."},
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                    },
                    "response": {"status": 200},
                },
                {
                    "request": {
                        "method": "POST",
                        "url": "https://api.example.com/v1/invoices",
                        "headers": [
                            {"name": "Authorization", "value": "Bearer eyJhbGciOi..."},
                            {"name": "Content-Type", "value": "application/json"},
                        ],
                    },
                    "response": {"status": 201},
                },
            ]
        }
    })

    block = REANetworkReverseBlock()
    res = await block.run(REANetworkReverseInput(har_json=har_payload))

    assert res.success is True
    assert len(res.discovered_endpoints) == 2
    assert "Bearer JWT / OAuth2" in res.auth_schemes
    assert "application/json" in res.content_types

    # Validate OpenAPI 3.0 document structure
    openapi = res.generated_openapi_spec
    assert openapi.get("openapi") == "3.0.0"
    assert "/v1/leads" in openapi.get("paths", {})
    assert "/v1/invoices" in openapi.get("paths", {})


# ==============================================================================
# 6. REA CLEAN-ROOM SYNTHESIZE BLOCK TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_rea_cleanroom_synthesize_python():
    """Verify clean-room Python code synthesis with deterministic pytest contract test suite."""
    block = REACleanroomSynthesizeBlock()
    res = await block.run(REACleanroomSynthesizeInput(
        feature_name="TokenBucketRateLimiter",
        specification="Enforce 100 requests per minute token bucket rate limiting with burst capacity of 20",
        target_language="python",
    ))

    assert res.success is True
    assert res.module_name == "Tokenbucketratelimiter"
    assert "class Tokenbucketratelimiter:" in res.cleanroom_code
    assert "def test_tokenbucketratelimiter_cleanroom_instantiation():" in res.contract_test_suite
    assert "Clean-room separation verified" in res.verification_strategy


@pytest.mark.asyncio
async def test_rea_cleanroom_synthesize_typescript():
    """Verify clean-room TypeScript code synthesis with vitest contract test suite."""
    block = REACleanroomSynthesizeBlock()
    res = await block.run(REACleanroomSynthesizeInput(
        feature_name="PaymentHasher",
        specification="Calculate deterministic SHA-256 idempotency hash for INR payments",
        target_language="typescript",
    ))

    assert res.success is True
    assert res.module_name == "Paymenthasher"
    assert "export class Paymenthasher" in res.cleanroom_code
    assert "describe('Paymenthasher Clean-Room Contract Verification'" in res.contract_test_suite


# ==============================================================================
# 7. DEV TEAM PIPELINE REVERSE ENGINEERING HELPER
# ==============================================================================

def test_dev_team_pipeline_reverse_engineer_helper():
    """Verify DevTeamPipeline.run_reverse_engineer returns structured REA report."""
    res_bin = dev_team_pipeline.run_reverse_engineer("payload.exe")
    assert res_bin["status"] == "SUCCESS"
    assert res_bin["analysis_type"] == "binary_decompile_and_inspect"
    assert "Ghidra" in res_bin["framework"]
    assert res_bin["clean_room_ready"] is True

    res_js = dev_team_pipeline.run_reverse_engineer("app.bundle.js")
    assert res_js["analysis_type"] == "bundle_ast_deobfuscate"

    res_har = dev_team_pipeline.run_reverse_engineer("network.har")
    assert res_har["analysis_type"] == "network_api_reverse"
