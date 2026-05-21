#!/usr/bin/env python3
"""
Setup verification script for PDF Metadata Extractor
Run this to verify all dependencies and project structure are correct
"""

import sys
from pathlib import Path


def check_python_version():
    print("Checking Python version...")
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✓ Python {version.major}.{version.minor}.{version.micro} (OK)")
        return True
    else:
        print(f"✗ Python {version.major}.{version.minor}.{version.micro} (Need 3.8+)")
        return False


def check_dependencies():
    print("\nChecking dependencies...")
    required = [
        'fitz',
        'pdfplumber',
        'pandas',
        'openpyxl',
        'yaml',
        'tqdm'
    ]
    
    missing = []
    for module in required:
        try:
            __import__(module)
            print(f"✓ {module}")
        except ImportError:
            print(f"✗ {module} (missing)")
            missing.append(module)
    
    if missing:
        print(f"\nMissing dependencies: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    return True


def check_directories():
    print("\nChecking project structure...")
    base = Path(__file__).parent
    
    required_dirs = [
        'input',
        'output',
        'logs',
        'checkpoints',
        'config',
        'src/core',
        'src/output',
        'src/utils'
    ]
    
    all_exist = True
    for dir_path in required_dirs:
        full_path = base / dir_path
        if full_path.exists():
            print(f"✓ {dir_path}/")
        else:
            print(f"✗ {dir_path}/ (missing)")
            all_exist = False
    
    return all_exist


def check_config():
    print("\nChecking configuration...")
    config_file = Path(__file__).parent / 'config' / 'patterns.yaml'
    
    if config_file.exists():
        print(f"✓ config/patterns.yaml")
        return True
    else:
        print(f"✗ config/patterns.yaml (missing)")
        return False


def check_main_script():
    print("\nChecking main script...")
    main_file = Path(__file__).parent / 'main.py'
    
    if main_file.exists():
        print(f"✓ main.py")
        return True
    else:
        print(f"✗ main.py (missing)")
        return False


def main():
    print("=" * 60)
    print("PDF METADATA EXTRACTOR - SETUP VERIFICATION")
    print("=" * 60)
    
    checks = [
        check_python_version(),
        check_dependencies(),
        check_directories(),
        check_config(),
        check_main_script()
    ]
    
    print("\n" + "=" * 60)
    if all(checks):
        print("✓ ALL CHECKS PASSED")
        print("=" * 60)
        print("\nYou're ready to extract metadata!")
        print("\nQuick start:")
        print("  1. Copy PDF to input/")
        print("  2. Run: python main.py --input input/your_file.pdf")
        print("  3. Check output/ for results")
        return 0
    else:
        print("✗ SOME CHECKS FAILED")
        print("=" * 60)
        print("\nPlease fix the issues above before running the extractor.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
