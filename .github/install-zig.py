"""Install the exact, checksum-verified release used by this repository's CI."""

import hashlib
import json
import os
import platform
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parent.parent
    version = (root / '.zig-version').read_text().strip()
    metadata = json.loads((root / '.github/zig-release.json').read_text())
    if metadata['version'] != version:
        raise RuntimeError(f'Expected release metadata for Zig {version}')
    architecture = {'x86_64': 'x86_64', 'AMD64': 'x86_64',
                    'arm64': 'aarch64', 'aarch64': 'aarch64'}[platform.machine()]
    system = {'Linux': 'linux', 'Darwin': 'macos', 'Windows': 'windows'}[platform.system()]
    target = f'{architecture}-{system}'
    artifact = metadata['artifacts'][target]
    extension = 'zip' if system == 'windows' else 'tar.xz'
    expected_url = f'https://ziglang.org/download/{version}/zig-{target}-{version}.{extension}'
    if artifact['tarball'] != expected_url:
        raise RuntimeError(f'Expected the official Zig {version} archive for {target}')
    directory = Path(os.environ['RUNNER_TEMP']) / 'rayslides-zig'
    directory.mkdir()
    archive = directory / f'zig.{extension}'
    with urllib.request.urlopen(artifact['tarball'], timeout=180) as response:
        archive.write_bytes(response.read())
    if archive.stat().st_size != int(artifact['size']):
        raise RuntimeError('Zig archive size mismatch')
    if hashlib.sha256(archive.read_bytes()).hexdigest() != artifact['shasum']:
        raise RuntimeError('Zig archive checksum mismatch')
    if system == 'windows':
        with zipfile.ZipFile(archive) as package:
            package.extractall(directory)
        compiler, = directory.glob('*/zig.exe')
    else:
        with tarfile.open(archive) as package:
            package.extractall(directory, filter='data')
        compiler, = directory.glob('*/zig')
    actual = subprocess.check_output([str(compiler), 'version'], text=True).strip()
    if actual != version:
        raise RuntimeError(f'Expected {version}, downloaded {actual}')
    with open(os.environ['GITHUB_PATH'], 'a', encoding='utf-8') as output:
        output.write(str(compiler.parent) + '\n')
    print(f'Installed Zig {actual} for {architecture}-{system}')


if __name__ == '__main__':
    main()
