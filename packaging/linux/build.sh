#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"

python -m pip install -r requirements.txt pyinstaller
python packaging/write_default_data.py --output build/installer-data/reghor-dades.json
rm -rf build/linux/package build/linux/payload build/linux/app-work build/linux/installer-work
python -m PyInstaller --noconfirm --clean --windowed --onedir \
    --name RegHor --distpath build/linux/payload --workpath build/linux/app-work app.py
mkdir -p build/linux/package
cp -a build/linux/payload/RegHor build/linux/package/RegHor
cp build/installer-data/reghor-dades.json build/linux/package/reghor-dades.json
python -m PyInstaller --noconfirm --clean --onefile --windowed \
    --name RegHorInstaller --distpath build/linux/package \
    --workpath build/linux/installer-work packaging/linux/installer.py
mkdir -p dist
ARCH=$(uname -m)
tar -C build/linux/package -czf "$ROOT/dist/RegHor-Linux-${ARCH}.tar.gz" .
