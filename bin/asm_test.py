import subprocess
import sys

from pathlib import Path

KEY_BODY = 'b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQ'


def test_private_key_is_withheld_whatever_its_name(tmp_path: Path) -> None:
    (tmp_path / 'lab').write_text(
        f'-----BEGIN OPENSSH PRIVATE KEY-----\n{KEY_BODY}\n-----END OPENSSH PRIVATE KEY-----\n'
    )
    (tmp_path / 'notes.txt').write_text('kept\n')

    out = subprocess.run(
        [sys.executable, str(Path(__file__).with_name('asm.py')), '-c', str(tmp_path), '.'],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout

    assert KEY_BODY not in out
    assert '## File: lab (private key)' in out
    assert 'kept' in out
