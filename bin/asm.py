#!/usr/bin/env python3
import glob
import io
import os
import re
import sys

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import PurePath
from typing import cast

try:
    from redact import redact
except ImportError:
    print('redact.py is unavailable, redaction will be disabled', file=sys.stderr)

    def redact(content: str) -> str:
        return content


c_ext = frozenset(
    (
        '.js',
        '.ts',
        '.jsx',
        '.tsx',
        '.c',
        '.cpp',
        '.cc',
        '.h',
        '.hpp',
        '.cs',
        '.java',
        '.rs',
        '.go',
    )
)

EXCLUDE_PATTERNS = frozenset(
    {
        '.git',
        '.idea',
        '.vscode',
        'node_modules',
        '.venv',
        '__pycache__',
        '*.pyc',
        '*.pyo',
        '*.log',
        '*.lock',
        '*.old',
        '*.bak',
        'out.txt',
        '*.pem',
        '*.key',
        '*.crt',
        'id_rsa*',
        'id_ed25519*',
        'id_dsa*',
        'id_ecdsa*',
        '*.env',
        '*.env.*',
    }
)

# A key file can have any name, so the name patterns above cannot catch every one.
PRIVATE_KEY = re.compile(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----')

not_nt = os.name != 'nt'


def filter_block_comments(content: str, ext: str) -> str:
    '''Filter out block comments based on file extension'''
    if ext in ('.py', '.pyx', '.pyi'):
        # Python triple quotes, matched only when each quote stands alone on its line apart from
        # whitespace
        content = re.sub(r'^\s*""".*?^\s*"""\s*$', '', content, flags=re.DOTALL | re.MULTILINE)
        content = re.sub(r"^\s*'''.*?^\s*'''\s*$", '', content, flags=re.DOTALL | re.MULTILINE)
    elif ext in c_ext:
        # C-style block comments
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)

    return content


@dataclass(frozen=True)
class Content:
    text: str | None
    flags: tuple[str, ...] = ()


def read_file(file: PurePath) -> Content:
    flags: list[str] = []
    try:
        with open(file, encoding='utf-8') as fp:
            text = fp.read()
    except UnicodeDecodeError:
        print('Binary file detected:', file, file=sys.stderr)
        text = None
        flags.append('binary')
    else:
        if PRIVATE_KEY.search(text):
            print('Private key detected:', file, file=sys.stderr)
            text = None
            flags.append('private key')

    if not_nt and os.access(file, os.X_OK):
        flags.append('executable')

    return Content(text, tuple(flags))


def report_symlink(path: PurePath, to: str) -> Content:
    if not os.path.isabs(to):
        to = './' + to
    print('Symlink detected:', path, '->', to, file=sys.stderr)
    return Content(None, (f'symlink to {to}',))


def walk_dir(
    dir: PurePath, excluded: Callable[[PurePath], bool | Content]
) -> Iterable[tuple[PurePath, Content]]:
    files: list[tuple[PurePath, bool | Content]] = []
    dirs: list[tuple[PurePath, bool | Content]] = []
    for ent in os.scandir(dir):
        path = PurePath(ent.path)
        if (content := excluded(path)) is True:
            continue
        if ent.is_dir(follow_symlinks=False):
            dirs.append((path, content))
        elif ent.is_file(follow_symlinks=False):
            files.append((path, content))
        elif ent.is_symlink():
            files.append((path, report_symlink(path, os.readlink(path))))
        else:
            print('Skipping special file:', path, file=sys.stderr)

    for file, content in files:
        yield file, content if isinstance(content, Content) else read_file(file)

    for dir, content in dirs:
        if isinstance(content, Content):
            yield dir, Content(content.text, (*content.flags, 'directory'))
        else:
            yield from walk_dir(dir, excluded)


def retrieve(
    file: PurePath, excluded: Callable[[PurePath], bool | Content]
) -> Iterable[tuple[PurePath, Content]]:
    if os.path.islink(file):
        to = os.readlink(file)
        yield file, report_symlink(file, to)
    elif os.path.isdir(file):
        yield from walk_dir(file, excluded)
    else:
        yield file, read_file(file)


def main() -> None:
    cast(io.TextIOWrapper, sys.stdout).reconfigure(encoding='utf-8', newline='\n')

    args = iter(sys.argv[1:])
    prefix: PurePath | None = None
    skip: int | None = None
    display_prefix: PurePath | None = None
    display_skip: int | None = None
    exclude_patterns = set(EXCLUDE_PATTERNS)
    omit_patterns: set[str] = set()
    keep_comments = True
    dedup: set[PurePath] | None = None
    first = True

    def excluded(path: PurePath) -> bool | Content:
        if dedup is not None and path in dedup:
            print('Deduplicated', path, file=sys.stderr)
            return True

        for pattern in exclude_patterns:
            if path.match(pattern) or path.is_relative_to(pattern):
                return True

        if dedup is not None:
            dedup.add(path)

        for pattern in omit_patterns:
            if path.match(pattern):
                print('Omitting', path, 'by', pattern, file=sys.stderr)
                return Content(None, ('omitted',))

        return False

    for arg in args:
        cont = True

        if arg == '-p':
            prefix = PurePath(next(args))
        elif arg == '-s':
            skip = int(next(args))
        elif arg == '-P':
            display_prefix = PurePath(next(args))
        elif arg == '-S':
            display_skip = int(next(args))
        elif arg == '-c':
            os.chdir(next(args))
        elif arg == '-k':
            keep_comments = True
        elif arg == '-K':
            keep_comments = False
        elif arg == '-x':
            exclude_patterns.update(next(args).split(','))
        elif arg == '-o':
            omit_patterns.update(next(args).split(','))
        elif arg == '-d':
            dedup = set()
        else:
            cont = False

        if cont:
            continue

        print('Processing pattern:', arg, file=sys.stderr)

        files = glob.glob(arg, recursive=True)
        if not files:
            raise FileNotFoundError(arg)

        for file in files:
            path = PurePath(file)
            if (content := excluded(path)) is True:
                continue
            if isinstance(content, Content):
                items: Iterable[tuple[PurePath, Content]] = ((path, content),)
            else:
                if skip:
                    path = PurePath(*path.parts[skip:])

                if prefix:
                    path = prefix / path

                items = retrieve(path, excluded)

            for path, content in items:
                d_path = path
                if display_skip:
                    d_path = PurePath(*d_path.parts[display_skip:])
                if display_prefix:
                    d_path = display_prefix / d_path
                s_path = str(d_path.as_posix())

                if first:
                    first = False
                else:
                    print()

                flags = content.flags
                text = content.text

                if text and not keep_comments:
                    ext = path.suffix

                    # Filter out block comments first
                    text = filter_block_comments(text, ext)

                    # Then filter out line comments
                    lines = text.split('\n')
                    text = '\n'.join(
                        line.rstrip()
                        for line in lines
                        if not line.strip().startswith('//' if ext in c_ext else '#')
                    )

                if text is not None and not (text := text.strip()):
                    flags += ('empty',)

                if flags:
                    print(f'## File: {s_path} ({', '.join(flags)})')
                else:
                    print(f'## File: {s_path}')

                if text:
                    print('\n```')
                    print(redact(text))
                    print('```')


if __name__ == '__main__':
    main()
