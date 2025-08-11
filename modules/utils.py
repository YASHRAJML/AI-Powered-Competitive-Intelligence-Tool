import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv


def load_env() -> None:
    env_path = Path(".env")
    if env_path.exists():
        load_dotenv(env_path)


def get_project_paths() -> Dict[str, Path]:
    root = Path(__file__).resolve().parents[1]
    return {
        "root": root,
        "app": root / "app",
        "modules": root / "modules",
        "assets": root / "assets",
        "docs": root / "docs",
    } 