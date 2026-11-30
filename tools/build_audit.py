"""Persistent per-build inventory and an offline frozen audio-device gate."""
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path


def file_hash(path: Path) -> str:
    """Hash one build input or output without loading large EXEs into memory."""
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def clean_runtime_environment() -> dict[str, str]:
    """Do not let a developer Python installation supply missing frozen DLLs."""
    env = {key: value for key, value in os.environ.items()
           if not key.upper().startswith(('PYTHON', 'CONDA', '_PYI'))
           and key.upper() not in {'VIRTUAL_ENV', 'GEMINI_API_KEY', 'GOOGLE_API_KEY'}}
    windows = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    env['PATH'] = os.pathsep.join(str(windows / part) for part in ('System32', ''))
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def verify_audio_runtime(executable: Path, work_dir: Path) -> dict:
    """Run the actual shipped PyAudio initializer, without server or paid API."""
    temporary = work_dir / 'temp'
    temporary.mkdir(parents=True, exist_ok=True)
    env = clean_runtime_environment()
    env.update(TEMP=str(temporary.resolve()), TMP=str(temporary.resolve()))
    result = subprocess.run(
        [str(executable.resolve()), '--audio-devices-json'], cwd=work_dir,
        env=env, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=30,
    )
    report = {'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr}
    try:
        probe = json.loads(result.stdout)
        if not isinstance(probe, dict):
            raise ValueError('device probe did not return an object')
        report['probe'] = probe
    except (ValueError, TypeError) as exc:
        report['passed'] = False
        report['error'] = str(exc)
        return report
    report['passed'] = (result.returncode == 0 and probe.get('ok') is True
                        and isinstance(probe.get('devices'), list) and bool(probe['devices']))
    if not report['passed']:
        report['error'] = probe.get('error', 'No input devices found; audio verification is incomplete')
    return report


class BuildAudit:
    """Write the environment, file inventory, logs, and gate results for every attempt."""

    def __init__(self, root: Path):
        self.root = root
        self.folder = root / '.agent/archive/builds' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        self.folder.mkdir(parents=True)
        revision = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root,
                                  capture_output=True, text=True, check=False)
        changes = subprocess.run(['git', 'status', '--porcelain'], cwd=root,
                                 capture_output=True, text=True, check=False)
        changes = subprocess.run(['git', 'status', '--porcelain'], cwd=root,
                                 capture_output=True, text=True, check=False)
        self.data = {
            'started_utc': datetime.now(timezone.utc).isoformat(), 'status': 'running',
            'command': sys.argv,
            'python': sys.version, 'prefix': sys.prefix, 'base_prefix': sys.base_prefix,
            'architecture': platform.machine(), 'git_commit': revision.stdout.strip(),
            'git_changes': changes.stdout.splitlines(),
            'git_changes': changes.stdout.splitlines(),
            'packages': sorted([{'name': package.metadata['Name'], 'version': package.version}
                                for package in metadata.distributions()], key=lambda item: item['name'].lower()),
            'specs': {path.name: file_hash(path) for path in root.glob('SKC_*.spec')},
            'source_inputs_sha256': {str(path.relative_to(root)): file_hash(path)
                                    for folder in ('app', 'tools') for path in (root / folder).rglob('*.py')
                                    if '__pycache__' not in path.parts},
        }
        self.save()

    def save(self) -> None:
        (self.folder / 'manifest.json').write_text(json.dumps(self.data, indent=2), encoding='utf-8')

    def __enter__(self):
        print(f'  Build audit: {self.folder.relative_to(self.root)}')
        return self

    def __exit__(self, kind, error, traceback):
        success = kind is None or (isinstance(error, SystemExit) and error.code in (0, None))
        self.data.update(status='passed' if success else 'failed',
                         finished_utc=datetime.now(timezone.utc).isoformat())
        if not success:
            self.data['error'] = f'{kind.__name__}: {error}'
        self.save()

    def inspect_binaries(self, dist: Path) -> None:
        from PyInstaller.archive.readers import CArchiveReader

        binaries = {}
        for name in ('SKC_translation.exe', 'SKC_setup.exe'):
            path = dist / name
            archive = CArchiveReader(str(path))
            natives = {member: hashlib.sha256(archive.extract(member)).hexdigest()
                       for member in archive.toc if member.lower().endswith(('.dll', '.pyd'))}
            binaries[name] = {'sha256': file_hash(path), 'bytes': path.stat().st_size,
                              'members': sorted(archive.toc), 'native_files_sha256': natives}
        self.data['binaries'] = binaries
        self.save()
        required = ('pyaudio/_portaudio.', 'pyaudio/portaudio.dll')
        names = [name.replace('\\', '/').lower()
                 for name in binaries['SKC_translation.exe']['native_files_sha256']]
        if any(not any(name.startswith(prefix) for name in names) for prefix in required):
            raise RuntimeError('Frozen PyAudio extension or paired portaudio.dll is missing')

    def verify_translation(self, dist: Path) -> None:
        work = self.root / '.agent/scratch/build-temp/runtime' / self.folder.name
        work.mkdir(parents=True)
        report = verify_audio_runtime(dist / 'SKC_translation.exe', work)
        self.data['frozen_audio_devices_clean_path'] = report
        self.save()
        if not report['passed']:
            raise RuntimeError(f"Frozen audio-device verification failed: {report.get('error')}")

    def record_distribution(self, dist: Path) -> None:
        # Record paths and hashes only; never read credential values into a report.
        self.data['distribution_files_sha256'] = {
            str(path.relative_to(dist)): file_hash(path) for path in dist.rglob('*')
            if path.is_file() and not path.name.startswith('.env')
        }
        self.save()
