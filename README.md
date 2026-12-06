# RegHor

Registre horari i de tasques / Registro horario y de tareas.

Aplicació multiplataforma construïda amb **Python 3**, Flask, HTML5 i CSS, amb una finestra nativa mitjançant PyWebView i mode compatible al navegador.

## Preparació

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

La primera execució crea dades d'exemple i el fitxer JSON al directori natiu:

- **Linux:** `~/.local/share/RegHor/reghor-dades.json`
- **Windows:** `%APPDATA%\RegHor\reghor-dades.json`

Per executar només el servidor web: `flask --app app run`.

## Compilar

### GNU/Linux (Manjaro / Arch)

```bash
sudo pacman -S python gtk3 webkit2gtk
python -m pip install pyinstaller
pyinstaller --noconsole --onefile --add-data "templates:templates" --add-data "static:static" app.py
```

També es pot distribuir com a paquet local amb `makepkg` o generar un AppImage amb les eines habituals del vostre entorn.

### Windows 11

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt pyinstaller
pyinstaller --noconsole --onefile --add-data "templates;templates" --add-data "static;static" app.py
```

L'executable queda a `dist\app.exe`. Per crear un `.msi`, empaqueteu el `.exe` amb WiX Toolset o Inno Setup.
