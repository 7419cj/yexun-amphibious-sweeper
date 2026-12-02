"""Reopen manufactured-format exports and validate dimensions and topology."""

from collections import Counter
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

import ezdxf
import fitz

from design import DESIGNS


FACES = struct.Struct("<12fH")


def mesh_from_stl(path):
    data = path.read_bytes()
    count, = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + FACES.size * count, path
    edges = Counter()
    oriented = Counter()
    vertices = set()
    volume = 0.0
    for triangle in FACES.iter_unpack(data[84:]):
        _, _, _, x0, y0, z0, x1, y1, z1, x2, y2, z2, _ = triangle
        vertices.update(((x0, y0, z0), (x1, y1, z1), (x2, y2, z2)))
        corners = ((x0, y0, z0), (x1, y1, z1), (x2, y2, z2))
        assert len(set(corners)) == 3, (path, triangle)
        for a, b in zip(corners, (*corners[1:], corners[0])):
            edges[tuple(sorted((a, b)))] += 1
            oriented[a, b] += 1
        volume += (x0 * (y1 * z2 - z1 * y2) + y0 * (z1 * x2 - x1 * z2) + z0 * (x1 * y2 - y1 * x2)) / 6
    assert all(n == 2 for n in edges.values()), (path, Counter(edges.values()))
    assert all(oriented[a, b] == oriented[b, a] == 1 for a, b in edges), path
    assert volume > 0, path
    sizes = [max(point[i] for point in vertices) - min(point[i] for point in vertices) for i in range(3)]
    return count, sizes, volume


def pdf(path, pages):
    with fitz.open(path) as doc:
        assert len(doc) == pages
        assert len(doc.get_toc()) == pages
        for page in doc:
            assert abs(page.rect.width * 25.4 / 72 - 420) < 0.1
            assert abs(page.rect.height * 25.4 / 72 - 297) < 0.1
            assert len(page.get_text()) > 100
            assert len(page.get_drawings()) > 10
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    x0, y0, x1, y1 = line["bbox"]
                    assert 28 <= x0 < x1 <= 1165 and 28 <= y0 < y1 <= 813, (path, page.number, line)
        return {"页数": len(doc), "可点击链接": sum(len(page.get_links()) for page in doc)}


def verify(folder):
    geometry = json.loads((folder / "geometry.json").read_text())
    checks = {}
    for key, design in zip(("F_1to1", "M_1to10"), DESIGNS):
        variant = folder / key
        result = geometry[key]
        manifest = {row["part"]: row for row in result["打印件"]}
        assert set(manifest) == {file.stem for file in (variant / "STL_mm").glob("*.stl")}
        for filename, row in manifest.items():
            count, sizes, volume = mesh_from_stl(variant / "STL_mm" / (filename + ".stl"))
            assert count == row["triangles"]
            assert all(abs(size - expected) < 0.009 for size, expected in zip(sizes, row["size_mm"]))
            assert all(size <= limit for size, limit in zip(sizes, design.print_box))
            assert abs(volume - row["volume_mm3"]) < 0.01 * volume + 0.1
        dxf = ezdxf.readfile(variant / "M01_接缝背衬条试片_mm.dxf")
        assert dxf.units == ezdxf.units.MM and not dxf.audit().errors
        assert len(dxf.modelspace().query("CIRCLE")) == 6
        checks[key] = {"PDF": pdf(variant / f"叶巡_{key}_模块试制图纸.pdf", 10),
                       "STL 单体闭合、定向与外接尺寸通过": len(manifest),
                       "DXF 毫米单位及孔数通过": True}
    summary = pdf(folder / "叶巡_双比例核对与GitHub调研.pdf", 2)
    assert summary["可点击链接"] == 7
    checks["调研与核对"] = summary
    checks["验证边界"] = "文件复读、三角网格与标称几何核对。实际强度、尺寸公差、密封、负载、传感器和充电性能待台架。"
    (folder / "文件核对.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2) + "\n")
    return checks


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])), ensure_ascii=False, indent=2))
    if len(sys.argv) > 2:
        with ZipFile(sys.argv[2]) as package:
            assert package.testzip() is None
