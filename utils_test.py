'''Checks for the add function of utils.bash, which links a file of this tree into place.'''

import subprocess

from pathlib import Path

UTILS = Path(__file__).with_name('utils.bash')


def add(src: Path, dst: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ['/bin/bash', '-c', '. "$1"; add "$2" "$3"', 'bash', str(UTILS), str(src), str(dst)],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )


def test_add_replaces_a_link_whose_target_is_gone(tmp_path: Path) -> None:
    src = tmp_path / 'vimrc'
    src.write_text('set nu\n')
    dst = tmp_path / 'installed'
    dst.symlink_to(tmp_path / 'moved-away')

    assert add(src, dst).returncode == 0
    assert dst.resolve() == src


def test_add_keeps_a_file_with_content(tmp_path: Path) -> None:
    src = tmp_path / 'vimrc'
    src.write_text('set nu\n')
    dst = tmp_path / 'installed'
    dst.write_text('mine\n')

    assert add(src, dst).returncode == 1
    assert dst.read_text() == 'mine\n'
