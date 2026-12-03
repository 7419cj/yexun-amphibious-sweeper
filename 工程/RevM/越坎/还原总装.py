"""在本目录运行，按 SHA-256 校验并还原 Blender 试验总装。"""
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

root = Path(__file__).resolve().parent
expected = (root / '总装分卷' / 'sha256.txt').read_text().strip()
target = root / '叶巡_越坎试验.blend'
with NamedTemporaryFile(dir=root, delete=False) as out:
    temp = Path(out.name)
    digest = sha256()
    for part in sorted((root / '总装分卷').glob('part-*')):
        block = part.read_bytes()
        digest.update(block)
        out.write(block)
if digest.hexdigest() != expected:
    temp.unlink()
    raise SystemExit('总装分卷校验失败')
temp.replace(target)
print(target)
