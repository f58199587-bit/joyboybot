#!/usr/bin/env python3
"""
Script untuk auto-generate __all__ di __init__.py
Usage: python generate_all.py [path_to_init_file]
"""

import re
import sys
from pathlib import Path


def extract_imports(content):
    """Extract semua import names dari import statements"""
    imports = []

    # Split by lines dan process multi-line imports
    lines = content.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Check if line starts with from import
        if line.startswith("from .") and " import " in line:
            # Extract the import part
            import_statement = line

            # Check if multi-line (ends with comma or has opening parenthesis)
            if "(" in line:
                # Multi-line with parentheses - collect until closing parenthesis
                while ")" not in import_statement and i < len(lines) - 1:
                    i += 1
                    import_statement += " " + lines[i].strip()

            # Extract everything after 'import'
            import_part = import_statement.split(" import ", 1)[1]

            # Clean up
            import_part = import_part.replace("(", "").replace(")", "")
            import_part = import_part.replace("\\", "").replace("\n", " ")

            # Split by comma
            names = [name.strip() for name in import_part.split(",")]

            # Filter empty and comments
            names = [n for n in names if n and not n.startswith("#")]

            imports.extend(names)

        i += 1

    return imports


def generate_all_list(imports):
    """Generate __all__ list dari import names"""
    # Remove duplicates dan sort
    unique_imports = sorted(set(imports))

    # Generate __all__ string
    all_list = "__all__ = [\n"
    for name in unique_imports:
        all_list += f'    "{name}",\n'
    all_list += "]\n"

    return all_list


def update_init_file(file_path, dry_run=False, debug=False):
    """Update __init__.py dengan auto-generated __all__"""

    # Read file
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract imports
    imports = extract_imports(content)

    if not imports:
        print("❌ No imports found!")
        return False

    if debug:
        print("\n🔍 DEBUG - All detected imports:")
        for imp in sorted(imports):
            print(f"  - {imp}")
        print()

    print(f"✅ Found {len(imports)} imports")
    print(f"✅ Unique imports: {len(set(imports))}")

    # Generate new __all__
    new_all = generate_all_list(imports)

    # Find dan replace existing __all__
    all_pattern = r"__all__\s*=\s*\[[\s\S]*?\]"

    if re.search(all_pattern, content):
        # Replace existing __all__
        new_content = re.sub(all_pattern, new_all.strip(), content)
        action = "Updated"
    else:
        # Append __all__ di akhir file
        new_content = content.rstrip() + "\n\n" + new_all
        action = "Added"

    if dry_run:
        print("\n" + "=" * 50)
        print("DRY RUN - Generated __all__:")
        print("=" * 50)
        print(new_all)
        return True

    # Write back
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(new_content)

    print(f"\n✅ {action} __all__ in {file_path}")
    print("\n" + "=" * 50)
    print("Generated __all__:")
    print("=" * 50)
    print(new_all)

    return True


def main():
    """Main function"""
    # Check dry run flag
    dry_run = "--dry-run" in sys.argv or "-d" in sys.argv

    # Parse file paths
    file_paths = []

    # Get paths from arguments (exclude flags)
    args = [arg for arg in sys.argv[1:] if not arg.startswith("-")]

    if args:
        # Use provided paths
        file_paths = [Path(p) for p in args]
    else:
        # Default folders
        default_folders = ["src/helpers", "src/command", "src/core", "src/config", "src/database"]
        for folder in default_folders:
            init_file = Path(folder) / "__init__.py"
            if init_file.exists():
                file_paths.append(init_file)

    if not file_paths:
        print("❌ No __init__.py files found!")
        print(f"\nUsage: python {sys.argv[0]} [paths...] [--dry-run]")
        print("\nExamples:")
        print(f"  python {sys.argv[0]}  # Process helpers/ and command/")
        print(f"  python {sys.argv[0]} helpers/__init__.py")
        print(f"  python {sys.argv[0]} helpers/__init__.py command/__init__.py")
        print(f"  python {sys.argv[0]} --dry-run")
        sys.exit(1)

    if dry_run:
        print("🔍 DRY RUN MODE - No files will be modified\n")

    print(f"📦 Processing {len(file_paths)} file(s)...\n")

    all_success = True
    for file_path in file_paths:
        if not file_path.exists():
            print(f"❌ File not found: {file_path}\n")
            all_success = False
            continue

        print(f"📁 Processing: {file_path}")
        success = update_init_file(file_path, dry_run)

        if not success:
            all_success = False

        print()  # Empty line between files

    if all_success:
        print("✨ All done!")
    else:
        print("⚠️  Some files failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
