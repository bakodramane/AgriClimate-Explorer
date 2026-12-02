import io
import stat
import zipfile

import pytest

from pipeline.archive import UnsafeArchiveError, inspect_zip, safe_extract
from pipeline.transforms.geography import build_crosswalk, classify, normalise_m49


def _zip(tmp_path, members, name="a.zip"):
    p = tmp_path / name
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as zf:
        for member, data in members:
            if isinstance(member, zipfile.ZipInfo):
                zf.writestr(member, data)
            else:
                zf.writestr(member, data)
    return p


def test_safe_extract_ok(tmp_path):
    z = _zip(tmp_path, [("data.csv", "a,b\n1,2\n"), ("flags.csv", "Flag,Description\n")])
    out = safe_extract(z, tmp_path / "out", members=["data.csv"])
    assert [p.name for p in out] == ["data.csv"]
    assert (tmp_path / "out" / "data.csv").read_text() == "a,b\n1,2\n"


@pytest.mark.parametrize("name", ["../evil.csv", "/abs.csv", "dir/../../evil.csv", "a\\..\\b.csv"])
def test_rejects_traversal(tmp_path, name):
    z = _zip(tmp_path, [(name, "x")])
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(z)


def test_rejects_executable_and_symlink(tmp_path):
    z = _zip(tmp_path, [("run.exe", "MZ")])
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(z)
    info = zipfile.ZipInfo("link.csv")
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    z2 = _zip(tmp_path, [(info, "/etc/passwd")], name="b.zip")
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(z2)


def test_rejects_zip_bomb_ratio(tmp_path):
    z = _zip(tmp_path, [("big.csv", "0" * 5_000_000)])
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(z)


def test_rejects_corrupted_archive(tmp_path):
    p = tmp_path / "bad.zip"
    p.write_bytes(b"PK\x03\x04 not really a zip")
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(p)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("d.csv", "a" * 1000 + "b" * 1000)
    data = bytearray(buf.getvalue())
    data[40] ^= 0xFF  # flip a byte in the compressed payload (after 30-byte header + name)
    p.write_bytes(bytes(data))
    with pytest.raises(UnsafeArchiveError):
        inspect_zip(p)


def test_missing_expected_member(tmp_path):
    z = _zip(tmp_path, [("data.csv", "x")])
    with pytest.raises(UnsafeArchiveError):
        safe_extract(z, tmp_path / "o", members=["data.csv", "flags.csv"])


def test_normalise_m49():
    assert normalise_m49("'004") == "004"
    assert normalise_m49("56") == "056"
    with pytest.raises(ValueError):
        normalise_m49("'ABC")


def test_classify_rules():
    assert classify("5000", "001", "World").kind == "aggregate"
    assert classify("351", "159", "China").kind == "aggregate"         # composite: avoid double counting
    assert classify("41", "156", "China, mainland").boundary_id == "156"
    assert classify("228", "810", "USSR").kind == "historical"
    r = classify("69", "254", "French Guiana")
    assert r.kind == "country" and r.boundary_id is None              # reported, not silently dropped
    assert classify("233", "854", "Burkina Faso").region == "Africa"


def test_crosswalk_reports_conflicts_and_unmatched():
    records, report = build_crosswalk([
        ("233", "'854", "Burkina Faso"),
        ("233", "'854", "Burkina Faso"),
        ("999", "'854", "Duplicate M49"),
        ("69", "'254", "French Guiana"),
    ])
    assert len(records) == 2
    assert report["conflicts"] and report["conflicts"][0]["m49"] == "854"
    assert report["countries_without_boundary"][0]["name"] == "French Guiana"
