"""Validate the tracked KiCad library and PCM metadata template."""

import argparse
import json
import struct
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.request import Request, urlopen

import jsonschema
import sexpdata

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_URL = "https://go.kicad.org/pcm/schemas/v2"
PACKAGE_ID = "com.github.anasmalas.pcb-edge-usb-c"
NICKNAME = "PCM_PCB_USBC"
VARIANTS = {f"PCBTypeC_{count}P": count for count in (10, 14, 24)}
SYMBOL_LIBRARY = Path("symbols/PCB_USBC.kicad_sym")
FOOTPRINT_LIBRARY = Path("footprints/PCB_USBC.pretty")
ICON = Path("resources/icon.png")
FOOTPRINTS = [FOOTPRINT_LIBRARY / f"{name}.kicad_mod" for name in VARIANTS]
PACKAGE_FILES = [SYMBOL_LIBRARY, *FOOTPRINTS, ICON]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_schema(path):
    if path:
        return json.loads(path.read_bytes())
    request = Request(SCHEMA_URL, headers={"User-Agent": "pcb-edge-usb-c/pcm-validator"})
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except OSError as exc:
        raise ValueError(
            f"Cannot download the official PCM v2 schema. Use --schema with a local copy. {exc}"
        ) from exc


def validate_metadata(metadata, schema, label):
    try:
        jsonschema.validate(metadata, schema)
    except jsonschema.ValidationError as exc:
        raise ValueError(f"{label} {exc.json_path}: {exc.message}") from exc


def children(node, key):
    tag = sexpdata.Symbol(key)
    return [
        item
        for item in node[1:]
        if isinstance(item, list) and item and isinstance(item[0], sexpdata.Symbol) and item[0] == tag
    ]


def read_kicad(path, expected_root):
    source = path.read_text(encoding="utf-8")
    try:
        forms = sexpdata.parse(source, nil=None, true=None, false=None)
    except (
        sexpdata.ExpectClosingBracket,
        sexpdata.ExpectNothing,
        sexpdata.ExpectSExp,
        AttributeError,
        IndexError,
        ValueError,
    ) as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: invalid KiCad S-expression ({exc})") from exc
    require(len(forms) == 1, f"{path.relative_to(ROOT)}: expected exactly one root S-expression")
    data = forms[0]
    require(
        isinstance(data, list)
        and data
        and isinstance(data[0], sexpdata.Symbol)
        and data[0] == sexpdata.Symbol(expected_root),
        f"{path.relative_to(ROOT)}: expected a {expected_root} expression",
    )
    versions = children(data, "version")
    require(
        len(versions) == 1 and len(versions[0]) == 2 and isinstance(versions[0][1], int),
        f"{path.relative_to(ROOT)}: missing or invalid KiCad format version",
    )
    return data


def string_at(node, index, label):
    require(len(node) > index and type(node[index]) is str, f"{label}: expected a quoted string")
    return node[index]


def check_names(actual, expected, label):
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    require(not (missing or unexpected), f"{label}: missing {missing}, unexpected {unexpected}")


def validate_sources():
    for path in PACKAGE_FILES:
        require((ROOT / path).is_file(), f"Missing package file {path.as_posix()}")

    for folder, pattern, expected in (
        ("symbols", "*.kicad_sym", [SYMBOL_LIBRARY]),
        ("footprints", "*.kicad_mod", FOOTPRINTS),
    ):
        actual = {path.relative_to(ROOT) for path in (ROOT / folder).rglob(pattern)}
        check_names(actual, set(expected), f"{folder} library files")

    library = read_kicad(ROOT / SYMBOL_LIBRARY, "kicad_symbol_lib")
    symbols = {}
    for symbol in children(library, "symbol"):
        name = string_at(symbol, 1, str(SYMBOL_LIBRARY))
        require(name not in symbols, f"{SYMBOL_LIBRARY}: duplicate symbol {name}")
        symbols[name] = symbol
    check_names(set(symbols), set(VARIANTS), "Symbol names")

    footprints = {}
    for path in FOOTPRINTS:
        footprint = read_kicad(ROOT / path, "footprint")
        name = string_at(footprint, 1, str(path))
        require(name not in footprints, f"{path}: duplicate footprint {name}")
        footprints[name] = path, footprint
    for name, (path, _) in footprints.items():
        require(name == path.stem, f"{path}: footprint name {name} must match the filename")

    for name, symbol in symbols.items():
        properties = {}
        for prop in children(symbol, "property"):
            key = string_at(prop, 1, name)
            require(key not in properties, f"{name}: duplicate property {key}")
            properties[key] = string_at(prop, 2, f"{name} {key}")
        target = f"{NICKNAME}:{name}"
        require(properties.get("Footprint") == target, f"{name}: set Footprint to {target}")
        require(properties.get("Reference") == "J", f"{name}: set Reference to J")
        filters = properties.get("ki_fp_filters", "").split()
        if filters:
            require(
                any(fnmatchcase(target if ":" in pattern else name, pattern) for pattern in filters),
                f"{name}: footprint filters do not match {target}",
            )

        pins = set()
        for unit in [symbol, *children(symbol, "symbol")]:
            for pin in children(unit, "pin"):
                numbers = children(pin, "number")
                require(len(numbers) == 1, f"{name}: each pin must have one number")
                number = string_at(numbers[0], 1, f"{name} pin number")
                require(number, f"{name}: empty pin number")
                pins.add(number)
        require(len(pins) == VARIANTS[name], f"{name}: expected {VARIANTS[name]} unique pin numbers")

        # Repeated pad numbers share the same schematic pin. Unnumbered pads have no pin mapping.
        path, footprint = footprints[name]
        pads = {string_at(pad, 1, str(path)) for pad in children(footprint, "pad")} - {""}
        check_names(pads, pins, f"{name} pads relative to symbol pins")

    icon = (ROOT / ICON).read_bytes()
    require(
        icon.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
        and 33 <= len(icon) <= 20_480
        and struct.unpack(">II", icon[16:24]) == (64, 64),
        f"{ICON}: expected a 64 × 64 PNG no larger than 20 KiB",
    )


def validate_project(schema):
    validate_sources()
    metadata = json.loads((ROOT / "metadata.json").read_bytes())
    validate_metadata(metadata, schema, "metadata.json")
    require(metadata.get("$schema") == SCHEMA_URL, "metadata.json: use the PCM v2 schema")
    require(metadata["identifier"] == PACKAGE_ID, f"metadata.json: expected identifier {PACKAGE_ID}")
    require(metadata["type"] == "library", "metadata.json: expected package type library")
    require(metadata["versions"] == [], "metadata.json: leave versions empty for tag-derived builds")
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, help="Use a local copy of the official PCM v2 schema")
    args = parser.parse_args()
    try:
        validate_project(load_schema(args.schema))
    except (OSError, ValueError, jsonschema.SchemaError) as exc:
        parser.exit(1, f"Validation failed: {exc}\n")
    print("Validated three KiCad symbols and footprints, icon, and PCM v2 metadata.")


if __name__ == "__main__":
    main()
