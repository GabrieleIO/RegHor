import os
import locale
import shutil
import shlex
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk


INSTALL_DIR = Path.home() / ".local" / "opt" / "reghor"
XDG_DATA_DIR = Path(
    os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
)
APPLICATIONS_DIR = XDG_DATA_DIR / "applications"
DATA_DIR = Path(
    os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
) / "reghor"
DESKTOP_ENTRY = "reghor.desktop"
UNINSTALL_ENTRY = "reghor-uninstall.desktop"
TEXT = {
    "ca": {
        "install_title": "Instal·lació",
        "uninstall_title": "Desinstal·lació",
        "install_text": "Instal·la l'aplicació a {path}",
        "uninstall_text": "Desinstal·la l'aplicació de {path}",
        "desktop": "Crea una drecera a l'escriptori: {path}",
        "remove_data": "Eliminar també les dades i les còpies de seguretat",
        "install": "Instal·lar",
        "uninstall": "Desinstal·lar",
        "close": "Tancar",
        "finish": "Finalitzar",
        "installed": "RegHor s'ha instal·lat.",
        "uninstalled": "RegHor s'ha desinstal·lat.",
        "uninstall_confirm": "Vols desinstal·lar l'aplicació de {path}? Les dades es conservaran per defecte.",
        "data_confirm": "Vols eliminar totes les dades i còpies de seguretat de {path}? Aquesta acció no es pot desfer.",
        "copy": "Copiant {path}",
        "uninstaller": "Afegint el desinstal·lador",
        "menu": "Creant l'accés al menú d'aplicacions",
        "uninstall_menu": "Afegint l'accés per desinstal·lar",
        "shortcut": "Creant la drecera de l'escriptori",
        "skip_shortcut": "S'omet la drecera de l'escriptori",
        "dataset": "Preparant el conjunt de dades buit",
        "uninstall_name": "Desinstal·lar RegHor",
        "uninstall_comment": "Elimina RegHor d'aquest ordinador",
        "app_comment": "Registre horari i de tasques",
    },
    "es": {
        "install_title": "Instalación",
        "uninstall_title": "Desinstalación",
        "install_text": "Instalar la aplicación en {path}",
        "uninstall_text": "Desinstalar la aplicación de {path}",
        "desktop": "Crear acceso directo en el escritorio: {path}",
        "remove_data": "Eliminar también los datos y las copias de seguridad",
        "install": "Instalar",
        "uninstall": "Desinstalar",
        "close": "Cerrar",
        "finish": "Finalizar",
        "installed": "RegHor se ha instalado.",
        "uninstalled": "RegHor se ha desinstalado.",
        "uninstall_confirm": "¿Quieres desinstalar la aplicación de {path}? Los datos se conservarán por defecto.",
        "data_confirm": "¿Quieres eliminar todos los datos y copias de seguridad de {path}? Esta acción no se puede deshacer.",
        "copy": "Copiando {path}",
        "uninstaller": "Añadiendo el desinstalador",
        "menu": "Creando el acceso al menú de aplicaciones",
        "uninstall_menu": "Añadiendo el acceso para desinstalar",
        "shortcut": "Creando el acceso directo del escritorio",
        "skip_shortcut": "Se omite el acceso directo del escritorio",
        "dataset": "Preparando el conjunto de datos vacío",
        "uninstall_name": "Desinstalar RegHor",
        "uninstall_comment": "Eliminar RegHor de este equipo",
        "app_comment": "Registro horario y de tareas",
    },
}


def selected_language() -> str:
    system_language = locale.getlocale()[0] or os.environ.get("LANG", "")
    return "es" if system_language.lower().startswith("es") else "ca"


def bundle_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def desktop_dir() -> Path:
    configured = os.environ.get("XDG_DESKTOP_DIR")
    config = Path.home() / ".config" / "user-dirs.dirs"
    if not configured and config.is_file():
        for line in config.read_text(encoding="utf-8").splitlines():
            if line.startswith("XDG_DESKTOP_DIR="):
                configured = line.split("=", 1)[1].strip().strip('"')
                break
    if configured:
        return Path(configured.replace("$HOME", str(Path.home()))).expanduser()
    return Path.home() / "Desktop"


def desktop_quote(value: Path) -> str:
    escaped = (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("$", "\\$")
        .replace("%", "%%")
    )
    return f'"{escaped}"'


class Installer:
    def __init__(self, uninstall: bool = False):
        if not sys.platform.startswith("linux"):
            raise RuntimeError("The Linux installer can only run on GNU/Linux.")
        self.text = TEXT[selected_language()]
        self.uninstall = uninstall
        self.root = tk.Tk()
        self.root.title(
            "RegHor · "
            + self.text["uninstall_title" if uninstall else "install_title"]
        )
        self.root.geometry("520x310")
        self.root.resizable(False, False)
        self.root.columnconfigure(0, weight=1)
        ttk.Label(
            self.root,
            text="RegHor · GNU/Linux",
            font=("TkDefaultFont", 16, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(20, 6))
        self.status = ttk.Label(
            self.root,
            text=self.text["uninstall_text" if uninstall else "install_text"].format(
                path=INSTALL_DIR
            ),
            wraplength=470,
        )
        self.status.grid(row=1, column=0, sticky="w", padx=22, pady=(0, 12))
        self.desktop_shortcut = tk.BooleanVar(value=True)
        self.remove_data = tk.BooleanVar(value=False)
        if uninstall:
            ttk.Checkbutton(
                self.root,
                text=self.text["remove_data"],
                variable=self.remove_data,
            ).grid(row=2, column=0, sticky="w", padx=22, pady=(0, 10))
        else:
            ttk.Checkbutton(
                self.root,
                text=self.text["desktop"].format(path=desktop_dir()),
                variable=self.desktop_shortcut,
            ).grid(row=2, column=0, sticky="w", padx=22, pady=(0, 10))
        self.progress = ttk.Progressbar(
            self.root, mode="determinate", maximum=1, value=0
        )
        self.progress.grid(row=3, column=0, sticky="ew", padx=22, pady=(4, 8))
        self.detail = ttk.Label(self.root, text="")
        self.detail.grid(row=4, column=0, sticky="w", padx=22)
        buttons = ttk.Frame(self.root)
        buttons.grid(row=5, column=0, sticky="e", padx=22, pady=18)
        action_text = self.text["uninstall" if uninstall else "install"]
        self.action = ttk.Button(buttons, text=action_text, command=self.run)
        self.action.pack(side="left", padx=(0, 8))
        ttk.Button(
            buttons, text=self.text["close"], command=self.root.destroy
        ).pack(side="left")

    def advance(self, detail: str) -> None:
        self.progress["value"] = min(
            self.progress["value"] + 1, self.progress["maximum"]
        )
        self.detail.configure(text=detail)
        self.root.update_idletasks()

    def run(self) -> None:
        self.action.configure(state="disabled")
        try:
            if self.uninstall:
                if not self.remove_application():
                    self.action.configure(state="normal")
                    return
            else:
                self.install_application()
        except (OSError, RuntimeError) as error:
            self.status.configure(text=str(error))
            messagebox.showerror("RegHor", str(error), parent=self.root)
            self.action.configure(state="normal")
            return
        self.status.configure(
            text=self.text["uninstalled"] if self.uninstall else self.text["installed"]
        )
        self.action.configure(
            text=self.text["finish"], state="normal", command=self.root.destroy
        )

    def install_application(self) -> None:
        payload = bundle_dir() / "RegHor"
        executable = payload / "RegHor"
        if not executable.is_file():
            raise RuntimeError("The RegHor application files are missing from this package.")
        files = [item for item in payload.rglob("*") if item.is_file()]
        installer_file = Path(sys.executable) if getattr(sys, "frozen", False) else Path(__file__)
        data_source = bundle_dir() / "reghor-dades.json"
        total = len(files) + 5
        self.progress.configure(maximum=total, value=0)
        INSTALL_DIR.mkdir(parents=True, exist_ok=True)
        for source in files:
            relative = source.relative_to(payload)
            destination = INSTALL_DIR / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            self.advance(self.text["copy"].format(path=relative))
        if getattr(sys, "frozen", False):
            shutil.copy2(installer_file, INSTALL_DIR / "RegHorInstaller")
            uninstaller_command = (
                f"exec {shlex.quote(str(INSTALL_DIR / 'RegHorInstaller'))} --uninstall"
            )
        else:
            shutil.copy2(installer_file, INSTALL_DIR / "RegHorInstaller.py")
            uninstaller_command = (
                f"exec python3 {shlex.quote(str(INSTALL_DIR / 'RegHorInstaller.py'))} --uninstall"
            )
        self.advance(self.text["uninstaller"])
        uninstaller = INSTALL_DIR / "uninstall-reghor"
        uninstaller.write_text(
            "#!/bin/sh\n" + uninstaller_command + "\n", encoding="utf-8"
        )
        uninstaller.chmod(0o755)
        self.advance(self.text["menu"])
        APPLICATIONS_DIR.mkdir(parents=True, exist_ok=True)
        entry = self.desktop_entry(executable)
        (APPLICATIONS_DIR / DESKTOP_ENTRY).write_text(entry, encoding="utf-8")
        (APPLICATIONS_DIR / DESKTOP_ENTRY).chmod(0o755)
        uninstall_entry = self.uninstall_desktop_entry(
            INSTALL_DIR / "uninstall-reghor"
        )
        (APPLICATIONS_DIR / UNINSTALL_ENTRY).write_text(
            uninstall_entry, encoding="utf-8"
        )
        (APPLICATIONS_DIR / UNINSTALL_ENTRY).chmod(0o755)
        self.advance(self.text["uninstall_menu"])
        if self.desktop_shortcut.get():
            target = desktop_dir()
            target.mkdir(parents=True, exist_ok=True)
            shortcut = target / "RegHor.desktop"
            shortcut.write_text(entry, encoding="utf-8")
            shortcut.chmod(0o755)
        self.advance(
            self.text["shortcut"]
            if self.desktop_shortcut.get()
            else self.text["skip_shortcut"]
        )
        if data_source.is_file():
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            data_target = DATA_DIR / "reghor-dades.json"
            if not data_target.exists():
                shutil.copy2(data_source, data_target)
        self.advance(self.text["dataset"])

    def desktop_entry(self, executable: Path) -> str:
        return (
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=RegHor\n"
            f"Comment={self.text['app_comment']}\n"
            f"Exec={desktop_quote(executable)}\n"
            "Terminal=false\n"
            "Categories=Office;\n"
        )

    def uninstall_desktop_entry(self, uninstaller: Path) -> str:
        return (
            "[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={self.text['uninstall_name']}\n"
            f"Comment={self.text['uninstall_comment']}\n"
            f"Exec={desktop_quote(uninstaller)}\n"
            "Terminal=false\n"
            "Categories=Utility;\n"
        )

    def remove_application(self) -> bool:
        if not messagebox.askyesno(
            "RegHor",
            self.text["uninstall_confirm"].format(path=INSTALL_DIR),
            default="no",
            parent=self.root,
        ):
            return False
        delete_data = self.remove_data.get()
        if delete_data and not messagebox.askyesno(
            "RegHor",
            self.text["data_confirm"].format(path=DATA_DIR),
            default="no",
            parent=self.root,
        ):
            return False
        targets = [
            APPLICATIONS_DIR / DESKTOP_ENTRY,
            APPLICATIONS_DIR / UNINSTALL_ENTRY,
            desktop_dir() / "RegHor.desktop",
            INSTALL_DIR,
        ]
        if delete_data:
            targets.append(DATA_DIR)
        entries = []
        for target in targets:
            if target.is_dir() and not target.is_symlink():
                entries.extend(sorted(target.rglob("*"), key=lambda item: len(item.parts), reverse=True))
                entries.append(target)
            elif target.exists() or target.is_symlink():
                entries.append(target)
        self.progress.configure(maximum=max(1, len(entries)), value=0)
        for target in entries:
            if target.is_symlink() or target.is_file():
                target.unlink(missing_ok=True)
            elif target.is_dir():
                target.rmdir()
            self.advance(f"Removing {target.name}")
        return True


def main() -> None:
    uninstall = "--uninstall" in sys.argv[1:]
    Installer(uninstall=uninstall).root.mainloop()


if __name__ == "__main__":
    main()
