import tempfile
from pathlib import Path

from pz_unpacker.unpacker import unpack

file_path = Path(__file__).parent

def test_unpack() -> None:
    ui_file = file_path / "UI.pack"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        unpack(ui_file, output=tmpdir)
