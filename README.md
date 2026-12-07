# RegHor

Registre horari i de tasques / Registro horario y de tareas.

Aplicació d'escriptori multiplataforma feta íntegrament en **Python** amb Tkinter/ttk. La interfície, els gràfics, els diàlegs i la persistència són Python natiu: no utilitza HTML, CSS, JavaScript, navegador ni servidor web.

## Executar

Cal Python 3.10 o posterior amb Tkinter. El PDF requereix ReportLab.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

La primera execució inicialitza el fitxer de dades amb dos perfils, cinc tipus de tasca i registres d'exemple dels darrers set dies:

- **GNU/Linux:** `~/.local/share/reghor/reghor-dades.json` (o `$XDG_DATA_HOME/reghor/`)
- **Windows:** `%APPDATA%\RegHor\reghor-dades.json`

El fitxer es desa de manera atòmica. La configuració permet canviar-ne la ubicació, obrir-ne la carpeta i fusionar un altre JSON sense duplicar identificadors.

Les categories es poden crear, editar i arxivar des de Configuració. Les categories ja utilitzades s'arxiven per conservar l'historial. A la llista de tasques d'avui es pot seleccionar una entrada per editar-la, reprendre-la o esborrar-la. Els accessos Recents agrupen categoria i descripció i mostren el temps acumulat de totes les jornades.

La vista Avui inclou un temporitzador Pomodoro configurable: focus, pausa curta, pausa llarga després de quatre blocs, avisos sonors i seguiment de la tasca activa. Els valors es desen al fitxer de dades. Els colors dels botons de jornada indiquen l'estat i el botó de pausa parpelleja en vermell fins que es reprèn. A Configuració es poden crear, editar i arxivar empleats, amb fotografia i resum del temps treballat i les tasques per categoria. L'adreça i l'aniversari es poden ometre del resum i no s'inclouen als informes. Les dades personals i les fotografies s'emmagatzemen sense xifrar al JSON local; protegeix l'accés al fitxer. Els empleats arxivats conserven les seves jornades i tasques.

Les pàgines de Configuració i Analítica es poden desplaçar sense moure el menú lateral. A «Tasques d'avui», els encapçalaments permeten ordenar les files per hora, tipus o durada. En desar un PDF es pot confirmar el desament i la sobreescriptura, i després obrir l'informe. Dreceres: `Ctrl+1` Avui, `Ctrl+2` Analítica, `Ctrl+3` Configuració i `Ctrl+Maj+P` pausa/reprèn el Pomodoro.

## Dependències del sistema

### Manjaro / Arch Linux

```bash
sudo pacman -S python tk
```

### Windows 11

Instal·la Python des de [python.org](https://www.python.org/downloads/windows/) amb Tcl/Tk habilitat.

## Crear executable

Instal·la PyInstaller dins de l'entorn virtual i genera l'executable a cada sistema operatiu:

```bash
python -m pip install pyinstaller
pyinstaller --noconsole --onefile --name RegHor app.py
```

- A Linux, l'executable queda a `dist/RegHor`. Es pot empaquetar en un paquet Arch o amb AppImage.
- A Windows, queda a `dist/RegHor.exe`. Es pot empaquetar en `.msi` amb WiX Toolset.

## Proves

```bash
python -m unittest discover -s tests
```
