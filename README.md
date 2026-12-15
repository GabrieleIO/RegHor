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

Una instal·lació nova crea un fitxer de dades sense jornades ni tasques d'exemple, amb un perfil administrador inicial i les categories base:

- **GNU/Linux:** `~/.local/share/reghor/reghor-dades.json` (o `$XDG_DATA_HOME/reghor/`)
- **Windows:** `%APPDATA%\RegHor\reghor-dades.json`

El fitxer es desa de manera atòmica. La configuració permet canviar-ne la ubicació, obrir-ne la carpeta i fusionar un altre JSON sense duplicar identificadors.

Les categories es poden crear, editar i arxivar des de Configuració. Les categories ja utilitzades s'arxiven per conservar l'historial. A la llista de tasques d'avui es pot seleccionar una entrada per editar-la, reprendre-la o esborrar-la. Els accessos Recents agrupen categoria i descripció i mostren el temps acumulat de totes les jornades.

La vista Calendari, situada abans d'Avui, mostra el mes actual amb els dies de la setmana. En seleccionar una data es poden consultar els temps treballat i imputat, afegir o editar la jornada i gestionar-ne les tasques. En eliminar una jornada també s'eliminen les tasques associades.

Les còpies automàtiques es desen a `Backups` al costat del fitxer de dades. Per defecte se'n conserven 7 diàries, 4 setmanals, 12 mensuals, 4 trimestrals i 3 anuals; Configuració permet ajustar aquests límits o desactivar un període amb 0. La pestanya Restauració permet seleccionar una còpia i, abans de recuperar-la, RegHor desa l'estat actual a `Backups/BeforeRestore`. Les còpies i les dades es conserven en desinstal·lar, per evitar pèrdues accidentals.

La vista Avui inclou un temporitzador Pomodoro configurable: focus, pausa curta, pausa llarga després de quatre blocs, avisos sonors i seguiment de la tasca activa. Les tasques també es poden pausar i reprendre mantenint una sola entrada i descomptant-ne els intervals de pausa. Els colors dels botons de jornada, tasques i Pomodoro indiquen l'estat; els botons de pausa parpellegen en vermell mentre estan pausats. Els accessos Recents filtren les tasques d'avui per categoria i descripció.

A Configuració es poden crear i editar empleats amb fotografia i resum del temps treballat. Eliminar un empleat també esborra definitivament les seves jornades i tasques; l'aplicació protegeix l'últim perfil actiu. L'adreça i l'aniversari es poden ometre del resum i no s'inclouen als informes. Les dades personals i les fotografies s'emmagatzemen sense xifrar al JSON local; protegeix l'accés al fitxer. La configuració permet triar formats de data i hora anglès, europeu o ISO. A Analítica, els períodes per exportar PDF inclouen dia, setmana, quinzena, mes, trimestre i any.

Les pàgines s'ajusten a la finestra i només mostren la barra de desplaçament quan cal. A «Tasques d'avui», els encapçalaments permeten ordenar les files per hora, tipus o durada. En desar un PDF es pot confirmar el desament i la sobreescriptura, i després obrir l'informe. Dreceres: `Ctrl+1` Avui, `Ctrl+2` Analítica, `Ctrl+3` Configuració, `Ctrl+4` Calendari i `Ctrl+Maj+P` pausa/reprèn el Pomodoro.

## Dependències del sistema

### Manjaro / Arch Linux

```bash
sudo pacman -S python tk
```

### Windows 11

Instal·la Python des de [python.org](https://www.python.org/downloads/windows/) amb Tcl/Tk habilitat.

## Crear executable i instal·lador

Els paquets s'han de crear al sistema operatiu de destinació; PyInstaller no és un compilador creuat.

### Instal·lador Windows

Instal·la [Inno Setup 6](https://jrsoftware.org/isinfo.php), obre PowerShell i executa:

```powershell
.\packaging\windows\build.ps1
```

L'instal·lador amb assistent i barra de progrés es crea a `dist/windows`. Ofereix una drecera opcional a l'escriptori i crea la drecera del menú Inici. El desinstal·lador manté el fitxer de dades i les còpies a `%APPDATA%\RegHor`.

### GNU/Linux (Manjaro / Arch)

```bash
sh packaging/linux/build.sh
```

El paquet `dist/RegHor-Linux-<arquitectura>.tar.gz` inclou l'aplicació i l'instal·lador gràfic amb barra de progrés. Extreu-lo i executa `RegHorInstaller`; crea les entrades del menú per obrir i desinstal·lar RegHor i ofereix una drecera opcional a l'escriptori. El desinstal·lador també mostra el progrés i conserva les dades per defecte; permet eliminar-les explícitament si ho demanes.

La instal·lació és per usuari i no requereix permisos d'administrador. Per instal·lar o desinstal·lar manualment, l'aplicació no depèn d'un gestor de paquets del sistema.

### Generar només l'executable

Instal·la PyInstaller dins de l'entorn virtual i genera l'executable al sistema operatiu actual:

```bash
python -m pip install pyinstaller
pyinstaller --noconsole --onefile --name RegHor app.py
```

- A Linux, l'executable queda a `dist/RegHor`.
- A Windows, queda a `dist/RegHor.exe`.

## Proves

```bash
python -m unittest discover -s tests
```
