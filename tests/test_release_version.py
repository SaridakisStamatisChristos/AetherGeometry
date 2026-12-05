"""Installed metadata and public SDK version must agree."""
from importlib.metadata import version
import aethergeometry

def test_package_version():
    assert version("aethergeometry") == aethergeometry.__version__ == "1.0.0rc1"
