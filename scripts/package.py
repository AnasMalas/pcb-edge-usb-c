"""Build a KiCad PCM ZIP and its matching GitLab submission bundle."""

import argparse
import hashlib
import io
import json
import re
import stat
import tempfile
import zipfile
from pathlib import Path

import jsonschema

from validate import (
    ICON,
    PACKAGE_FILES,
    ROOT,
    load_schema,
    require,
    validate_metadata,
    validate_project,
)

MIN_KICAD = "10.0"
VERSION_TAG = re.compile(r"v(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,5})")


def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build_zip(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


def verify_zip(data, expected_files, label):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(
            sorted(archive.namelist()) == sorted(expected_files),
            f"{label}: wrong ZIP layout or duplicate entries",
        )
        bad_file = archive.testzip()
        require(bad_file is None, f"{label}: invalid CRC for {bad_file}")
        for name, expected in expected_files.items():
            require(archive.read(name) == expected, f"{label}: content mismatch for {name}")
        install_size = sum(entry.file_size for entry in archive.infolist())
        return install_size


def build_release(metadata, schema, tag, output_dir):
    version = tag[1:]
    version_entry = {"version": version, "status": "stable", "kicad_version": MIN_KICAD}
    embedded = {**metadata, "versions": [version_entry]}
    validate_metadata(embedded, schema, "Embedded metadata")

    package_name = f"pcb-edge-usb-c-{version}.zip"
    files = {path.as_posix(): (ROOT / path).read_bytes() for path in PACKAGE_FILES}
    files["metadata.json"] = json_bytes(embedded)
    package = build_zip(files)
    install_size = verify_zip(package, files, package_name)

    checksum = hashlib.sha256(package).hexdigest()
    homepage = metadata["resources"]["homepage"].rstrip("/")
    distribution_entry = {
        **version_entry,
        "download_url": f"{homepage}/releases/download/{tag}/{package_name}",
        "download_sha256": checksum,
        "download_size": len(package),
        "install_size": install_size,
    }
    distribution = {**metadata, "versions": [distribution_entry]}
    validate_metadata(distribution, schema, "Distribution metadata")
    package_dir = f"packages/{metadata['identifier']}"
    submission_files = {
        f"{package_dir}/metadata.json": json_bytes(distribution),
        f"{package_dir}/icon.png": files[ICON.as_posix()],
    }
    submission_name = f"pcm-submission-{version}.zip"
    submission = build_zip(submission_files)
    verify_zip(submission, submission_files, submission_name)

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as staging_dir:
        for name, data in ((package_name, package), (submission_name, submission)):
            staged = Path(staging_dir) / name
            staged.write_bytes(data)
            staged.replace(output_dir / name)
            print(f"Built {output_dir / name}")
    print(f"SHA-256 {checksum} ({len(package)} download bytes, {install_size} uncompressed bytes)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True, help="Release tag, for example v2.0.0")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--schema", type=Path, help="Use a local copy of the official PCM v2 schema")
    args = parser.parse_args()
    if not VERSION_TAG.fullmatch(args.tag):
        parser.error("--tag must be a stable version tag such as v2.0.0")
    try:
        schema = load_schema(args.schema)
        build_release(validate_project(schema), schema, args.tag, args.out_dir)
    except (OSError, ValueError, jsonschema.SchemaError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Packaging failed: {exc}\n")


if __name__ == "__main__":
    main()
