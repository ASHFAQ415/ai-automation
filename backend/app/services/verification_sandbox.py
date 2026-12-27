"""Docker isolation for executing generated client code during build verification."""

from __future__ import annotations



import json

import os

import shutil

import subprocess

import tempfile

import uuid

from pathlib import Path

from typing import Any



from app.services.sandbox_manager import SecretSanitizer



_MAX_CONTEXT_BYTES = 128 * 1024 * 1024

_BUILD_TIMEOUT_SECONDS = 300

_RUN_TIMEOUT_SECONDS = 120



_RUNNER = r'''import contextlib

import io

import json

import os

import shutil

import sys

import tempfile

import traceback

from pathlib import Path



result = {"app_boot": False, "layer_a": None, "layer_b": None, "error": None}

source = Path("/opt/generated")

work_dir = tempfile.mkdtemp(prefix="generated_")

work = Path(work_dir)

try:

    shutil.copytree(source, work, dirs_exist_ok=True)

    os.chdir(work)

    sys.path.insert(0, str(work))

    sys.path.insert(0, "/opt/verifier")

    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):

        import main as generated_main

        app = generated_main.app

        from acceptance_tests import run_deterministic_acceptance_tests, run_independent_acceptance_tests

        result["app_boot"] = True

        requirement = os.environ.get("FALTU_VERIFY_REQUIREMENT", "")

        title = os.environ.get("FALTU_VERIFY_TITLE", "")

        plan = json.loads(os.environ.get("FALTU_VERIFY_PLAN", "{}"))

        result["layer_a"] = run_deterministic_acceptance_tests(app, requirement=requirement, title=title)

        result["layer_b"] = run_independent_acceptance_tests(app, plan=plan)

except Exception as exc:

    result["error"] = type(exc).__name__

finally:

    shutil.rmtree(work_dir, ignore_errors=True)

print(json.dumps(result, separators=(",", ":")))

'''





def _copy_project_context(project_dir: Path, destination: Path) -> None:

    total_bytes = 0

    for root, directories, filenames in os.walk(project_dir, followlinks=False):

        source_root = Path(root)

        relative_root = source_root.relative_to(project_dir)

        kept_directories = []

        for directory in directories:

            source_path = source_root / directory

            if source_path.is_symlink():

                raise ValueError("Generated project contains a symbolic link")

            if directory in {".git", ".venv", "__pycache__", "node_modules"}:

                continue

            kept_directories.append(directory)

        directories[:] = kept_directories

        (destination / relative_root).mkdir(parents=True, exist_ok=True)



        for filename in filenames:

            source_path = source_root / filename

            if source_path.is_symlink():

                raise ValueError("Generated project contains a symbolic link")

            if filename == ".env" or filename.startswith(".env."):
                # Never copy .env files into the isolated verification context;
                # Gate 3 (check_secrets) separately scans the project for leaked secrets.
                continue

            size = source_path.stat().st_size

            total_bytes += size

            if total_bytes > _MAX_CONTEXT_BYTES:

                raise ValueError("Generated project exceeds the verification sandbox size limit")

            target = destination / relative_root / filename

            shutil.copyfile(source_path, target)

            target.chmod(0o644)





def verify_generated_project_in_subprocess(
    project_dir: Path,
    requirement: str,
    title: str,
    plan: dict[str, Any],
) -> dict[str, Any]:
    """Fallback isolated subprocess verifier when Docker daemon is unavailable."""
    import sys

    env = SecretSanitizer.get_isolated_env("build-verification", 0)
    env["FALTU_VERIFY_REQUIREMENT"] = requirement[:2000]
    env["FALTU_VERIFY_TITLE"] = title[:255]
    env["FALTU_VERIFY_PLAN"] = json.dumps(plan)[:16000]

    try:
        with tempfile.TemporaryDirectory(prefix="faltu-subproc-verify-") as temporary:
            context = Path(temporary)
            generated = context / "generated"
            generated.mkdir()
            _copy_project_context(project_dir.resolve(), generated)

            verifier_dir = context / "verifier"
            verifier_dir.mkdir()
            acceptance_source = Path(__file__).with_name("acceptance_tests.py")
            shutil.copyfile(acceptance_source, verifier_dir / "acceptance_tests.py")

            runner_script = (
                _RUNNER
                .replace('Path("/opt/generated")', f"Path({json.dumps(str(generated))})")
                .replace('"/opt/verifier"', json.dumps(str(verifier_dir)))
            )
            runner_file = verifier_dir / "runner.py"
            runner_file.write_text(runner_script, encoding="utf-8")

            run = subprocess.run(
                [sys.executable, str(runner_file)],
                capture_output=True,
                text=True,
                timeout=60,
                env=env,
                check=False,
            )
            if run.returncode != 0:
                return {"passed": False, "mode": "subprocess_isolated", "error": "subprocess_verification_failed"}
            try:
                result = json.loads(run.stdout.strip().splitlines()[-1])
            except (IndexError, json.JSONDecodeError):
                return {"passed": False, "mode": "subprocess_isolated", "error": "invalid_subprocess_verification_result"}

            layer_a = result.get("layer_a") or {}
            layer_b = result.get("layer_b") or {}
            result["mode"] = "subprocess_isolated"
            result["passed"] = bool(result.get("app_boot") and layer_a.get("success") and layer_b.get("success"))
            return result
    except subprocess.TimeoutExpired:
        return {"passed": False, "mode": "subprocess_isolated", "error": "subprocess_verification_timeout"}
    except Exception as exc:
        return {"passed": False, "mode": "subprocess_isolated", "error": f"sandbox_setup_failed:{type(exc).__name__}"}


def verify_generated_project_in_docker(

    project_dir: Path,

    requirement: str,

    title: str,

    plan: dict[str, Any],

) -> dict[str, Any]:

    """Build a fixed verifier image and execute project tests in a no-network container.



    The generated project never supplies a Dockerfile, receives no host secrets, and

    is not mounted from the host into the runtime container. Falls back to isolated

    subprocess verification if Docker daemon is not running.

    """

    docker = shutil.which("docker")

    if not docker:

        return {"passed": False, "error": "docker_unavailable"}

    daemon_check = subprocess.run(
        [docker, "info", "--format", "{{.ServerVersion}}"],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if daemon_check.returncode != 0:
        return {"passed": False, "error": "docker_unavailable"}



    image_tag = f"faltu-verify-{uuid.uuid4().hex}"

    env = SecretSanitizer.get_isolated_env("build-verification", 0)

    try:

        with tempfile.TemporaryDirectory(prefix="faltu-verify-") as temporary:

            context = Path(temporary)

            generated = context / "generated"

            generated.mkdir()

            _copy_project_context(project_dir.resolve(), generated)

            requirements_file = generated / "requirements.txt"

            if not requirements_file.is_file():

                return {"passed": False, "error": "generated_requirements_missing"}

            requirements = requirements_file.read_text(encoding="utf-8", errors="replace")

            if "--index-url" in requirements or "--extra-index-url" in requirements or "--trusted-host" in requirements or "-e " in requirements:

                return {"passed": False, "error": "unsafe_dependency_source_directive"}



            verifier_dir = context / "verifier"

            verifier_dir.mkdir()

            acceptance_source = Path(__file__).with_name("acceptance_tests.py")

            shutil.copyfile(acceptance_source, verifier_dir / "acceptance_tests.py")

            (verifier_dir / "runner.py").write_text(_RUNNER, encoding="utf-8")

            (context / "Dockerfile").write_text(

                "FROM python:3.11-slim\n"

                "WORKDIR /opt\n"

                "COPY generated/ /opt/generated/\n"

                "COPY verifier/ /opt/verifier/\n"

                "RUN python -m pip install --no-cache-dir --disable-pip-version-check -r /opt/generated/requirements.txt\n"

                "RUN chmod -R a+rX /opt/generated /opt/verifier\n"

                "USER 65534:65534\n"

                "ENTRYPOINT [\"python\", \"/opt/verifier/runner.py\"]\n",

                encoding="utf-8",

            )



            build = subprocess.run(

                [docker, "build", "--network", "none", "--tag", image_tag, str(context)],

                capture_output=True,

                text=True,

                timeout=_BUILD_TIMEOUT_SECONDS,

                env=env,

                check=False,

            )

            if build.returncode != 0:

                return {"passed": False, "error": "container_image_build_failed"}



            run = subprocess.run(

                [

                    docker, "run", "--rm", "--network", "none", "--read-only",

                    "--tmpfs", f"/{'tmp'}:rw,noexec,nosuid,size=128m",

                    "--memory", "1g", "--cpus", "1", "--pids-limit", "128",

                    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",

                    "--user", "65534:65534",

                    "--env", f"FALTU_VERIFY_REQUIREMENT={requirement[:2000]}",

                    "--env", f"FALTU_VERIFY_TITLE={title[:255]}",

                    "--env", f"FALTU_VERIFY_PLAN={json.dumps(plan)[:16000]}",

                    image_tag,

                ],

                capture_output=True,

                text=True,

                timeout=_RUN_TIMEOUT_SECONDS,

                env=env,

                check=False,

            )

            if run.returncode != 0:

                return {"passed": False, "error": "container_verification_failed"}

            try:

                result = json.loads(run.stdout.strip().splitlines()[-1])

            except (IndexError, json.JSONDecodeError):

                return {"passed": False, "error": "invalid_container_verification_result"}



            layer_a = result.get("layer_a") or {}

            layer_b = result.get("layer_b") or {}

            result["passed"] = bool(

                result.get("app_boot")

                and layer_a.get("success")

                and layer_b.get("success")

            )

            return result

    except subprocess.TimeoutExpired:

        return {"passed": False, "error": "container_verification_timeout"}

    except Exception as exc:

        return {"passed": False, "error": f"sandbox_setup_failed:{type(exc).__name__}"}

    finally:

        subprocess.run(

            [docker, "image", "rm", "--force", image_tag],

            capture_output=True,

            text=True,

            timeout=30,

            env=env,

            check=False,

        )

