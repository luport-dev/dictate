"""Repository layout, version and installer consistency."""
import re
import subprocess
import sys

import pytest

import version
from conftest import ROOT


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", version.__version__)


def test_version_script_prints_the_version():
    out = subprocess.run([sys.executable, str(ROOT / "src" / "version.py")],
                         capture_output=True, text=True, timeout=30)
    assert out.stdout.strip() == version.__version__


def test_readme_names_the_current_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"Current version: **{version.__version__}**" in readme


@pytest.mark.parametrize("path", [
    "src/gui.py", "src/core.py", "src/local_stt.py", "src/evdev_listener.py", "src/version.py",
    "docs/DATENSCHUTZ.md", "docs/WAYLAND_NOTES.md", "assets/icon.png",
    "scripts/install.sh", "scripts/install.ps1", "requirements.txt", "README.md", "LICENSE"])
def test_expected_files_exist(path):
    assert (ROOT / path).is_file()


def test_no_application_code_in_the_repo_root():
    assert list(ROOT.glob("*.py")) == []


@pytest.mark.parametrize("script", ["install.sh", "install.ps1"])
def test_installers_point_at_existing_files(script):
    text = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    for ref in set(re.findall(r"(?:src|assets)/[\w.]+", text)):
        assert (ROOT / ref).exists(), f"{script} references missing {ref}"


def _requirements():
    lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.lstrip().startswith("#")]


def test_installers_install_from_requirements_txt():
    sh = (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
    ps = (ROOT / "scripts" / "install.ps1").read_text(encoding="utf-8")
    assert "-r" in sh and "requirements.txt" in sh
    assert "-r" in ps and "requirements.txt" in ps


def _split(req):
    m = re.fullmatch(r"([\w.\-]+)(==|~=)(\d[\w.]*)", req)
    assert m, f"neither fixed (==) nor patch-compatible (~=): {req}"
    return m.groups()


# Speech engine and everything that opens a network connection stay exact.
EXACT = {"sherpa-onnx", "sherpa-onnx-core", "huggingface-hub", "hf-xet"}


def _norm(name):
    return name.lower().replace("_", "-")


def test_requirements_are_fixed_or_patch_compatible():
    reqs = _requirements()
    assert reqs
    for r in reqs:
        _split(r)


def test_network_and_engine_packages_are_fixed_exactly():
    ops = {_norm(n): op for n, op, _ in map(_split, _requirements())}
    for pkg in EXACT:
        assert ops.get(pkg) == "==", f"{pkg} must be pinned with =="


def test_patch_compatible_versions_stay_within_the_minor_line():
    # "~=6.11.0" allows 6.11.x; "~=6.11" would allow 6.x and is too loose.
    for r in _requirements():
        name, op, ver = _split(r)
        if op == "~=":
            assert ver.count(".") >= 2, f"{r} also allows new minor versions"


def test_requirements_contain_the_direct_dependencies():
    names = {_norm(n) for n, _, _ in map(_split, _requirements())}
    for pkg in ["pyqt6", "sounddevice", "pynput", "numpy", "sherpa-onnx", "huggingface-hub"]:
        assert pkg in names


def test_unused_soundfile_is_not_installed():
    assert not any(r.lower().startswith("soundfile") for r in _requirements())


def test_privacy_doc_lists_the_pinned_versions():
    doc = (ROOT / "docs" / "DATENSCHUTZ.md").read_text(encoding="utf-8")
    direct = {"PyQt6", "sounddevice", "pynput", "numpy", "sherpa-onnx", "huggingface_hub"}
    for r in _requirements():
        name, _, ver = _split(r)
        if name in direct:
            assert ver in doc, f"{name} {ver} is not named in DATENSCHUTZ.md"


def test_installers_resolve_the_repo_root_from_the_scripts_folder():
    assert "/.." in (ROOT / "scripts" / "install.sh").read_text(encoding="utf-8")
    assert "Split-Path $PSScriptRoot -Parent" in (ROOT / "scripts" / "install.ps1").read_text(encoding="utf-8")


def test_readme_links_point_at_existing_files():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for target in re.findall(r"\]\(((?:docs|assets|src|scripts)/[^)#]+)\)", readme):
        assert (ROOT / target).exists(), target


def test_readme_mentions_the_installer_locations():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "scripts/install.sh" in readme and "scripts/install.ps1" in readme


def test_gui_finds_its_icon():
    import gui
    from pathlib import Path
    icon = Path(gui.__file__).resolve().parent.parent / "assets" / "icon.png"
    assert icon.is_file()


def test_generated_icon_is_not_tracked():
    assert "assets/icon.ico" in (ROOT / ".gitignore").read_text(encoding="utf-8")
