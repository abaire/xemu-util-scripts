#!/usr/bin/env python3

# ruff: noqa: T201 `print` found
# ruff: noqa: S314 Using `xml` to parse untrusted data is known to be vulnerable to XML attacks; use `defusedxml` equivalents
# ruff: noqa: TRY300 Consider moving this statement to an `else` block
# ruff: noqa: BLE001 Do not catch blind exception: `Exception`

"""
Script to update CLion excludes in .idea/misc.xml based on compile_commands.json
"""

from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def load_compile_commands() -> list[str]:
    """Load and parse compile_commands.json to get all used files"""
    try:
        with open("compile_commands.json") as f:
            data = json.load(f)

        return [entry["file"] for entry in data if "file" in entry]

    except Exception as e:
        print(f"Error reading compile_commands.json: {e}")
        return []


def get_used_directories(used_files: list[str]) -> set[str]:
    """Get unique directory paths from used files"""
    directories = set()
    for file_path in used_files:
        dir_path = os.path.dirname(file_path)
        if dir_path:
            directories.add(dir_path + os.sep)

    return directories


def should_exclude_directory(directory, used_directories):
    """
    Determine if a directory should be excluded.
    Returns False if the directory or any of its subdirectories contain used files.
    """
    if not directory.endswith(os.sep):
        directory += os.sep

    return all(not used_dir.startswith(directory) for used_dir in used_directories)


def get_directories_to_exclude(root_dir: str, used_directories):
    """
    Get directories that should be excluded from the project.
    This approach walks the filesystem and uses early pruning.
    """

    unused_directories = set()

    for root, dirs, _ in os.walk(root_dir):
        current_dir = os.path.relpath(root, root_dir)
        if current_dir == ".":
            current_dir = ""

        if not should_exclude_directory(current_dir, used_directories):
            continue

        if current_dir:
            unused_directories.add(current_dir)
            dirs.clear()

    return unused_directories


def get_current_excludes():
    """Parse .idea/misc.xml and extract current exclude directories"""
    try:
        tree = ET.parse(".idea/misc.xml")
        root = tree.getroot()

        exclude_dirs = set()

        # Find the CidrRootsConfiguration component
        for component in root.findall(".//component"):
            if component.get("name") == "CidrRootsConfiguration":
                # Find excludeRoots
                exclude_roots = component.find(".//excludeRoots")
                if exclude_roots is not None:
                    for file_elem in exclude_roots.findall(".//file"):
                        path = file_elem.get("path")
                        if path and path.startswith("$PROJECT_DIR$/"):
                            # Extract directory part
                            dir_part = path[len("$PROJECT_DIR$/") :]
                            exclude_dirs.add(dir_part)

        return exclude_dirs

    except Exception as e:
        print(f"Error reading .idea/misc.xml: {e}")
        return set()


def update_excludes():
    """Main function to update excludes in .idea/misc.xml"""

    print("Loading compile_commands.json...")
    used_files = load_compile_commands()
    print(f"Found {len(used_files)} files in compilation")

    used_directories = get_used_directories(used_files)
    print(f"Found {len(used_directories)} unique directories used in compilation")

    root_dir = Path(__file__).absolute().parent
    # Get directories that are NOT used in compilation
    directories_to_exclude = get_directories_to_exclude(root_dir, used_directories)
    print(f"Found {len(directories_to_exclude)} directories that are NOT used in compilation")

    # Get current excludes from .idea/misc.xml
    current_excludes = get_current_excludes()
    print(f"Found {len(current_excludes)} directories currently excluded")

    # Calculate new excludes: all unused directories (we replace the entire list)
    new_excludes = directories_to_exclude
    print(f"Total excludes after update: {len(new_excludes)}")

    # Update .idea/misc.xml
    try:
        tree = ET.parse(".idea/misc.xml")
        root = tree.getroot()

        # Find the CidrRootsConfiguration component
        cidr_component = None
        for component in root.findall(".//component"):
            if component.get("name") == "CidrRootsConfiguration":
                cidr_component = component
                break

        if cidr_component is None:
            print("Error: Could not find CidrRootsConfiguration component in .idea/misc.xml")
            return False

        explicit_includes = set()
        source_roots = cidr_component.find(".//sourceRoots")
        if source_roots is not None:
            for file_elem in list(source_roots):
                explicit_includes.add(file_elem.get("path"))

        exclude_roots = cidr_component.find(".//excludeRoots")
        if exclude_roots is None:
            print("Error: Could not find excludeRoots in CidrRootsConfiguration")
            return False

        for file_elem in list(exclude_roots):
            exclude_roots.remove(file_elem)

        for directory in sorted(new_excludes):
            exclude_path = f"$PROJECT_DIR$/{directory}"
            if exclude_path in explicit_includes:
                continue
            file_elem = ET.SubElement(exclude_roots, "file")
            file_elem.set("path", exclude_path)

        print(f"Added {len(new_excludes)} exclude entries")

        ET.indent(tree, space="  ")
        tree.write(".idea/misc.xml", encoding="utf-8", xml_declaration=True)
        print("Updated .idea/misc.xml successfully")
        return True

    except Exception as e:
        print(f"Error updating .idea/misc.xml: {e}")
        return False


def main():
    """Main entry point"""
    print("CLion Exclude Updater (Correct Version with Early Pruning)")
    print("=" * 60)

    if not os.path.exists("compile_commands.json"):
        print("Error: compile_commands.json not found")
        return 1

    if not os.path.exists(".idea/misc.xml"):
        print("Error: .idea/misc.xml not found")
        return 1

    success = update_excludes()
    if success:
        print("Successfully updated CLion excludes!")
        return 0
    print("Failed to update CLion excludes")
    return 1


if __name__ == "__main__":
    sys.exit(main())
