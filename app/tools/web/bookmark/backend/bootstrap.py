"""Install declared external dependencies if the project ever requires them."""
import subprocess
import sys
from pathlib import Path


def install_dependencies():
    requirements = Path(__file__).resolve().parents[1] / 'requirements.txt'
    lines = requirements.read_text(encoding='utf-8').splitlines()
    if any(line.strip() and not line.lstrip().startswith('#') for line in lines):
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-cache-dir', '-r', str(requirements)])
