import base64
import calendar
import io
import json
import os
import platform
import subprocess
import sys
import tkinter as tk
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import colorchooser
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

from reghor import (
    FILE_NAME,
    atomic_save,
    current_time,
    default_data_path,
    delete_task_type,
    delete_user,
    create_periodic_backups,
    list_backups,
    normalize_backup_retention,
    restore_backup,
    employee_summary,
    export_csv,
    export_pdf,
    format_date,
    format_time,
    load_data,
    merge_data,
    minutes_between,
    parse_date,
    parse_time,
    recent_task_groups,
    save_user_profile,
    save_task_type,
    set_user_active,
    seed_data,
    task_minutes,
    user_display_name,
    PomodoroTimer,
)

CALENDAR_MONTHS = {
    "ca": (
        "Gener", "Febrer", "Març", "Abril", "Maig", "Juny",
        "Juliol", "Agost", "Setembre", "Octubre", "Novembre", "Desembre",
    ),
    "es": (
        "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
        "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
    ),
}
CALENDAR_WEEKDAYS = {
    "ca": ("Dl", "Dt", "Dc", "Dj", "Dv", "Ds", "Dg"),
    "es": ("Lu", "Ma", "Mi", "Ju", "Vi", "Sá", "Do"),
}

LANG = {
    "ca": {
        "calendar": "Calendari", "today": "Avui",
        "analytics": "Analítica", "settings": "Configuració",
        "tasks_tab": "Tasques",
        "pomodoro_tab": "Pomodoro",
        "backups_tab": "Còpies",
        "about_title": "Sobre RegHor",
        "about_intro": "RegHor V1.5.11 és una aplicació d'escriptori per registrar la jornada laboral, organitzar tasques i mantenir el focus.",
        "about_purpose_title": "Propòsit",
        "about_purpose": "Ajuda a saber quan treballes, en què inverteixes el temps i com es reparteix la feina. Les dades es desen localment en un fitxer JSON que pots canviar o compartir.",
        "about_features_title": "Funcions principals",
        "about_features": "• Jornades i tasques: controla el temps efectiu, les pauses i les activitats; els colors dels botons indiquen l'estat i la pausa parpelleja en vermell. Les tasques es poden editar, reprendre o eliminar.\n• Usuaris i empleats: gestiona perfils amb fotografia i dades personals; l'adreça i l'aniversari es poden ocultar dels resums.\n• Categories i recents: organitza activitats i consulta el temps acumulat per categoria i descripció.\n• Analítica i informes: consulta gràfics per període o membre, ordena les tasques i exporta CSV/PDF amb llegenda de colors.\n• Temporitzador Pomodoro: alterna 25 minuts de focus amb pauses de 5 minuts; després de quatre cicles, fes una pausa llarga. Pots ajustar-ne la durada a Configuració.\n• Temps pendent: la vista Avui avisa del temps treballat que encara no s'ha imputat a cap tasca.\n• Dades i preferències: importa i fusiona JSON, canvia'n la ubicació, l'idioma o el tema.",
        "about_guide_title": "Guia ràpida",
        "about_guide": "1. Tria el perfil a Avui o a la barra d'Analítica.\n2. Inicia la jornada i després una tasca; quan acabis, finalitza la tasca i, al final del dia, la jornada.\n3. Per fer Pomodoro, inicia una tasca i prem «Iniciar focus». En acabar els 25 minuts, descansa; el temporitzador et guiarà en les pauses curtes i llargues.\n4. A «Tasques d'avui», selecciona una fila per editar-la, reprendre-la o eliminar-la. «Recents» mostra el temps acumulat.\n5. A «Calendari», selecciona un dia per consultar els temps treballat i imputat, i gestionar la jornada i les tasques.\n6. L'avís de temps pendent compara el temps treballat amb el temps imputat.\n7. A «Analítica», selecciona membre i període, ordena les tasques fent clic als encapçalaments i exporta CSV/PDF.\n8. A «Configuració», gestiona empleats, categories, Pomodoro i el fitxer de dades. Els empleats arxivats conserven l'historial.\nDreceres: Ctrl+1 Avui · Ctrl+2 Analítica · Ctrl+3 Configuració · Ctrl+4 Calendari · Ctrl+Maj+P pausa/reprèn Pomodoro.",
        "close": "Tancar",
        "person": "Persona", "start_date": "Inici", "end_date": "Fi",
        "csv_short": "CSV", "pdf_short": "PDF",
        "unassigned": "Temps sense assignar", "unassigned_warning": "Tens temps treballat pendent d'imputar.",
        "unassigned_complete": "Tot el temps treballat està imputat.",
        "pomodoro": "Temporitzador Pomodoro", "pomodoro_work": "Focus",
        "pomodoro_short_break": "Pausa curta", "pomodoro_long_break": "Pausa llarga",
        "pomodoro_idle": "Tria una tasca i inicia un bloc de focus.",
        "pomodoro_start": "Iniciar focus", "pomodoro_pause": "Pausa timer",
        "pomodoro_resume": "Reprendre timer", "pomodoro_reset": "Reiniciar",
        "pomodoro_need_task": "Inicia una tasca abans de començar el Pomodoro.",
        "invalid_dates": "Introdueix una data vàlida amb el format seleccionat.",
        "invalid_time_format": "Introdueix l’hora amb el format seleccionat.",
        "invalid_pomodoro_settings": "Els valors han de ser nombres entre 1 i 120.",
        "pomodoro_work_done": "Bloc completat. Descansa; el temporitzador ja ha iniciat la pausa.",
        "pomodoro_break_done": "Pausa completada. Quan estiguis a punt, inicia un nou bloc de focus.",
        "pomodoro_settings": "Cicles Pomodoro", "work_minutes": "Minuts de focus",
        "short_break_minutes": "Pausa curta (min)", "long_break_minutes": "Pausa llarga (min)",
        "cycles_long_break": "Blocs abans de pausa llarga",
        "timer_running": "Atura el temporitzador abans de canviar-ne la configuració.",
        "start_day": "Iniciar jornada", "pause": "Pausa", "resume": "Reprendre",
        "finish_day": "Finalitzar jornada", "worked": "Temps treballat",
        "assigned": "Temps imputat", "start_task": "Iniciar tasca",
        "finish_task": "Finalitzar tasca",
        "description": "Descripció", "tasks": "Tasques d'avui",
        "today_categories": "Categories", "task_pause": "Pausa tasca",
        "task_resume": "Reprendre tasca",
        "journey_paused_first": "Reprèn la jornada abans de reprendre la tasca.",
        "manual": "Afegir tasca manual", "edit": "Editar", "delete": "Eliminar",
        "type": "Tipus de tasca", "distribution": "Repartiment del dia",
        "period": "Període", "all_team": "Tot l'equip", "week": "Aquesta setmana",
        "fortnight": "Quinzenal", "month": "Aquest mes", "last_month": "Mes passat",
        "quarter": "Trimestral", "year": "Anual", "custom": "Personalitzat",
        "from": "Des de", "to": "Fins a", "hours": "Hores", "count": "Tasques",
        "percent": "Percentatge", "export_csv": "Exportar CSV", "export_pdf": "Informe PDF",
        "environment": "Entorn", "data_file": "Fitxer de dades",
        "change_file": "Canviar ubicació del fitxer .json",
        "open_folder": "Obrir carpeta", "import": "Fusionar / Importar .json",
        "language": "Idioma", "theme": "Aparença", "light": "Clar",
        "dark": "Fosc", "system": "Sistema", "save": "Desar",
        "cancel": "Cancel·lar", "start": "Inici", "end": "Fi",
        "description_label": "Descripció", "no_tasks": "Encara no hi ha tasques avui.",
        "choose_user": "Perfil", "quick": "Recents", "status_running": "Jornada en curs",
        "status_pause": "En pausa", "status_done": "Jornada finalitzada",
        "status_none": "Jornada no iniciada", "select_task": "Selecciona una tasca.",
        "confirm_delete": "Vols eliminar aquesta tasca?",
        "calendar_previous": "Mes anterior",
        "calendar_next": "Mes següent",
        "calendar_instructions": "Selecciona un dia per consultar o gestionar la jornada i les tasques. T: temps treballat · I: temps imputat.",
        "calendar_day_tasks": "Tasques del dia",
        "calendar_no_tasks": "Aquest dia encara no té tasques.",
        "calendar_no_day": "No hi ha cap jornada registrada per a aquest dia.",
        "calendar_active_day": "Finalitza la jornada des de «Avui» abans d'editar-la o eliminar-la.",
        "add_day": "Afegir jornada",
        "edit_day": "Editar jornada",
        "delete_day": "Eliminar jornada",
        "confirm_delete_day": "Vols eliminar la jornada del {date} i les seves {count} tasques? Aquesta acció no es pot desfer.",
        "date_conflict": "Ja hi ha una jornada registrada per a aquesta data.",
        "report_title_for": "Informe de registre horari de {name}",
        "categories": "Categories de tasques", "new_category": "Nova categoria",
        "edit_category": "Editar categoria", "delete_category": "Eliminar categoria",
        "name_ca": "Nom en català", "name_es": "Nom en castellà", "color": "Color",
        "category_used": "No es pot eliminar una categoria que ja té tasques registrades.",
        "last_category": "Cal mantenir com a mínim una categoria.",
        "confirm_delete_category": "Vols eliminar aquesta categoria?",
        "category_archived": "La categoria té registres associats i s'ha arxivat per conservar l'historial.",
        "category_deleted": "Categoria eliminada.",
        "file_saved": "Fitxer desat correctament.", "invalid_json": "El fitxer JSON no és vàlid.",
        "start_first": "Inicia la jornada abans de registrar tasques.",
        "task_active": "Finalitza la tasca actual abans de reprendre'n una altra.",
        "member": "Membre", "date": "Data", "time": "Hora",
        "employees": "Usuaris i empleats", "new_employee": "Nou empleat",
        "employee_privacy_notice": "Les dades personals i les fotografies es desen sense xifrar al fitxer JSON local. Protegeix-ne l'accés; ocultar-les al resum no les esborra del fitxer.",
        "legend": "Llegenda",
        "edit_employee": "Editar perfil", "delete_employee": "Eliminar",
        "restore_employee": "Restaurar", "first_name": "Nom",
        "surnames": "Cognoms", "address": "Adreça", "birthday": "Aniversari",
        "birthday_input": "Aniversari",
        "photo": "Fotografia", "choose_photo": "Triar fotografia",
        "clear_photo": "Treure fotografia",
        "show_address": "Mostrar adreça al resum", "show_birthday": "Mostrar aniversari al resum",
        "active": "Actiu", "archived": "Arxivat", "employee_summary": "Resum",
        "employee_status": "Estat",
        "summary_by_type": "Temps per categoria", "summary_tasks": "tasques",
        "summary_worked": "Temps treballat", "summary_hidden": "Dades personals ocultes",
        "confirm_archive_employee": "Arxivar aquest empleat? Es conservaran jornades i tasques.",
        "confirm_delete_employee": "Eliminar definitivament {name} i totes les seves jornades i tasques? Aquesta acció no es pot desfer.",
        "last_active_employee": "Cal mantenir com a mínim un empleat actiu.",
        "confirm_restore_employee": "Restaurar aquest empleat?",
        "date_time_format": "Format de data i hora",
        "report_period": "Període",
        "backup_settings": "Còpies de seguretat",
        "backup_folder": "Carpeta Backups",
        "backup_retention": "Còpies a conservar (0 desactiva el període)",
        "backup_daily": "Diàries",
        "backup_weekly": "Setmanals",
        "backup_monthly": "Mensuals",
        "backup_quarterly": "Trimestrals",
        "backup_yearly": "Anuals",
        "backup_before_restore": "Abans de restaurar",
        "save_backup_settings": "Desar retenció",
        "backup_settings_saved": "S'ha desat la configuració de còpies.",
        "invalid_backup_settings": "Introdueix nombres sencers entre 0 i 3650.",
        "restore_tab": "Restauració",
        "available_backups": "Còpies disponibles",
        "backup_period": "Període",
        "backup_date": "Còpia",
        "backup_modified": "Actualitzada",
        "refresh_backups": "Actualitzar llista",
        "restore_backup": "Restaurar còpia",
        "select_backup": "Selecciona una còpia per restaurar.",
        "confirm_restore_backup": "Vols substituir les dades actuals per la còpia {name}? Abans es crearà una còpia de seguretat de les dades actuals.",
        "backup_restored": "Còpia restaurada. Les dades anteriors s'han desat a Backups/BeforeRestore.",
        "backup_error": "No s'ha pogut crear o restaurar la còpia",
        "format_english": "Anglès (MM/DD/AAAA, 12 h)",
        "format_european": "Europeu (DD/MM/AAAA, 24 h)",
        "format_iso": "ISO (AAAA-MM-DD, 24 h)",
        "invalid_photo": "No s'ha pogut llegir la fotografia. Tria una imatge PNG, JPEG, GIF o WebP.",
        "photo_invalid_stored": "La fotografia desada no es pot llegir.",
        "open_pdf": "Vols obrir el PDF que s'acaba de crear?",
        "confirm_save_pdf": "Vols desar l'informe PDF en aquesta ubicació?",
        "confirm_overwrite_pdf": "El fitxer ja existeix. Vols sobreescriure'l?",
        "pdf_open_error": "No s'ha pogut obrir el PDF",
        "task_sort": "Prem el títol d'una columna per ordenar-la.",
    },
    "es": {
        "calendar": "Calendario", "today": "Hoy",
        "analytics": "Analítica", "settings": "Configuración",
        "tasks_tab": "Tareas",
        "pomodoro_tab": "Pomodoro",
        "backups_tab": "Copias",
        "about_title": "Acerca de RegHor",
        "about_intro": "RegHor V1.5.11 es una aplicación de escritorio para registrar la jornada laboral, organizar tareas y mantener la concentración.",
        "about_purpose_title": "Propósito",
        "about_purpose": "Ayuda a saber cuándo trabajas, en qué inviertes el tiempo y cómo se reparte el trabajo. Los datos se guardan localmente en un archivo JSON que puedes cambiar o compartir.",
        "about_features_title": "Funciones principales",
        "about_features": "• Jornadas y tareas: controla el tiempo efectivo, las pausas y las actividades; los colores de los botones indican el estado y la pausa parpadea en rojo. Las tareas se pueden editar, reanudar o eliminar.\n• Usuarios y empleados: gestiona perfiles con fotografía y datos personales; la dirección y el cumpleaños se pueden ocultar de los resúmenes.\n• Categorías y recientes: organiza actividades y consulta el tiempo acumulado por categoría y descripción.\n• Analítica e informes: consulta gráficos por periodo o miembro, ordena las tareas y exporta CSV/PDF con leyenda de colores.\n• Temporizador Pomodoro: alterna 25 minutos de concentración con pausas de 5 minutos; después de cuatro ciclos, haz una pausa larga. Puedes ajustar la duración en Configuración.\n• Tiempo pendiente: la vista Hoy avisa del tiempo trabajado que todavía no se ha imputado a ninguna tarea.\n• Datos y preferencias: importa y fusiona JSON, cambia su ubicación, el idioma o el tema.",
        "about_guide_title": "Guía rápida",
        "about_guide": "1. Elige el perfil en Hoy o en la barra de Analítica.\n2. Inicia la jornada y después una tarea; al terminar, finaliza la tarea y, al acabar el día, la jornada.\n3. Para usar Pomodoro, inicia una tarea y pulsa «Iniciar foco». Al terminar los 25 minutos, descansa; el temporizador te guiará con las pausas cortas y largas.\n4. En «Tareas de hoy», selecciona una fila para editarla, reanudarla o eliminarla. «Recientes» muestra el tiempo acumulado.\n5. En «Calendario», selecciona un día para consultar los tiempos trabajado e imputado y gestionar la jornada y las tareas.\n6. El aviso de tiempo pendiente compara el tiempo trabajado con el imputado.\n7. En «Analítica», selecciona miembro y periodo, ordena las tareas pulsando los encabezados y exporta CSV/PDF.\n8. En «Configuración», gestiona empleados, categorías, Pomodoro y el archivo de datos. Los empleados archivados conservan su historial.\nAtajos: Ctrl+1 Hoy · Ctrl+2 Analítica · Ctrl+3 Configuración · Ctrl+4 Calendario · Ctrl+Mayús+P pausa/reanuda Pomodoro.",
        "close": "Cerrar",
        "person": "Persona", "start_date": "Inicio", "end_date": "Fin",
        "csv_short": "CSV", "pdf_short": "PDF",
        "unassigned": "Tiempo sin asignar", "unassigned_warning": "Tienes tiempo trabajado pendiente de imputar.",
        "unassigned_complete": "Todo el tiempo trabajado está imputado.",
        "pomodoro": "Temporizador Pomodoro", "pomodoro_work": "Concentración",
        "pomodoro_short_break": "Pausa corta", "pomodoro_long_break": "Pausa larga",
        "pomodoro_idle": "Elige una tarea e inicia un bloque de concentración.",
        "pomodoro_start": "Iniciar concentración", "pomodoro_pause": "Pausar timer",
        "pomodoro_resume": "Reanudar timer", "pomodoro_reset": "Reiniciar",
        "pomodoro_need_task": "Inicia una tarea antes de empezar el Pomodoro.",
        "invalid_dates": "Introduce una fecha válida con el formato seleccionado.",
        "invalid_time_format": "Introduce la hora con el formato seleccionado.",
        "invalid_pomodoro_settings": "Los valores deben ser números entre 1 y 120.",
        "pomodoro_work_done": "Bloque completado. Descansa; el temporizador ya ha iniciado la pausa.",
        "pomodoro_break_done": "Pausa completada. Cuando estés listo, inicia un nuevo bloque de concentración.",
        "pomodoro_settings": "Ciclos Pomodoro", "work_minutes": "Minutos de concentración",
        "short_break_minutes": "Pausa corta (min)", "long_break_minutes": "Pausa larga (min)",
        "cycles_long_break": "Bloques antes de pausa larga",
        "timer_running": "Detén el temporizador antes de cambiar su configuración.",
        "start_day": "Iniciar jornada", "pause": "Pausa", "resume": "Reanudar",
        "finish_day": "Finalizar jornada", "worked": "Tiempo trabajado",
        "assigned": "Tiempo imputado", "start_task": "Iniciar tarea",
        "finish_task": "Finalizar tarea",
        "description": "Descripción", "tasks": "Tareas de hoy",
        "today_categories": "Categorías", "task_pause": "Pausar tarea",
        "task_resume": "Reanudar tarea",
        "journey_paused_first": "Reanuda la jornada antes de reanudar la tarea.",
        "manual": "Añadir tarea manual", "edit": "Editar", "delete": "Eliminar",
        "type": "Tipo de tarea", "distribution": "Distribución del día",
        "period": "Periodo", "all_team": "Todo el equipo", "week": "Esta semana",
        "fortnight": "Quincenal", "month": "Este mes", "last_month": "Mes pasado",
        "quarter": "Trimestral", "year": "Anual", "custom": "Personalizado",
        "from": "Desde", "to": "Hasta", "hours": "Horas", "count": "Tareas",
        "percent": "Porcentaje", "export_csv": "Exportar CSV", "export_pdf": "Informe PDF",
        "environment": "Entorno", "data_file": "Archivo de datos",
        "change_file": "Cambiar ubicación del archivo .json",
        "open_folder": "Abrir carpeta", "import": "Fusionar / Importar .json",
        "language": "Idioma", "theme": "Apariencia", "light": "Claro",
        "dark": "Oscuro", "system": "Sistema", "save": "Guardar",
        "cancel": "Cancelar", "start": "Inicio", "end": "Fin",
        "description_label": "Descripción", "no_tasks": "Todavía no hay tareas hoy.",
        "choose_user": "Perfil", "quick": "Recientes", "status_running": "Jornada en curso",
        "status_pause": "En pausa", "status_done": "Jornada finalizada",
        "status_none": "Jornada no iniciada", "select_task": "Selecciona una tarea.",
        "confirm_delete": "¿Quieres eliminar esta tarea?",
        "calendar_previous": "Mes anterior",
        "calendar_next": "Mes siguiente",
        "calendar_instructions": "Selecciona un día para consultar o gestionar la jornada y las tareas. T: tiempo trabajado · I: tiempo imputado.",
        "calendar_day_tasks": "Tareas del día",
        "calendar_no_tasks": "Este día todavía no tiene tareas.",
        "calendar_no_day": "No hay ninguna jornada registrada para este día.",
        "calendar_active_day": "Finaliza la jornada desde «Hoy» antes de editarla o eliminarla.",
        "add_day": "Añadir jornada",
        "edit_day": "Editar jornada",
        "delete_day": "Eliminar jornada",
        "confirm_delete_day": "¿Quieres eliminar la jornada del {date} y sus {count} tareas? Esta acción no se puede deshacer.",
        "date_conflict": "Ya hay una jornada registrada para esta fecha.",
        "report_title_for": "Informe de registro horario de {name}",
        "categories": "Categorías de tareas", "new_category": "Nueva categoría",
        "edit_category": "Editar categoría", "delete_category": "Eliminar categoría",
        "name_ca": "Nombre en catalán", "name_es": "Nombre en castellano", "color": "Color",
        "category_used": "No se puede eliminar una categoría que ya tiene tareas registradas.",
        "last_category": "Debe mantenerse al menos una categoría.",
        "confirm_delete_category": "¿Quieres eliminar esta categoría?",
        "category_archived": "La categoría tiene registros asociados y se ha archivado para conservar el historial.",
        "category_deleted": "Categoría eliminada.",
        "file_saved": "Archivo guardado correctamente.", "invalid_json": "El archivo JSON no es válido.",
        "start_first": "Inicia la jornada antes de registrar tareas.",
        "task_active": "Finaliza la tarea actual antes de reanudar otra.",
        "member": "Miembro", "date": "Fecha", "time": "Hora",
        "employees": "Usuarios y empleados", "new_employee": "Nuevo empleado",
        "employee_privacy_notice": "Los datos personales y las fotografías se guardan sin cifrar en el archivo JSON local. Protege su acceso; ocultarlos del resumen no los elimina del archivo.",
        "legend": "Leyenda",
        "edit_employee": "Editar perfil", "delete_employee": "Eliminar",
        "restore_employee": "Restaurar", "first_name": "Nombre",
        "surnames": "Apellidos", "address": "Dirección", "birthday": "Cumpleaños",
        "birthday_input": "Cumpleaños",
        "photo": "Fotografía", "choose_photo": "Elegir fotografía",
        "clear_photo": "Quitar fotografía",
        "show_address": "Mostrar dirección en el resumen", "show_birthday": "Mostrar cumpleaños en el resumen",
        "active": "Activo", "archived": "Archivado", "employee_summary": "Resumen",
        "employee_status": "Estado",
        "summary_by_type": "Tiempo por categoría", "summary_tasks": "tareas",
        "summary_worked": "Tiempo trabajado", "summary_hidden": "Datos personales ocultos",
        "confirm_archive_employee": "¿Archivar este empleado? Se conservarán jornadas y tareas.",
        "confirm_delete_employee": "¿Eliminar definitivamente a {name} y todas sus jornadas y tareas? Esta acción no se puede deshacer.",
        "last_active_employee": "Debe mantenerse al menos un empleado activo.",
        "confirm_restore_employee": "¿Restaurar este empleado?",
        "date_time_format": "Formato de fecha y hora",
        "report_period": "Periodo",
        "backup_settings": "Copias de seguridad",
        "backup_folder": "Carpeta Backups",
        "backup_retention": "Copias que conservar (0 desactiva el periodo)",
        "backup_daily": "Diarias",
        "backup_weekly": "Semanales",
        "backup_monthly": "Mensuales",
        "backup_quarterly": "Trimestrales",
        "backup_yearly": "Anuales",
        "backup_before_restore": "Antes de restaurar",
        "save_backup_settings": "Guardar retención",
        "backup_settings_saved": "Se ha guardado la configuración de copias.",
        "invalid_backup_settings": "Introduce números enteros entre 0 y 3650.",
        "restore_tab": "Restauración",
        "available_backups": "Copias disponibles",
        "backup_period": "Periodo",
        "backup_date": "Copia",
        "backup_modified": "Actualizada",
        "refresh_backups": "Actualizar lista",
        "restore_backup": "Restaurar copia",
        "select_backup": "Selecciona una copia para restaurar.",
        "confirm_restore_backup": "¿Quieres sustituir los datos actuales por la copia {name}? Antes se creará una copia de seguridad de los datos actuales.",
        "backup_restored": "Copia restaurada. Los datos anteriores se guardaron en Backups/BeforeRestore.",
        "backup_error": "No se pudo crear o restaurar la copia",
        "format_english": "Inglés (MM/DD/AAAA, 12 h)",
        "format_european": "Europeo (DD/MM/AAAA, 24 h)",
        "format_iso": "ISO (AAAA-MM-DD, 24 h)",
        "invalid_photo": "No se pudo leer la fotografía. Elige una imagen PNG, JPEG, GIF o WebP.",
        "photo_invalid_stored": "No se puede leer la fotografía guardada.",
        "open_pdf": "¿Quieres abrir el PDF que se acaba de crear?",
        "confirm_save_pdf": "¿Quieres guardar el informe PDF en esta ubicación?",
        "confirm_overwrite_pdf": "El archivo ya existe. ¿Quieres sobrescribirlo?",
        "pdf_open_error": "No se pudo abrir el PDF",
        "task_sort": "Pulsa el título de una columna para ordenarla.",
    },
}

COLORS = {
    "light": {
        "window": "#f4f6fb", "surface": "#ffffff", "sidebar": "#111827",
        "text": "#172033", "muted": "#8791a2", "border": "#e4e8ef",
        "accent": "#6857df", "accent_text": "#ffffff", "soft": "#eef0fb",
        "danger": "#c94b50", "success": "#1b9a67", "canvas": "#ffffff",
    },
    "dark": {
        "window": "#0d1320", "surface": "#151d2b", "sidebar": "#111827",
        "text": "#e7ebf2", "muted": "#9aa4b5", "border": "#30394b",
        "accent": "#8175ef", "accent_text": "#ffffff", "soft": "#242b40",
        "danger": "#f0787d", "success": "#42c891", "canvas": "#151d2b",
    },
}


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def format_duration(minutes: int) -> str:
    return f"{minutes // 60} h {minutes % 60:02d} mn"


class RegHorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.path = default_data_path()
        self.data = load_data(self.path)
        if not self.path.exists():
            atomic_save(self.data, self.path)
        if not isinstance(self.data.get("preferencies"), dict):
            self.data["preferencies"] = {}
        self.backup_retention = normalize_backup_retention(
            self.data["preferencies"].get("backupRetention")
        )
        self.data["preferencies"]["backupRetention"] = dict(self.backup_retention)
        self.date_time_format = self.data["preferencies"].get(
            "dateTimeFormat", "european"
        )
        if self.date_time_format not in ("english", "european", "iso"):
            self.date_time_format = "european"
        self.data.setdefault(
            "configuracioPomodoro",
            {
                "treballMinuts": 25,
                "pausaCurtaMinuts": 5,
                "pausaLlargaMinuts": 15,
                "ciclesAbansPausaLlarga": 4,
            },
        )
        self.pomodoro_config = self.data["configuracioPomodoro"]
        self.pomodoro = PomodoroTimer(
            work_minutes=self.pomodoro_config.get("treballMinuts", 25),
            short_break_minutes=self.pomodoro_config.get("pausaCurtaMinuts", 5),
            long_break_minutes=self.pomodoro_config.get("pausaLlargaMinuts", 15),
            cycles_before_long_break=self.pomodoro_config.get("ciclesAbansPausaLlarga", 4),
        )
        self.pomodoro_task_id = None
        self.pomodoro_task_template = None
        self.description_is_placeholder = False
        self.language = "ca"
        self.theme = "system"
        self.dark = False
        self.current_user_id = next(
            (user["id"] for user in self.data["usuaris"] if user.get("actiu")),
            self.data["usuaris"][0]["id"],
        )
        self.selected_type_id = self.data["tipusTasques"][0]["id"]
        self.recent_filter = None
        self.view = "today"
        self.calendar_month = date.today().replace(day=1)
        self.selected_calendar_date = date.today()
        self.last_calendar_refresh_minute = None
        self.period_key = "today"
        self.task_sort_column = None
        self.task_sort_descending = False
        self.journey_visual_state = None
        self.pause_blink_after_id = None
        self.pause_blink_phase = False
        self.task_visual_state = None
        self.task_pause_visual_state = None
        self.task_pause_blink_after_id = None
        self.task_pause_blink_phase = False
        self.pomodoro_visual_state = None
        self.pomodoro_pause_blink_after_id = None
        self.pomodoro_pause_blink_phase = False
        self.last_dynamic_refresh_minute = None
        self.heading_labels = {}
        self.section_labels = []
        self.analytics_user_by_label = {}
        self.root.title("RegHor · Registre horari i de tasques")
        self.root.geometry("1220x820")
        self.root.minsize(760, 620)
        self._maximize_main_window()
        self.style = ttk.Style(self.root)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")
        self._build_shell()
        self.root.bind_all("<Control-Key-1>", lambda _event: self.show_view("today"))
        self.root.bind_all("<Control-Key-2>", lambda _event: self.show_view("analytics"))
        self.root.bind_all("<Control-Key-3>", lambda _event: self.show_view("settings"))
        self.root.bind_all("<Control-Key-4>", lambda _event: self.show_view("calendar"))
        self.root.bind_all("<Control-Shift-Key-P>", lambda _event: self.toggle_pomodoro_pause())
        self.apply_theme()
        self.refresh()
        self.tick()
        self._create_periodic_backups()

    def tr(self, key: str) -> str:
        return LANG[self.language].get(key, key)

    def _maximize_main_window(self) -> None:
        if platform.system() == "Windows":
            try:
                self.root.state("zoomed")
                return
            except tk.TclError:
                pass
        else:
            try:
                self.root.attributes("-zoomed", True)
                self.root.update_idletasks()
                if self.root.attributes("-zoomed"):
                    return
            except tk.TclError:
                pass
        width = self.root.winfo_screenwidth()
        height = max(self.root.minsize()[1], self.root.winfo_screenheight() - 80)
        self.root.geometry(f"{width}x{height}+0+0")

    @property
    def palette(self) -> dict:
        return COLORS["dark" if self.dark else "light"]

    @property
    def user(self) -> dict:
        return next(
            (item for item in self.data["usuaris"] if item["id"] == self.current_user_id),
            self.data["usuaris"][0],
        )

    def _build_shell(self) -> None:
        self.shell = tk.Frame(self.root)
        self.shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(self.shell, width=205)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.nav_buttons = {}
        self.nav_host = tk.Frame(self.sidebar, bg="#111827")
        self.nav_host.pack(fill="x", padx=9, pady=(22, 0))
        self.brand_button = tk.Button(
            self.nav_host,
            text="  ◆  RegHor V1.5.11",
            anchor="w",
            relief="flat",
            borderwidth=0,
            padx=13,
            pady=13,
            bg="#283247",
            fg="white",
            activebackground="#36445f",
            activeforeground="white",
            font=("TkDefaultFont", 11, "bold"),
            command=self.show_about,
        )
        self.brand_button.pack(fill="x", pady=(0, 15))
        for key in ("calendar", "today", "analytics", "settings"):
            button = tk.Button(
                self.nav_host, text="", anchor="w", relief="flat", borderwidth=0,
                padx=13, pady=11, command=lambda name=key: self.show_view(name),
            )
            button.pack(fill="x", pady=3)
            self.nav_buttons[key] = button
        self.work_area = tk.Frame(self.shell)
        self.work_area.pack(side="left", fill="both", expand=True)
        self.pages = tk.Frame(self.work_area)
        self.pages.pack(fill="both", expand=True)
        self.page_frames = {}
        self.page_contents = {}
        self.page_canvases = {}
        for name in ("calendar", "today", "analytics", "settings"):
            container, content, canvas = self._create_scroll_page(self.pages)
            self.page_frames[name] = container
            self.page_contents[name] = content
            self.page_canvases[name] = canvas
        self._build_today_page()
        self._build_calendar_page()
        self._build_analytics_page()
        self._build_settings_page()
        self.show_view("today")

    def _create_scroll_page(self, parent):
        container = tk.Frame(parent)
        canvas = tk.Canvas(container, borderwidth=0, highlightthickness=0)
        content = tk.Frame(canvas)
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.pack(side="left", fill="both", expand=True)

        def update_scroll_region(_event=None) -> None:
            bounds = canvas.bbox("all")
            canvas.configure(scrollregion=bounds)

        content.bind(
            "<Configure>",
            update_scroll_region,
        )
        canvas.bind(
            "<Configure>",
            lambda event, target=canvas, item=window_id: target.itemconfigure(
                item, width=event.width
            ),
        )
        canvas.bind(
            "<Enter>",
            lambda _event, target=canvas: self._bind_mousewheel(target),
        )
        canvas.bind("<Leave>", lambda _event: self._unbind_mousewheel())
        return container, content, canvas

    def _bind_widget_scrolling(self, widget) -> None:
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(
                sequence,
                lambda event, target=widget: self._scroll_widget(target, event),
            )

    @staticmethod
    def _scroll_widget(widget, event):
        if getattr(event, "num", None) == 4:
            amount = -1
        elif getattr(event, "num", None) == 5:
            amount = 1
        else:
            amount = -1 if event.delta > 0 else 1
        widget.yview_scroll(amount, "units")
        return "break"

    def _bind_mousewheel(self, canvas) -> None:
        self.root.bind_all(
            "<MouseWheel>",
            lambda event: canvas.yview_scroll(int(-event.delta / 120), "units"),
        )
        self.root.bind_all(
            "<Button-4>", lambda _event: canvas.yview_scroll(-1, "units")
        )
        self.root.bind_all(
            "<Button-5>", lambda _event: canvas.yview_scroll(1, "units")
        )

    def _unbind_mousewheel(self) -> None:
        self.root.unbind_all("<MouseWheel>")
        self.root.unbind_all("<Button-4>")
        self.root.unbind_all("<Button-5>")

    def _build_today_page(self) -> None:
        page = self.page_contents["today"]
        self._page_heading(page, "today")
        journey = self._card(page)
        journey.pack(fill="x", padx=25, pady=(2, 13))
        journey.grid_columnconfigure(0, weight=2)
        journey.grid_columnconfigure(1, weight=1)
        journey.grid_columnconfigure(2, weight=1)
        journey.grid_columnconfigure(3, weight=3)
        self.profile_label = ttk.Label(journey, text="", style="CardTitle.TLabel")
        self.profile_label.grid(row=0, column=0, sticky="w", padx=17, pady=(11, 0))
        self.profile_var = tk.StringVar()
        self.profile_box = ttk.Combobox(
            journey, textvariable=self.profile_var, state="readonly", width=19
        )
        self.profile_box.grid(row=1, column=0, sticky="w", padx=17, pady=(2, 0))
        self.profile_box.bind("<<ComboboxSelected>>", self.on_profile_change)
        self.journey_status = ttk.Label(journey, text="", style="CardTitle.TLabel")
        self.journey_status.grid(row=2, column=0, sticky="w", padx=17, pady=(3, 0))
        self.journey_time = ttk.Label(journey, text="", style="Muted.TLabel")
        self.journey_time.grid(row=3, column=0, sticky="w", padx=17, pady=(0, 8))
        self.worked_value = self._metric(journey, "worked", 1)
        self.assigned_value = self._metric(journey, "assigned", 2)
        self.worked_value.master.grid_configure(rowspan=4)
        self.assigned_value.master.grid_configure(rowspan=4)
        actions = tk.Frame(journey)
        actions.grid(row=0, column=3, rowspan=4, sticky="e", padx=12)
        self.journey_toggle_button = ttk.Button(
            actions,
            text="",
            style="JourneyToggle.TButton",
            command=self.toggle_journey,
        )
        self.journey_toggle_button.pack(side="left", padx=3)
        self.pause_button = ttk.Button(
            actions, text="", style="JourneyPause.TButton", command=self.toggle_pause
        )
        self.pause_button.pack(side="left", padx=3)

        quick = self._card(page)
        quick.pack(fill="x", padx=25, pady=(0, 13))
        self._section_heading(quick, "today_categories")
        self.type_picker = tk.Frame(quick)
        self.type_picker.pack(fill="x", padx=12, pady=(12, 4))
        task_input = tk.Frame(quick)
        task_input.pack(fill="x", padx=12, pady=7)
        self.description_var = tk.StringVar()
        self.description_entry = ttk.Entry(task_input, textvariable=self.description_var)
        self.description_entry.configure(style="Placeholder.TEntry")
        self.description_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.description_entry.bind("<Return>", lambda _event: self.toggle_task())
        self.description_entry.bind("<FocusIn>", self._clear_description_placeholder)
        self.description_entry.bind("<FocusOut>", self._restore_description_placeholder)
        self.task_toggle_button = ttk.Button(
            task_input,
            text="",
            style="TaskToggle.TButton",
            command=self.toggle_task,
        )
        self.task_toggle_button.pack(side="left", padx=(0, 6))
        self.task_pause_button = ttk.Button(
            task_input, text="", style="TaskPause.TButton",
            command=self.toggle_task_pause,
        )
        self.task_pause_button.pack(side="left", padx=(0, 6))
        self.recent_frame = tk.Frame(quick)
        self.recent_frame.pack(fill="x", padx=12, pady=(2, 10))
        self.unassigned_label = ttk.Label(quick, text="", style="Muted.TLabel")
        self.unassigned_label.pack(anchor="w", padx=16, pady=(0, 8))

        pomodoro_card = self._card(page)
        pomodoro_card.pack(fill="x", padx=25, pady=(0, 13))
        pomodoro_row = tk.Frame(pomodoro_card)
        pomodoro_row.pack(fill="x", padx=14, pady=10)
        self.pomodoro_title = ttk.Label(
            pomodoro_row, text="", style="CardTitle.TLabel"
        )
        self.pomodoro_title.pack(anchor="w")
        pomodoro_controls = tk.Frame(pomodoro_row)
        pomodoro_controls.pack(fill="x", pady=(6, 0))
        self.pomodoro_status = ttk.Label(pomodoro_controls, text="", style="Muted.TLabel")
        self.pomodoro_status.pack(side="left", padx=(0, 12))
        self.pomodoro_progress = ttk.Progressbar(
            pomodoro_controls, orient="horizontal", mode="determinate", maximum=100,
        )
        self.pomodoro_progress.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.pomodoro_toggle_button = ttk.Button(
            pomodoro_controls,
            text="",
            style="PomodoroToggle.TButton",
            command=self.toggle_pomodoro_timer,
        )
        self.pomodoro_toggle_button.pack(side="left", padx=3)
        self.pomodoro_pause_button = ttk.Button(
            pomodoro_controls, text="", style="PomodoroPause.TButton",
            command=self.toggle_pomodoro_pause,
        )
        self.pomodoro_pause_button.pack(side="left", padx=3)

        lower = tk.Frame(page)
        lower.pack(fill="both", expand=True, padx=25, pady=(0, 22))
        lower.grid_columnconfigure(0, weight=3)
        lower.grid_columnconfigure(1, weight=2)
        lower.grid_rowconfigure(0, weight=1)
        tasks_card = self._card(lower)
        tasks_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self._section_heading(tasks_card, "tasks")
        tree_frame = tk.Frame(tasks_card)
        tree_frame.pack(fill="both", expand=True, padx=11, pady=(0, 4))
        self.task_tree = ttk.Treeview(
            tree_frame,
            columns=("start", "end", "type", "description", "duration"),
            show="headings",
            selectmode="browse",
        )
        self.task_tree.pack(side="left", fill="both", expand=True)
        self._bind_widget_scrolling(self.task_tree)
        self.task_tree.bind("<ButtonRelease-1>", self._on_task_tree_click)
        self.task_tree.bind("<Double-1>", lambda _event: self.edit_selected_task())
        self.task_controls = tk.Frame(tasks_card)
        self.task_controls.pack(fill="x", padx=11, pady=(4, 12))
        self.manual_button = ttk.Button(
            self.task_controls, text="", command=self.open_manual_task
        )
        self.manual_button.pack(side="left")
        self.edit_button = ttk.Button(
            self.task_controls, text="", command=self.edit_selected_task
        )
        self.edit_button.pack(side="right", padx=(4, 0))
        self.resume_button = ttk.Button(
            self.task_controls, text="", command=self.resume_selected_task
        )
        self.resume_button.pack(side="right", padx=4)
        self.delete_button = ttk.Button(
            self.task_controls, text="", style="Danger.TButton",
            command=self.delete_selected_task,
        )
        self.delete_button.pack(side="right", padx=4)

        distribution = self._card(lower)
        distribution.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self._section_heading(distribution, "distribution")
        self.personal_chart = tk.Canvas(distribution, height=230, highlightthickness=0)
        self.personal_chart.pack(fill="x", padx=10)
        self.personal_legend = tk.Frame(distribution)
        self.personal_legend.pack(fill="x", padx=16, pady=(0, 14))

    def _build_calendar_page(self) -> None:
        page = self.page_contents["calendar"]
        self._page_heading(page, "calendar")

        calendar_card = self._card(page)
        calendar_card.pack(fill="x", padx=25, pady=(2, 13))
        month_controls = ttk.Frame(calendar_card)
        month_controls.pack(fill="x", padx=12, pady=(10, 4))
        self.calendar_previous_button = ttk.Button(
            month_controls,
            text="",
            command=lambda: self.move_calendar_month(-1),
        )
        self.calendar_previous_button.pack(side="left")
        self.calendar_month_label = ttk.Label(
            month_controls, text="", style="CardTitle.TLabel", anchor="center"
        )
        self.calendar_month_label.pack(side="left", fill="x", expand=True, padx=8)
        self.calendar_next_button = ttk.Button(
            month_controls,
            text="",
            command=lambda: self.move_calendar_month(1),
        )
        self.calendar_next_button.pack(side="right")
        self.calendar_instructions_label = ttk.Label(
            calendar_card, text="", style="Muted.TLabel"
        )
        self.calendar_instructions_label.pack(anchor="w", padx=14, pady=(0, 8))
        self.calendar_grid = ttk.Frame(calendar_card)
        self.calendar_grid.pack(fill="x", padx=10, pady=(0, 12))

        details = self._card(page)
        details.pack(fill="both", expand=True, padx=25, pady=(0, 20))
        self.calendar_selected_label = ttk.Label(
            details, text="", style="CardTitle.TLabel"
        )
        self.calendar_selected_label.pack(anchor="w", padx=14, pady=(12, 4))
        self.calendar_status_label = ttk.Label(
            details, text="", style="Muted.TLabel"
        )
        self.calendar_status_label.pack(anchor="w", padx=14, pady=(0, 8))
        metrics = ttk.Frame(details)
        metrics.pack(fill="x", padx=14, pady=(0, 10))
        self.calendar_worked_value = ttk.Label(metrics, text="", style="Metric.TLabel")
        self.calendar_worked_value.pack(side="left", padx=(0, 28))
        self.calendar_assigned_value = ttk.Label(metrics, text="", style="Metric.TLabel")
        self.calendar_assigned_value.pack(side="left")

        day_controls = ttk.Frame(details)
        day_controls.pack(fill="x", padx=12, pady=(0, 10))
        self.calendar_day_button = ttk.Button(
            day_controls, text="", command=self.open_calendar_day_editor
        )
        self.calendar_day_button.pack(side="left")
        self.calendar_delete_day_button = ttk.Button(
            day_controls,
            text="",
            style="Danger.TButton",
            command=self.delete_calendar_day,
        )
        self.calendar_delete_day_button.pack(side="left", padx=6)

        self.calendar_tasks_heading = ttk.Label(
            details, text="", style="CardTitle.TLabel"
        )
        self.calendar_tasks_heading.pack(anchor="w", padx=14, pady=(2, 8))
        tree_frame = ttk.Frame(details)
        tree_frame.pack(fill="both", expand=True, padx=12, pady=(0, 4))
        self.calendar_task_tree = ttk.Treeview(
            tree_frame,
            columns=("start", "end", "type", "description", "duration"),
            show="headings",
            selectmode="browse",
            height=7,
        )
        self.calendar_task_tree.pack(side="left", fill="both", expand=True)
        self.calendar_task_tree.bind(
            "<Double-1>", lambda _event: self.edit_selected_calendar_task()
        )
        self.calendar_task_scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical", command=self.calendar_task_tree.yview
        )
        self.calendar_task_scrollbar.pack(side="right", fill="y")
        self.calendar_task_tree.configure(yscrollcommand=self.calendar_task_scrollbar.set)
        self.calendar_empty_tasks_label = ttk.Label(
            details, text="", style="Muted.TLabel"
        )
        task_controls = ttk.Frame(details)
        task_controls.pack(fill="x", padx=12, pady=(6, 12))
        self.calendar_add_task_button = ttk.Button(
            task_controls,
            text="",
            command=lambda: self.open_task_editor(
                task_date=self.selected_calendar_date.isoformat()
            ),
        )
        self.calendar_add_task_button.pack(side="left")
        self.calendar_edit_task_button = ttk.Button(
            task_controls, text="", command=self.edit_selected_calendar_task
        )
        self.calendar_edit_task_button.pack(side="right", padx=(4, 0))
        self.calendar_delete_task_button = ttk.Button(
            task_controls,
            text="",
            style="Danger.TButton",
            command=self.delete_selected_calendar_task,
        )
        self.calendar_delete_task_button.pack(side="right", padx=4)
        self.refresh_calendar()

    def _calendar_journey(self) -> dict | None:
        selected = self.selected_calendar_date.isoformat()
        return next(
            (
                item for item in reversed(self.data["jornades"])
                if item.get("usuariId") == self.current_user_id
                and item.get("data") == selected
            ),
            None,
        )

    def _calendar_tasks(self) -> list[dict]:
        day = self._calendar_journey()
        if not day:
            return []
        return sorted(
            (
                task for task in self.data["tasques"]
                if task.get("usuariId") == self.current_user_id
                and task.get("jornadaId") == day["id"]
            ),
            key=lambda task: task.get("horaInici", ""),
        )

    @staticmethod
    def _journey_worked_minutes(day: dict | None) -> int:
        if not day:
            return 0
        end_time = day.get("horaFiJornada") or current_time()
        total = minutes_between(day.get("horaIniciJornada", ""), end_time)
        paused = sum(
            minutes_between(pause.get("inici", ""), pause.get("fi") or end_time)
            for pause in day.get("pauses", [])
        )
        return max(0, total - paused)

    def _calendar_assigned_minutes(self) -> int:
        return sum(task_minutes(task) for task in self._calendar_tasks())

    def _calendar_month_weeks(self) -> list[list[int]]:
        return calendar.Calendar(
            firstweekday=calendar.MONDAY
        ).monthdayscalendar(self.calendar_month.year, self.calendar_month.month)

    def move_calendar_month(self, delta: int) -> None:
        month_index = self.calendar_month.month - 1 + delta
        year = self.calendar_month.year + month_index // 12
        month = month_index % 12 + 1
        self.calendar_month = date(year, month, 1)
        self.selected_calendar_date = self.calendar_month
        self.refresh_calendar()

    def select_calendar_day(self, selected: date) -> None:
        self.selected_calendar_date = selected
        self.calendar_month = selected.replace(day=1)
        self.refresh_calendar()

    def refresh_calendar(self) -> None:
        if not hasattr(self, "calendar_grid"):
            return
        month = self.calendar_month
        self.calendar_previous_button.configure(
            text=f"<  {self.tr('calendar_previous')}"
        )
        self.calendar_next_button.configure(
            text=f"{self.tr('calendar_next')}  >"
        )
        self.calendar_month_label.configure(
            text=f"{CALENDAR_MONTHS[self.language][month.month - 1]} {month.year}"
        )
        for child in self.calendar_grid.winfo_children():
            child.destroy()

        weekdays = (
            ("Dilluns", "Dimarts", "Dimecres", "Dijous", "Divendres", "Dissabte", "Diumenge")
            if self.language == "ca"
            else ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
        )
        for column, weekday in enumerate(weekdays):
            self.calendar_grid.grid_columnconfigure(column, weight=1, uniform="calendar")
            ttk.Label(
                self.calendar_grid, text=weekday, anchor="center", style="Muted.TLabel"
            ).grid(row=0, column=column, sticky="ew", padx=2, pady=(0, 5))

        for row, week in enumerate(self._calendar_month_weeks(), start=1):
            self.calendar_grid.grid_rowconfigure(row, weight=1)
            for column, day_number in enumerate(week):
                if not day_number:
                    ttk.Frame(self.calendar_grid).grid(
                        row=row, column=column, sticky="nsew", padx=2, pady=2
                    )
                    continue
                selected = date(month.year, month.month, day_number)
                journey = next(
                    (
                        item for item in reversed(self.data["jornades"])
                        if item.get("usuariId") == self.current_user_id
                        and item.get("data") == selected.isoformat()
                    ),
                    None,
                )
                tasks = [
                    task for task in self.data["tasques"]
                    if journey
                    and task.get("usuariId") == self.current_user_id
                    and task.get("jornadaId") == journey["id"]
                ]
                cell = tk.Frame(
                    self.calendar_grid,
                    bg=self.palette["soft"] if selected == self.selected_calendar_date else self.palette["surface"],
                    highlightthickness=1,
                    highlightbackground=self.palette["accent"] if selected == self.selected_calendar_date else self.palette["border"],
                )
                cell.grid(row=row, column=column, sticky="nsew", padx=2, pady=2)
                day_button = ttk.Button(
                    cell,
                    text=str(day_number),
                    style="Accent.TButton" if selected == self.selected_calendar_date else "TButton",
                    command=lambda value=selected: self.select_calendar_day(value),
                )
                day_button.pack(fill="x", padx=3, pady=(3, 1))
                if journey:
                    worked = self._journey_worked_minutes(journey)
                    assigned = sum(task_minutes(task) for task in tasks)
                    detail = (
                        f"T {worked // 60}:{worked % 60:02d}  "
                        f"I {assigned // 60}:{assigned % 60:02d}"
                    )
                else:
                    detail = " "
                ttk.Label(
                    cell, text=detail, anchor="center", justify="center",
                    style="Muted.TLabel", font=("TkDefaultFont", 8),
                ).pack(fill="x", padx=2, pady=(0, 3))

        self.calendar_instructions_label.configure(text=self.tr("calendar_instructions"))
        selected = self.selected_calendar_date
        weekday = weekdays[selected.weekday()]
        self.calendar_selected_label.configure(
            text=f"{weekday}, {format_date(selected.isoformat(), self.date_time_format)}"
        )
        day = self._calendar_journey()
        tasks = self._calendar_tasks()
        self.calendar_status_label.configure(
            text=(
                self.tr("calendar_no_day")
                if not day
                else self.tr("calendar_active_day")
                if day.get("estat") != "finalitzada"
                else ""
            )
        )
        self.calendar_worked_value.configure(
            text=f"{self.tr('worked')}: "
            f"{format_duration(self._journey_worked_minutes(day))}"
        )
        self.calendar_assigned_value.configure(
            text=f"{self.tr('assigned')}: "
            f"{format_duration(sum(task_minutes(task) for task in tasks))}"
        )
        self.calendar_day_button.configure(
            text=f"+  {self.tr('add_day')}" if not day else self.tr("edit_day"),
            state=(
                "disabled"
                if day and day.get("estat") != "finalitzada"
                else "normal"
            ),
        )
        self.calendar_delete_day_button.configure(
            text=self.tr("delete_day"),
            state="normal" if day and day.get("estat") == "finalitzada" else "disabled",
        )
        self.calendar_tasks_heading.configure(text=self.tr("calendar_day_tasks"))
        columns = (
            ("start", self.tr("start"), 75),
            ("end", self.tr("end"), 75),
            ("type", self.tr("type"), 135),
            ("description", self.tr("description_label"), 230),
            ("duration", self.tr("worked"), 95),
        )
        for column, title, width in columns:
            self.calendar_task_tree.heading(column, text=title)
            self.calendar_task_tree.column(
                column, width=width, minwidth=55, stretch=column == "description"
            )
        self.calendar_task_tree.delete(*self.calendar_task_tree.get_children())
        for task in tasks:
            end_time = task.get("horaFi")
            self.calendar_task_tree.insert(
                "",
                "end",
                iid=task["id"],
                values=(
                    format_time(task.get("horaInici", ""), self.date_time_format),
                    format_time(end_time, self.date_time_format) if end_time else "",
                    self._type_name(task.get("tipusTascaId", "")),
                    task.get("descripcio", ""),
                    format_duration(task_minutes(task)),
                ),
            )
        self.calendar_empty_tasks_label.configure(text=self.tr("calendar_no_tasks"))
        if tasks:
            self.calendar_empty_tasks_label.pack_forget()
        else:
            self.calendar_empty_tasks_label.pack(anchor="w", padx=14, pady=(0, 4))
        state = "normal" if tasks else "disabled"
        self.calendar_edit_task_button.configure(text=self.tr("edit"), state=state)
        self.calendar_delete_task_button.configure(text=self.tr("delete"), state=state)
        self.calendar_add_task_button.configure(text=f"+  {self.tr('manual')}")
        self.last_calendar_refresh_minute = datetime.now().strftime("%Y-%m-%d %H:%M")

    def open_calendar_day_editor(self) -> None:
        day = self._calendar_journey()
        if day and day.get("estat") != "finalitzada":
            messagebox.showinfo("RegHor", self.tr("calendar_active_day"), parent=self.root)
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("edit_day") if day else self.tr("add_day"))
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        date_var = tk.StringVar(
            value=format_date(
                day.get("data") if day else self.selected_calendar_date.isoformat(),
                self.date_time_format,
            )
        )
        start_var = tk.StringVar(
            value=format_time(
                day.get("horaIniciJornada", "09:00") if day else "09:00",
                self.date_time_format,
            )
        )
        default_end = day.get("horaFiJornada") if day else None
        default_end = default_end or "17:00"
        end_var = tk.StringVar(value=format_time(default_end, self.date_time_format))
        ttk.Label(frame, text=self.tr("date")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
        date_controls = ttk.Frame(frame)
        date_controls.grid(row=0, column=1, sticky="w", pady=6)
        ttk.Entry(date_controls, textvariable=date_var, width=28).pack(side="left")
        date_button = ttk.Button(
            date_controls,
            text="▦",
            width=2,
            command=lambda: self._show_date_picker(
                date_var, date_button, title_key="date", parent=dialog
            ),
        )
        date_button.pack(side="left", padx=(5, 0))
        for row, (key, variable) in enumerate(
            (("start", start_var), ("end", end_var)), start=1
        ):
            ttk.Label(frame, text=self.tr(key)).grid(
                row=row, column=0, sticky="w", padx=(0, 12), pady=6
            )
            ttk.Entry(frame, textvariable=variable, width=37).grid(
                row=row, column=1, sticky="ew", pady=6
            )

        def save_day() -> None:
            try:
                selected_date = parse_date(date_var.get(), self.date_time_format)
            except (TypeError, ValueError):
                messagebox.showerror(
                    "RegHor", self.tr("invalid_dates"), parent=dialog
                )
                return
            try:
                start_time = parse_time(start_var.get(), self.date_time_format)
                end_time = parse_time(end_var.get(), self.date_time_format)
            except (TypeError, ValueError):
                messagebox.showerror(
                    "RegHor", self.tr("invalid_time_format"),
                    parent=dialog,
                )
                return
            existing = next(
                (
                    item for item in self.data["jornades"]
                    if item.get("usuariId") == self.current_user_id
                    and item.get("data") == selected_date.isoformat()
                    and (not day or item.get("id") != day["id"])
                ),
                None,
            )
            if existing:
                messagebox.showerror(
                    "RegHor", self.tr("date_conflict"), parent=dialog
                )
                return
            if day:
                day.update(
                    {
                        "data": selected_date.isoformat(),
                        "horaIniciJornada": start_time,
                        "horaFiJornada": end_time,
                    }
                )
                for pause in day.get("pauses", []):
                    if not pause.get("fi"):
                        pause["fi"] = end_time
            else:
                self.data["jornades"].append(
                    {
                        "id": new_id("jd"),
                        "usuariId": self.current_user_id,
                        "data": selected_date.isoformat(),
                        "horaIniciJornada": start_time,
                        "horaFiJornada": end_time,
                        "pauses": [],
                        "estat": "finalitzada",
                    }
                )
            self.selected_calendar_date = selected_date
            self.calendar_month = selected_date.replace(day=1)
            dialog.destroy()
            self.persist()

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text=self.tr("cancel"), command=dialog.destroy).pack(
            side="right", padx=4
        )
        ttk.Button(
            buttons, text=self.tr("save"), style="Accent.TButton", command=save_day
        ).pack(side="right", padx=4)
        dialog.wait_visibility()
        dialog.focus_set()

    def delete_calendar_day(self) -> None:
        day = self._calendar_journey()
        if not day or day.get("estat") != "finalitzada":
            return
        tasks = [
            task for task in self.data["tasques"]
            if task.get("jornadaId") == day["id"]
        ]
        if not messagebox.askyesno(
            "RegHor",
            self.tr("confirm_delete_day").format(
                date=format_date(day["data"], self.date_time_format),
                count=len(tasks),
            ),
            parent=self.root,
        ):
            return
        self.data["tasques"] = [
            task for task in self.data["tasques"]
            if task.get("jornadaId") != day["id"]
        ]
        self.data["jornades"] = [
            item for item in self.data["jornades"] if item.get("id") != day["id"]
        ]
        self.persist()

    def edit_selected_calendar_task(self) -> None:
        selection = self.calendar_task_tree.selection()
        if not selection:
            return
        task = next(
            (item for item in self._calendar_tasks() if item.get("id") == selection[0]),
            None,
        )
        if task:
            self.open_task_editor(task)

    def delete_selected_calendar_task(self) -> None:
        selection = self.calendar_task_tree.selection()
        if not selection:
            return
        task = next(
            (item for item in self._calendar_tasks() if item.get("id") == selection[0]),
            None,
        )
        if task and messagebox.askyesno(
            "RegHor", self.tr("confirm_delete"), parent=self.root
        ):
            self.data["tasques"] = [
                item for item in self.data["tasques"] if item.get("id") != task["id"]
            ]
            self.persist()

    def _build_analytics_page(self) -> None:
        page = self.page_contents["analytics"]
        self._page_heading(page, "analytics")
        filters = self._card(page)
        filters.pack(fill="x", padx=25, pady=(0, 12))
        self.period_var = tk.StringVar(value="today")
        self.person_label = ttk.Label(filters, text="")
        self.person_label.pack(side="left", padx=(12, 4), pady=12)
        self.analytics_user_var = tk.StringVar()
        self.analytics_user_box = ttk.Combobox(
            filters, textvariable=self.analytics_user_var, state="readonly", width=14
        )
        self.analytics_user_box.pack(side="left", padx=(0, 10), pady=10)
        self.analytics_user_box.bind(
            "<<ComboboxSelected>>", lambda _event: self.refresh_analytics()
        )
        self.period_label = ttk.Label(filters, text="")
        self.period_label.pack(side="left", padx=(0, 4), pady=12)
        self.period_box = ttk.Combobox(
            filters,
            textvariable=self.period_var,
            state="readonly",
            width=14,
            values=(),
        )
        self.period_box.pack(side="left", pady=10)
        self.period_box.bind("<<ComboboxSelected>>", self.on_period_change)
        self.custom_start_var = tk.StringVar(
            value=format_date(date.today().isoformat(), self.date_time_format)
        )
        self.custom_end_var = tk.StringVar(
            value=format_date(date.today().isoformat(), self.date_time_format)
        )
        self.start_date_label = ttk.Label(filters, text="")
        self.start_date_label.pack(side="left", padx=(10, 4))
        self.custom_start_entry = ttk.Entry(filters, textvariable=self.custom_start_var, width=10)
        self.custom_start_entry.pack(side="left", padx=(0, 5), pady=10)
        self.start_calendar_button = ttk.Button(
            filters,
            text="▦",
            width=2,
            command=lambda: self._show_date_picker(
                self.custom_start_var,
                self.start_calendar_button,
                self.on_custom_date_change,
                "start_date",
            ),
        )
        self.start_calendar_button.pack(side="left", padx=(0, 6), pady=10)
        self.custom_end_label = ttk.Label(filters, text="")
        self.custom_end_label.pack(side="left", padx=(3, 4))
        self.custom_end_entry = ttk.Entry(filters, textvariable=self.custom_end_var, width=10)
        self.custom_end_entry.pack(side="left", padx=(0, 5), pady=10)
        self.end_calendar_button = ttk.Button(
            filters,
            text="▦",
            width=2,
            command=lambda: self._show_date_picker(
                self.custom_end_var,
                self.end_calendar_button,
                self.on_custom_date_change,
                "end_date",
            ),
        )
        self.end_calendar_button.pack(side="left", padx=(0, 6), pady=10)
        self.custom_start_entry.bind("<Return>", self.on_custom_date_change)
        self.custom_end_entry.bind("<Return>", self.on_custom_date_change)
        self.custom_start_entry.bind("<FocusOut>", self.on_custom_date_change)
        self.custom_end_entry.bind("<FocusOut>", self.on_custom_date_change)
        self.pdf_button = ttk.Button(
            filters, text="", command=self.save_pdf, width=5
        )
        self.pdf_button.pack(side="right", padx=(3, 10), pady=10)
        self.csv_button = ttk.Button(
            filters, text="", command=self.save_csv, width=5
        )
        self.csv_button.pack(side="right", padx=3, pady=10)

        charts = tk.Frame(page)
        charts.pack(fill="x", padx=25, pady=(0, 12))
        charts.grid_columnconfigure(0, weight=1)
        charts.grid_columnconfigure(1, weight=1)
        donut_card = self._card(charts)
        donut_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        self._section_heading(donut_card, "type")
        self.analytics_donut = tk.Canvas(donut_card, height=235, highlightthickness=0)
        self.analytics_donut.pack(fill="x", padx=10)
        self._section_heading(donut_card, "legend")
        self.analytics_legend = tk.Frame(donut_card)
        self.analytics_legend.pack(fill="x", padx=14, pady=(0, 12))
        bars_card = self._card(charts)
        bars_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        self._section_heading(bars_card, "worked")
        self.daily_chart = tk.Canvas(bars_card, height=235, highlightthickness=0)
        self.daily_chart.pack(fill="both", expand=True, padx=10, pady=8)

        table_card = self._card(page)
        table_card.pack(fill="both", expand=True, padx=25, pady=(0, 20))
        self._section_heading(table_card, "analytics")
        self.analytics_tree = ttk.Treeview(
            table_card, columns=("type", "count", "hours", "percent"), show="headings"
        )
        self.analytics_tree.pack(fill="both", expand=True, padx=11, pady=(0, 12))

    def _build_settings_page(self) -> None:
        page = self.page_contents["settings"]
        self._page_heading(page, "settings")
        self.settings_notebook = ttk.Notebook(page)
        self.settings_notebook.pack(fill="both", expand=True, padx=25, pady=(0, 12))
        self.settings_tab_keys = (
            "settings", "tasks_tab", "environment",
            "pomodoro_tab", "backups_tab", "restore_tab",
        )
        self.settings_tabs = {}
        for key in self.settings_tab_keys:
            tab = tk.Frame(self.settings_notebook)
            self.settings_tabs[key] = tab
            self.settings_notebook.add(tab, text=self.tr(key))
        self.settings_tab = self.settings_tabs["settings"]
        self._last_settings_tab = 0
        self._restoring_settings_tab = False
        self.settings_notebook.bind(
            "<<NotebookTabChanged>>", self._on_settings_tab_changed
        )
        employees = self._card(self.settings_tabs["settings"])
        employees.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(employees, "employees")
        employee_content = tk.Frame(employees)
        employee_content.pack(fill="x", padx=12, pady=(0, 12))
        employee_content.grid_columnconfigure(0, weight=3)
        employee_content.grid_columnconfigure(2, weight=2)
        self.employee_tree = ttk.Treeview(
            employee_content,
            columns=("name", "status", "worked", "tasks"),
            show="headings",
            height=5,
            selectmode="browse",
        )
        self.employee_tree.grid(row=0, column=0, sticky="nsew")
        self._bind_widget_scrolling(self.employee_tree)
        self.employee_tree.bind("<<TreeviewSelect>>", self.refresh_employee_summary)
        self.employee_tree.bind("<Double-1>", lambda _event: self.edit_employee())
        employee_detail = tk.Frame(employee_content)
        employee_detail.grid(row=0, column=2, sticky="nsew", padx=(12, 0))
        self.employee_photo_label = ttk.Label(employee_detail, wraplength=110)
        self.employee_photo_label.pack(anchor="w", pady=(2, 6))
        self.employee_summary_label = ttk.Label(
            employee_detail, text="", justify="left", wraplength=310
        )
        self.employee_summary_label.pack(anchor="w", fill="x")
        employee_controls = tk.Frame(employee_content)
        employee_controls.grid(row=0, column=3, sticky="ns", padx=(10, 0))
        self.new_employee_button = ttk.Button(
            employee_controls, text="", command=self.create_employee
        )
        self.new_employee_button.pack(fill="x", pady=(0, 5))
        self.edit_employee_button = ttk.Button(
            employee_controls, text="", command=self.edit_employee
        )
        self.edit_employee_button.pack(fill="x", pady=5)
        self.delete_employee_button = ttk.Button(
            employee_controls, text="", style="Danger.TButton",
            command=self.delete_selected_employee,
        )
        self.delete_employee_button.pack(fill="x", pady=5)
        self.restore_employee_button = ttk.Button(
            employee_controls, text="", command=self.restore_selected_employee
        )
        self.restore_employee_button.pack(fill="x", pady=5)
        self.employee_privacy_label = ttk.Label(
            employee_content,
            text=self.tr("employee_privacy_notice"),
            style="Muted.TLabel",
            wraplength=850,
            justify="left",
        )
        self.employee_privacy_label.grid(
            row=1, column=0, columnspan=4, sticky="w", pady=(8, 0)
        )

        categories = self._card(self.settings_tabs["tasks_tab"])
        categories.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(categories, "categories")
        category_content = tk.Frame(categories)
        category_content.pack(fill="x", padx=12, pady=(0, 12))
        category_content.grid_columnconfigure(0, weight=1)
        self.category_tree = ttk.Treeview(
            category_content,
            columns=("name_ca", "name_es", "color", "active"),
            show="headings",
            height=5,
            selectmode="browse",
        )
        self.category_tree.grid(row=0, column=0, sticky="nsew")
        self._bind_widget_scrolling(self.category_tree)
        self.category_tree.bind("<Double-1>", lambda _event: self.edit_category())
        self.category_controls = tk.Frame(category_content)
        self.category_controls.grid(row=0, column=2, sticky="ns", padx=(10, 0))
        self.new_category_button = ttk.Button(
            self.category_controls, text="", command=self.create_category
        )
        self.new_category_button.pack(fill="x", pady=(0, 5))
        self.edit_category_button = ttk.Button(
            self.category_controls, text="", command=self.edit_category
        )
        self.edit_category_button.pack(fill="x", pady=5)
        self.delete_category_button = ttk.Button(
            self.category_controls, text="", style="Danger.TButton",
            command=self.delete_category,
        )
        self.delete_category_button.pack(fill="x", pady=5)

        card = self._card(self.settings_tabs["environment"])
        card.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(card, "environment")
        self.environment_label = ttk.Label(card, text="")
        self.environment_label.pack(anchor="w", padx=15, pady=(0, 7))
        self.date_time_format_label = ttk.Label(card, text="")
        self.date_time_format_label.pack(anchor="w", padx=15, pady=(0, 4))
        self.date_time_format_box = ttk.Combobox(
            card,
            state="readonly",
            width=32,
            values=(),
        )
        self.date_time_format_box.pack(anchor="w", padx=15, pady=(0, 10))
        self.date_time_format_box.bind(
            "<<ComboboxSelected>>", self.on_date_time_format_change
        )
        self.path_label = ttk.Label(card, text="", wraplength=600)
        self.path_label.pack(anchor="w", padx=15, pady=(0, 14))
        actions = tk.Frame(card)
        actions.pack(fill="x", padx=12, pady=(0, 12))
        self.change_path_button = ttk.Button(actions, text="", command=self.change_data_path)
        self.change_path_button.pack(fill="x", pady=(0, 5))
        self.open_folder_button = ttk.Button(actions, text="", command=self.open_data_folder)
        self.open_folder_button.pack(fill="x", pady=5)
        self.import_button = ttk.Button(actions, text="", command=self.import_json)
        self.import_button.pack(fill="x", pady=5)

        pomodoro_settings = self._card(self.settings_tabs["pomodoro_tab"])
        pomodoro_settings.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(pomodoro_settings, "pomodoro_settings")
        pomodoro_form = tk.Frame(pomodoro_settings)
        pomodoro_form.pack(fill="x", padx=15, pady=(0, 15))
        config = self.pomodoro_config
        self.pomodoro_work_var = tk.IntVar(value=config.get("treballMinuts", 25))
        self.pomodoro_short_var = tk.IntVar(value=config.get("pausaCurtaMinuts", 5))
        self.pomodoro_long_var = tk.IntVar(value=config.get("pausaLlargaMinuts", 15))
        self.pomodoro_cycles_var = tk.IntVar(value=config.get("ciclesAbansPausaLlarga", 4))
        self.pomodoro_setting_vars = (
            ("work_minutes", self.pomodoro_work_var),
            ("short_break_minutes", self.pomodoro_short_var),
            ("long_break_minutes", self.pomodoro_long_var),
            ("cycles_long_break", self.pomodoro_cycles_var),
        )
        self.pomodoro_setting_vars_map = {}
        for column, (key, variable) in enumerate(self.pomodoro_setting_vars):
            field = tk.Frame(pomodoro_form)
            field.grid(row=0, column=column, sticky="w", padx=(0, 18))
            setting_label = ttk.Label(field, text=self.tr(key))
            setting_label.pack(anchor="w")
            self.pomodoro_setting_vars_map[key] = setting_label
            ttk.Spinbox(
                field, from_=1, to=120, width=6, textvariable=variable,
                command=self.save_pomodoro_settings,
            ).pack(anchor="w", pady=(4, 0))
            spinbox = field.winfo_children()[-1]
            spinbox.bind("<Return>", self.save_pomodoro_settings)
            self.pomodoro_setting_vars_map[f"{key}_input"] = spinbox

        backup_settings = self._card(self.settings_tabs["backups_tab"])
        backup_settings.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(backup_settings, "backup_settings")
        self.backup_folder_label = ttk.Label(backup_settings, text="", style="Muted.TLabel")
        self.backup_folder_label.pack(anchor="w", padx=15, pady=(0, 8))
        retention_form = tk.Frame(backup_settings)
        retention_form.pack(fill="x", padx=15, pady=(0, 12))
        retention = normalize_backup_retention(
            self.data["preferencies"].get("backupRetention")
        )
        self.backup_retention_vars = {}
        retention_labels = (
            ("daily", "backup_daily"),
            ("weekly", "backup_weekly"),
            ("monthly", "backup_monthly"),
            ("quarterly", "backup_quarterly"),
            ("yearly", "backup_yearly"),
        )
        for column, (key, label_key) in enumerate(retention_labels):
            field = tk.Frame(retention_form)
            field.grid(row=0, column=column, sticky="w", padx=(0, 14))
            ttk.Label(field, text=self.tr(label_key)).pack(anchor="w")
            variable = tk.IntVar(value=retention[key])
            self.backup_retention_vars[key] = variable
            ttk.Spinbox(
                field, from_=0, to=3650, width=6, textvariable=variable
            ).pack(anchor="w", pady=(4, 0))
        self.save_backup_settings_button = ttk.Button(
            retention_form, text="", command=self.save_backup_settings
        )
        self.save_backup_settings_button.grid(
            row=1, column=0, columnspan=len(retention_labels) + 1,
            sticky="w", pady=(8, 0),
        )

        restore_settings = self._card(self.settings_tabs["restore_tab"])
        restore_settings.pack(fill="both", expand=True, padx=12, pady=12)
        self._section_heading(restore_settings, "restore_tab")
        self.backups_heading = ttk.Label(
            restore_settings, text="", style="Muted.TLabel"
        )
        self.backups_heading.pack(anchor="w", padx=15, pady=(14, 8))
        backup_table = tk.Frame(restore_settings)
        backup_table.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        self.backup_tree = ttk.Treeview(
            backup_table,
            columns=("period", "key", "modified"),
            show="headings",
            selectmode="browse",
            height=7,
        )
        self.backup_tree.heading("period", text="")
        self.backup_tree.heading("key", text="")
        self.backup_tree.heading("modified", text="")
        self.backup_tree.column("period", width=110, stretch=False)
        self.backup_tree.column("key", width=130, stretch=False)
        self.backup_tree.column("modified", width=165, stretch=True)
        self.backup_tree.pack(side="left", fill="both", expand=True)
        self._bind_widget_scrolling(self.backup_tree)
        self.backup_tree.bind("<<TreeviewSelect>>", self.on_backup_selection)
        self.backup_tree.bind(
            "<Double-1>", lambda _event: self.restore_selected_backup()
        )
        backup_actions = tk.Frame(restore_settings)
        backup_actions.pack(fill="x", padx=15, pady=(0, 15))
        self.refresh_backups_button = ttk.Button(
            backup_actions, text="", command=self.refresh_backup_list
        )
        self.refresh_backups_button.pack(side="left")
        self.restore_backup_button = ttk.Button(
            backup_actions,
            text="",
            command=self.restore_selected_backup,
            state="disabled",
        )
        self.restore_backup_button.pack(side="left", padx=(8, 0))
        self.backup_by_iid = {}
        self.save_backup_settings_button.configure(
            text=self.tr("save_backup_settings")
        )

    def save_backup_settings(self, show_success: bool = True) -> bool:
        try:
            retention = {
                period: int(variable.get())
                for period, variable in self.backup_retention_vars.items()
            }
        except (tk.TclError, ValueError):
            retention = {}
        if len(retention) != len(self.backup_retention_vars) or any(
            count < 0 or count > 3650 for count in retention.values()
        ):
            messagebox.showwarning(
                "RegHor", self.tr("invalid_backup_settings"), parent=self.root
            )
            for period, variable in self.backup_retention_vars.items():
                variable.set(self.backup_retention[period])
            return False
        self.backup_retention = retention
        self.data["preferencies"]["backupRetention"] = dict(retention)
        self.persist()
        if show_success:
            messagebox.showinfo(
                "RegHor", self.tr("backup_settings_saved"), parent=self.root
            )
        return True

    def _create_periodic_backups(self) -> None:
        try:
            create_periodic_backups(self.path, self.backup_retention)
        except OSError as error:
            messagebox.showwarning(
                "RegHor",
                f"{self.tr('backup_error')}: {error}",
                parent=self.root,
            )
        self.last_backup_date = date.today()
        self.refresh_backup_list()

    def refresh_backup_list(self) -> None:
        if not hasattr(self, "backup_tree"):
            return
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)
        self.backup_by_iid = {}
        self.backup_tree.heading("period", text=self.tr("backup_period"))
        self.backup_tree.heading("key", text=self.tr("backup_date"))
        self.backup_tree.heading("modified", text=self.tr("backup_modified"))
        self.backup_folder_label.configure(
            text=f"{self.tr('backup_folder')}: {self.path.parent / 'Backups'}"
        )
        for index, backup in enumerate(list_backups(self.path)):
            iid = f"backup-{index}"
            self.backup_by_iid[iid] = backup
            self.backup_tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    self.tr(f"backup_{backup['period']}"),
                    backup["key"],
                    f"{format_date(backup['modified'].date().isoformat(), self.date_time_format)} "
                    f"{format_time(backup['modified'].strftime('%H:%M'), self.date_time_format)}",
                ),
            )
        self.restore_backup_button.state(["disabled"])

    def on_backup_selection(self, _event=None) -> None:
        self.restore_backup_button.state(
            ["!disabled"] if self.backup_tree.selection() else ["disabled"]
        )

    def restore_selected_backup(self) -> None:
        selection = self.backup_tree.selection()
        if not selection:
            messagebox.showinfo(
                "RegHor", self.tr("select_backup"), parent=self.root
            )
            return
        backup = self.backup_by_iid.get(selection[0])
        if not backup:
            return
        try:
            restored_data = load_data(backup["path"])
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            messagebox.showerror(
                "RegHor", f"{self.tr('backup_error')}: {error}", parent=self.root
            )
            return
        if (
            not restored_data["usuaris"]
            or not any(user.get("actiu", True) for user in restored_data["usuaris"])
            or not restored_data["tipusTasques"]
        ):
            messagebox.showerror(
                "RegHor", self.tr("invalid_json"), parent=self.root
            )
            return
        if not messagebox.askyesno(
            "RegHor",
            self.tr("confirm_restore_backup").format(name=backup["path"].name),
            parent=self.root,
        ):
            return
        try:
            restore_backup(backup["path"], self.path)
            self.data = load_data(self.path)
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            messagebox.showerror(
                "RegHor", f"{self.tr('backup_error')}: {error}", parent=self.root
            )
            return
        if not isinstance(self.data.get("preferencies"), dict):
            self.data["preferencies"] = {}
        self.backup_retention = normalize_backup_retention(
            self.data["preferencies"].get("backupRetention")
        )
        self.data["preferencies"]["backupRetention"] = dict(
            self.backup_retention
        )
        self.date_time_format = self.data["preferencies"].get(
            "dateTimeFormat", "european"
        )
        if self.date_time_format not in ("english", "european", "iso"):
            self.date_time_format = "european"
        self.pomodoro_config = self.data.get(
            "configuracioPomodoro",
            {
                "treballMinuts": 25,
                "pausaCurtaMinuts": 5,
                "pausaLlargaMinuts": 15,
                "ciclesAbansPausaLlarga": 4,
            },
        )
        if not isinstance(self.pomodoro_config, dict):
            self.pomodoro_config = {
                "treballMinuts": 25,
                "pausaCurtaMinuts": 5,
                "pausaLlargaMinuts": 15,
                "ciclesAbansPausaLlarga": 4,
            }
        self.pomodoro.reset()
        self.pomodoro = PomodoroTimer(
            work_minutes=self.pomodoro_config.get("treballMinuts", 25),
            short_break_minutes=self.pomodoro_config.get("pausaCurtaMinuts", 5),
            long_break_minutes=self.pomodoro_config.get("pausaLlargaMinuts", 15),
            cycles_before_long_break=self.pomodoro_config.get(
                "ciclesAbansPausaLlarga", 4
            ),
        )
        self.pomodoro_task_id = None
        active_users = [
            user for user in self.data["usuaris"] if user.get("actiu", True)
        ]
        if not any(user["id"] == self.current_user_id for user in active_users):
            self.current_user_id = active_users[0]["id"]
        self.recent_filter = None
        for key, variable in self.pomodoro_setting_vars:
            config_key = {
                "work_minutes": "treballMinuts",
                "short_break_minutes": "pausaCurtaMinuts",
                "long_break_minutes": "pausaLlargaMinuts",
                "cycles_long_break": "ciclesAbansPausaLlarga",
            }[key]
            variable.set(self.pomodoro_config.get(config_key, 25))
        self.refresh()
        messagebox.showinfo("RegHor", self.tr("backup_restored"), parent=self.root)

    def _page_heading(self, page: tk.Frame, key: str) -> None:
        heading = tk.Frame(page)
        heading.pack(fill="x", padx=25, pady=(19, 13))
        title_column = tk.Frame(heading)
        title_column.pack(side="left")
        heading_label = ttk.Label(title_column, text="", style="PageTitle.TLabel")
        heading_label.pack(anchor="w")
        self.heading_labels[key] = heading_label
        if key == "today":
            self.date_label = ttk.Label(title_column, text="", style="Muted.TLabel")
            self.date_label.pack(anchor="w")
            self.clock_label = ttk.Label(heading, text="", style="Clock.TLabel")
            self.clock_label.pack(side="right")
        elif key == "settings":
            controls = tk.Frame(heading)
            controls.pack(side="left", padx=(14, 0))
            self.theme_button = ttk.Button(controls, text="", command=self.toggle_theme)
            self.theme_button.pack(side="left", padx=(0, 5))
            self.language_button = ttk.Button(
                controls, text="", command=self.toggle_language
            )
            self.language_button.pack(side="left")

    def _card(self, parent) -> tk.Frame:
        return tk.Frame(parent, padx=2, pady=2, highlightthickness=1)

    def _section_heading(self, parent, key: str) -> None:
        label = ttk.Label(parent, text=self.tr(key), style="CardTitle.TLabel")
        self.section_labels.append((label, key))
        label.pack(anchor="w", padx=14, pady=(12, 9))

    def _metric(self, parent, key: str, column: int):
        frame = tk.Frame(parent)
        frame.grid(row=0, column=column, rowspan=2, sticky="w", padx=12)
        ttk.Label(frame, text=self.tr(key), style="Muted.TLabel").pack(anchor="w")
        value = ttk.Label(frame, text=format_duration(0), style="Metric.TLabel")
        value.pack(anchor="w")
        return value

    def show_view(self, name: str) -> None:
        if self.view == "settings" and name != "settings":
            if not self._validate_settings_tab(self._last_settings_tab):
                return
        self._unbind_mousewheel()
        self.view = name
        for frame in self.page_frames.values():
            frame.pack_forget()
        self.page_frames[name].pack(fill="both", expand=True)
        self._bind_mousewheel(self.page_canvases[name])
        self.set_heading(name)
        for key, button in self.nav_buttons.items():
            button.configure(
                text=f"  {self.tr(key)}",
                bg="#283247" if key == name else "#111827",
                fg="white" if key == name else "#aab2c0",
            )
        if name == "analytics":
            self.refresh_analytics()
        elif name == "calendar":
            self.refresh_calendar()

    def _validate_settings_tab(self, index: int) -> bool:
        key = self.settings_tab_keys[index]
        if key == "pomodoro_tab":
            return self.save_pomodoro_settings()
        if key == "backups_tab":
            return self.save_backup_settings(show_success=False)
        return True

    def _on_settings_tab_changed(self, _event=None) -> None:
        if self._restoring_settings_tab:
            return
        selected = self.settings_notebook.index("current")
        previous = self._last_settings_tab
        if selected == previous:
            return
        if not self._validate_settings_tab(previous):
            self._restoring_settings_tab = True
            try:
                self.settings_notebook.select(previous)
            finally:
                self._restoring_settings_tab = False
            return
        self._last_settings_tab = selected

    def show_about(self) -> None:
        if self.view == "settings" and not self._validate_settings_tab(
            self._last_settings_tab
        ):
            return
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("about_title"))
        dialog.transient(self.root)
        dialog.geometry("720x640")
        dialog.minsize(560, 480)
        dialog.configure(bg=self.palette["window"])

        header = tk.Frame(dialog, bg=self.palette["surface"], padx=22, pady=18)
        header.pack(fill="x")
        mark = tk.Label(
            header,
            text="RH",
            bg=self.palette["accent"],
            fg=self.palette["accent_text"],
            font=("TkDefaultFont", 12, "bold"),
            padx=11,
            pady=8,
        )
        mark.pack(side="left")
        title_block = tk.Frame(header, bg=self.palette["surface"])
        title_block.pack(side="left", padx=13)
        tk.Label(
            title_block,
            text="RegHor V1.5.11",
            bg=self.palette["surface"],
            fg=self.palette["text"],
            font=("TkDefaultFont", 17, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text=self.tr("about_intro"),
            bg=self.palette["surface"],
            fg=self.palette["muted"],
            font=("TkDefaultFont", 9),
            wraplength=600,
            justify="left",
        ).pack(anchor="w", pady=(3, 0))

        content = tk.Frame(dialog, bg=self.palette["window"])
        content.pack(fill="both", expand=True, padx=20, pady=16)
        text = tk.Text(
            content,
            wrap="word",
            relief="flat",
            padx=18,
            pady=15,
            bg=self.palette["surface"],
            fg=self.palette["text"],
            insertbackground=self.palette["text"],
            font=("TkDefaultFont", 10),
            spacing1=2,
            spacing3=4,
        )
        text.pack(fill="both", expand=True)
        self._bind_widget_scrolling(text)
        text.tag_configure(
            "section",
            font=("TkDefaultFont", 12, "bold"),
            foreground=self.palette["accent"],
            spacing1=10,
            spacing3=5,
        )
        text.tag_configure("body", font=("TkDefaultFont", 10), lmargin1=2, lmargin2=2, spacing3=5)

        sections = (
            ("about_purpose_title", "about_purpose"),
            ("about_features_title", "about_features"),
            ("about_guide_title", "about_guide"),
        )
        for heading_key, body_key in sections:
            text.insert("end", f"{self.tr(heading_key)}\n", "section")
            text.insert("end", f"{self.tr(body_key)}\n\n", "body")
        text.configure(state="disabled")
        ttk.Button(
            dialog,
            text=self.tr("close"),
            style="Accent.TButton",
            command=dialog.destroy,
        ).pack(anchor="e", padx=20, pady=(0, 16))

    def set_heading(self, name: str) -> None:
        label = self.heading_labels.get(name)
        if label:
            label.configure(text=self.tr(name))

    def apply_theme(self) -> None:
        if self.theme == "dark":
            self.dark = True
        elif self.theme == "light":
            self.dark = False
        else:
            self.dark = False
        color = self.palette
        self.root.configure(bg=color["window"])
        self.shell.configure(bg=color["window"])
        self.work_area.configure(bg=color["window"])
        self.pages.configure(bg=color["window"])

        self.sidebar.configure(bg="#111827")
        self.nav_host.configure(bg="#111827")
        for frame in self.page_frames.values():
            frame.configure(bg=color["window"])
        for frame in self.page_contents.values():
            frame.configure(bg=color["window"])
        for widget in self.root.winfo_children():
            self._apply_widget_theme(widget, color)
        self.style.configure(
            "TFrame", background=color["surface"]
        )
        self.style.configure(
            "TLabel", background=color["surface"], foreground=color["text"]
        )
        self.style.configure(
            "CardTitle.TLabel", background=color["surface"], foreground=color["text"],
            font=("TkDefaultFont", 11, "bold"),
        )
        self.style.configure(
            "PageTitle.TLabel", background=color["window"], foreground=color["text"],
            font=("TkDefaultFont", 22, "bold"),
        )
        self.style.configure(
            "Clock.TLabel", background=color["window"], foreground=color["muted"],
            font=("TkDefaultFont", 17, "bold"),
        )
        self.style.configure(
            "Muted.TLabel", background=color["surface"], foreground=color["muted"],
            font=("TkDefaultFont", 9),
        )
        self.style.configure(
            "Warning.TLabel", background=color["surface"], foreground="#d97706",
            font=("TkDefaultFont", 9, "bold"),
        )
        self.style.configure(
            "Metric.TLabel", background=color["surface"], foreground=color["text"],
            font=("TkDefaultFont", 17, "bold"),
        )
        self.style.configure(
            "TButton", background=color["surface"], foreground=color["text"],
            bordercolor=color["border"], padding=(9, 6),
        )
        self.style.map(
            "TButton",
            background=[("active", color["soft"]), ("disabled", color["surface"])],
            foreground=[("disabled", color["muted"])],
        )
        self.style.configure(
            "Accent.TButton", background=color["accent"], foreground=color["accent_text"],
            bordercolor=color["accent"], padding=(10, 7),
        )
        self.style.map("Accent.TButton", background=[("active", color["accent"])])
        self.style.configure(
            "Danger.TButton", foreground=color["danger"], padding=(9, 6)
        )
        self._set_button_style(
            "JourneyToggle.TButton", color["danger"], color["accent_text"]
        )
        self._set_button_style(
            "JourneyPause.TButton", color["soft"], color["text"]
        )
        self._set_button_style(
            "TaskToggle.TButton", color["danger"], color["accent_text"]
        )
        self._set_button_style(
            "TaskPause.TButton", color["soft"], color["text"]
        )
        self._sync_task_button_colors(force=True)
        self._sync_pomodoro_button_colors(force=True)
        self.style.configure(
            "TEntry", fieldbackground=color["surface"], foreground=color["text"],
            bordercolor=color["border"], insertcolor=color["text"],
        )
        self.style.configure(
            "Placeholder.TEntry",
            fieldbackground=color["surface"],
            foreground=color["muted"],
            bordercolor=color["border"],
            insertcolor=color["text"],
        )
        self.style.configure(
            "TCombobox", fieldbackground=color["surface"], foreground=color["text"],
            background=color["surface"], arrowcolor=color["text"],
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", color["surface"])],
            foreground=[("readonly", color["text"])],
        )
        self.style.configure(
            "Treeview", background=color["surface"], fieldbackground=color["surface"],
            foreground=color["text"], rowheight=29, bordercolor=color["border"],
        )
        self.style.configure(
            "Treeview.Heading", background=color["window"], foreground=color["muted"],
            font=("TkDefaultFont", 9, "bold"),
        )
        self.style.map(
            "Treeview", background=[("selected", color["soft"])],
            foreground=[("selected", color["text"])],
        )
        self.style.configure(
            "Horizontal.TProgressbar",
            troughcolor=color["border"],
            background=color["accent"],
            bordercolor=color["border"],
        )
        self.refresh_canvases()
        self._sync_journey_button_colors(self.today_journey(), force=True)

    def _set_button_style(self, style_name: str, background: str, foreground: str) -> None:
        self.style.configure(
            style_name,
            background=background,
            foreground=foreground,
            bordercolor=background,
            padding=(10, 7),
        )
        self.style.map(
            style_name,
            background=[("active", background), ("disabled", background)],
            foreground=[("active", foreground), ("disabled", foreground)],
        )

    def _sync_journey_button_colors(self, day: dict | None, force: bool = False) -> None:
        status = day.get("estat") if day else None
        visual_state = "paused" if status == "en_pausa" else (
            "running" if status == "en_curs" else "idle"
        )
        if visual_state == self.journey_visual_state and not force:
            return
        if self.pause_blink_after_id is not None:
            self.root.after_cancel(self.pause_blink_after_id)
            self.pause_blink_after_id = None
        self.journey_visual_state = visual_state
        self.pause_blink_phase = False
        color = self.palette
        if visual_state == "paused":
            self._set_button_style(
                "JourneyToggle.TButton", color["soft"], color["text"]
            )
            self._blink_pause_button()
            return
        background = color["accent"] if visual_state == "running" else color["danger"]
        self._set_button_style(
            "JourneyToggle.TButton", background, color["accent_text"]
        )
        self._set_button_style(
            "JourneyPause.TButton", color["soft"], color["text"]
        )

    def _blink_pause_button(self) -> None:
        if self.journey_visual_state != "paused":
            return
        self.pause_blink_phase = not self.pause_blink_phase
        background = "#b91c1c" if self.pause_blink_phase else "#ef4444"
        self._set_button_style(
            "JourneyPause.TButton", background, "#ffffff"
        )
        self.pause_blink_after_id = self.root.after(500, self._blink_pause_button)

    def _sync_task_button_colors(self, force: bool = False) -> None:
        task = self.active_task()
        visual_state = (
            "idle" if not task
            else "paused" if self._task_is_paused(task)
            else "running"
        )
        if visual_state == self.task_visual_state and not force:
            return
        if self.task_pause_blink_after_id is not None:
            self.root.after_cancel(self.task_pause_blink_after_id)
            self.task_pause_blink_after_id = None
        self.task_visual_state = visual_state
        self.task_pause_blink_phase = False
        color = self.palette
        if visual_state == "paused":
            self._set_button_style("TaskToggle.TButton", color["soft"], color["text"])
            self._blink_task_pause_button()
            return
        background = color["accent"] if visual_state == "running" else color["danger"]
        self._set_button_style("TaskToggle.TButton", background, color["accent_text"])
        self._set_button_style("TaskPause.TButton", color["soft"], color["text"])

    def _blink_task_pause_button(self) -> None:
        if self.task_visual_state != "paused":
            return
        self.task_pause_blink_phase = not self.task_pause_blink_phase
        background = "#b91c1c" if self.task_pause_blink_phase else "#ef4444"
        self._set_button_style("TaskPause.TButton", background, "#ffffff")
        self.task_pause_blink_after_id = self.root.after(
            500, self._blink_task_pause_button
        )

    def _sync_pomodoro_button_colors(self, force: bool = False) -> None:
        timer = self.pomodoro
        visual_state = (
            "idle" if timer.phase == "idle"
            else "paused" if timer.paused
            else "running"
        )
        if visual_state == self.pomodoro_visual_state and not force:
            return
        if self.pomodoro_pause_blink_after_id is not None:
            self.root.after_cancel(self.pomodoro_pause_blink_after_id)
            self.pomodoro_pause_blink_after_id = None
        self.pomodoro_visual_state = visual_state
        self.pomodoro_pause_blink_phase = False
        color = self.palette
        if visual_state == "paused":
            self._set_button_style(
                "PomodoroToggle.TButton", color["soft"], color["text"]
            )
            self._blink_pomodoro_pause_button()
            return
        background = color["accent"] if visual_state == "running" else color["danger"]
        self._set_button_style(
            "PomodoroToggle.TButton", background, color["accent_text"]
        )
        self._set_button_style(
            "PomodoroPause.TButton", color["soft"], color["text"]
        )

    def _blink_pomodoro_pause_button(self) -> None:
        if self.pomodoro_visual_state != "paused":
            return
        self.pomodoro_pause_blink_phase = not self.pomodoro_pause_blink_phase
        background = "#b91c1c" if self.pomodoro_pause_blink_phase else "#ef4444"
        self._set_button_style("PomodoroPause.TButton", background, "#ffffff")
        self.pomodoro_pause_blink_after_id = self.root.after(
            500, self._blink_pomodoro_pause_button
        )

    def _apply_widget_theme(self, widget, color: dict) -> None:
        if isinstance(widget, tk.Canvas):
            widget.configure(bg=color["canvas"])
        elif widget in getattr(self, "page_contents", {}).values():
            widget.configure(bg=color["window"])
        elif widget in getattr(self, "page_frames", {}).values():
            widget.configure(bg=color["window"])
        elif isinstance(widget, tk.Frame) and widget not in (
            self.sidebar, self.nav_host
        ):
            try:
                widget.configure(bg=color["surface"], highlightbackground=color["border"])
            except tk.TclError:
                widget.configure(bg=color["surface"])
        elif isinstance(widget, tk.Label) and widget.master not in (self.sidebar, self.nav_host):
            widget.configure(bg=color["surface"], fg=color["text"])
        elif isinstance(widget, tk.Button) and widget.master == self.nav_host:
            return
        for child in widget.winfo_children():
            self._apply_widget_theme(child, color)

    def toggle_theme(self) -> None:
        self.theme = "light" if self.dark else "dark"
        self.apply_theme()
        self.refresh()

    def toggle_language(self) -> None:
        self.language = "es" if self.language == "ca" else "ca"
        self.refresh()

    def on_date_time_format_change(self, _event=None) -> None:
        keys = ("english", "european", "iso")
        index = self.date_time_format_box.current()
        if not 0 <= index < len(keys):
            return
        try:
            custom_start = parse_date(
                self.custom_start_var.get(), self.date_time_format
            )
            custom_end = parse_date(self.custom_end_var.get(), self.date_time_format)
        except ValueError:
            custom_start = custom_end = date.today()
        self.date_time_format = keys[index]
        self.custom_start_var.set(
            format_date(custom_start.isoformat(), self.date_time_format)
        )
        self.custom_end_var.set(
            format_date(custom_end.isoformat(), self.date_time_format)
        )
        self.data["preferencies"]["dateTimeFormat"] = self.date_time_format
        self.persist()

    def on_profile_change(self, _event=None) -> None:
        index = self.profile_box.current()
        users = [user for user in self.data["usuaris"] if user.get("actiu")]
        if 0 <= index < len(users):
            self.current_user_id = users[index]["id"]
            self.refresh()

    def refresh(self) -> None:
        self.language_button.configure(text="ES" if self.language == "ca" else "CA")
        for key, button in self.nav_buttons.items():
            active = key == self.view
            button.configure(
                text=f"  {self.tr(key)}",
                bg="#283247" if active else "#111827",
                fg="white" if active else "#aab2c0",
            )
        if hasattr(self, "settings_notebook"):
            for index, key in enumerate(self.settings_tab_keys):
                self.settings_notebook.tab(index, text=self.tr(key))
        active_users = [user for user in self.data["usuaris"] if user.get("actiu")]
        profile_names = [user_display_name(user) for user in active_users]
        self.profile_box.configure(
            values=profile_names,
            width=max(19, max((len(name) for name in profile_names), default=0)),
        )
        if not any(user["id"] == self.current_user_id for user in active_users):
            self.current_user_id = active_users[0]["id"]
        current_index = next(
            (index for index, user in enumerate(active_users) if user["id"] == self.current_user_id),
            0,
        )
        self.profile_box.current(current_index)
        day = self.today_journey()
        journey_active = day is not None and day["estat"] != "finalitzada"
        self.journey_toggle_button.configure(
            text=f"{'✓' if journey_active else '▶'}  "
            f"{self.tr('finish_day' if journey_active else 'start_day')}"
        )
        self.pause_button.configure(text=self.tr("pause"))
        task_active = self.active_task() is not None
        self.task_toggle_button.configure(
            text=f"{'✓' if task_active else '▶'}  "
            f"{self.tr('finish_task' if task_active else 'start_task')}"
        )
        self.profile_label.configure(text=self.tr("person"))
        self.task_pause_button.configure(text=self.tr("task_pause"))
        if self.description_is_placeholder or not self.description_var.get():
            self._set_description_placeholder()
        self.manual_button.configure(text=f"+  {self.tr('manual')}")
        self.edit_button.configure(text=self.tr("edit"))
        self.resume_button.configure(text=self.tr("resume"))
        self.delete_button.configure(text=self.tr("delete"))
        self.pdf_button.configure(text=self.tr("pdf_short"))
        self.csv_button.configure(text=self.tr("csv_short"))
        self.change_path_button.configure(text=self.tr("change_file"))
        self.open_folder_button.configure(text=self.tr("open_folder"))
        self.import_button.configure(text=self.tr("import"))
        self.new_category_button.configure(text=f"+  {self.tr('new_category')}")
        self.edit_category_button.configure(text=self.tr("edit_category"))
        self.delete_category_button.configure(text=self.tr("delete_category"))
        self.new_employee_button.configure(text=f"+  {self.tr('new_employee')}")
        self.edit_employee_button.configure(text=self.tr("edit_employee"))
        self.delete_employee_button.configure(text=self.tr("delete_employee"))
        self.restore_employee_button.configure(text=self.tr("restore_employee"))
        self.employee_privacy_label.configure(text=self.tr("employee_privacy_notice"))
        self.environment_label.configure(
            text=f"{self.tr('environment')}: {self.environment_name()}"
        )
        self.theme_button.configure(text=self.tr("light" if self.dark else "dark"))
        self.date_time_format_label.configure(text=self.tr("date_time_format"))
        format_keys = ("english", "european", "iso")
        self.date_time_format_box.configure(
            values=tuple(self.tr(f"format_{key}") for key in format_keys)
        )
        self.date_time_format_box.current(format_keys.index(self.date_time_format))
        self.path_label.configure(text=f"{self.tr('data_file')}: {self.path}")
        self.backup_retention = normalize_backup_retention(
            self.data["preferencies"].get("backupRetention")
        )
        self.data["preferencies"]["backupRetention"] = dict(self.backup_retention)
        for period, variable in self.backup_retention_vars.items():
            variable.set(self.backup_retention[period])
        self.save_backup_settings_button.configure(
            text=self.tr("save_backup_settings")
        )
        self.refresh_backups_button.configure(text=self.tr("refresh_backups"))
        self.restore_backup_button.configure(text=self.tr("restore_backup"))
        self.backups_heading.configure(text=self.tr("available_backups"))
        self.period_label.configure(text=self.tr("period"))
        self.person_label.configure(text=self.tr("person"))
        period_keys = (
            "today", "week", "fortnight", "month", "last_month",
            "quarter", "year", "custom",
        )
        self.period_box.configure(values=tuple(self.tr(key) for key in period_keys))
        self.period_box.current(period_keys.index(self.period_key))
        self.start_date_label.configure(text=f"{self.tr('start_date')}:")
        self.custom_end_label.configure(text=f"{self.tr('end_date')}:")
        self.pomodoro_title.configure(text=self.tr("pomodoro"))
        self._refresh_pomodoro()
        for key, _variable in self.pomodoro_setting_vars:
            label = self.pomodoro_setting_vars_map[key]
            label.configure(text=self.tr(key))
        for label, key in self.section_labels:
            label.configure(text=self.tr(key))
        self._refresh_analytics_user_choices()
        self.refresh_today()
        self.refresh_categories()
        self.refresh_backup_list()
        self.refresh_employees()
        self.refresh_analytics()
        self.refresh_canvases()
        self.refresh_calendar()
        self.set_heading(self.view)

    def _clear_description_placeholder(self, _event=None) -> None:
        if self.description_is_placeholder:
            self.description_var.set("")
            self.description_is_placeholder = False
            self.description_entry.configure(style="TEntry")

    def _restore_description_placeholder(self, _event=None) -> None:
        if not self.description_var.get().strip():
            self._set_description_placeholder()

    def _set_description_placeholder(self) -> None:
        self.description_var.set(self.tr("description"))
        self.description_is_placeholder = True
        self.description_entry.configure(style="Placeholder.TEntry")

    def environment_name(self) -> str:
        if sys.platform.startswith("win"):
            return "Windows 11"
        if sys.platform.startswith("linux"):
            return "GNU/Linux"
        return platform.system()

    def today_journey(self) -> dict | None:
        return next(
            (
                item for item in reversed(self.data["jornades"])
                if item["usuariId"] == self.current_user_id and item["data"] == date.today().isoformat()
            ),
            None,
        )

    def today_tasks(self) -> list[dict]:
        day_ids = {
            day["id"] for day in self.data["jornades"]
            if day["usuariId"] == self.current_user_id and day["data"] == date.today().isoformat()
        }
        return sorted(
            (
                task for task in self.data["tasques"]
                if task["jornadaId"] in day_ids and task["usuariId"] == self.current_user_id
            ),
            key=lambda task: task.get("horaInici", ""),
        )

    def active_task(self) -> dict | None:
        return next((task for task in self.today_tasks() if not task.get("horaFi")), None)

    def _task_is_paused(self, task: dict) -> bool:
        return any(not pause.get("fi") for pause in task.get("pauses", []))

    def _pause_task(self, task: dict, reason: str) -> None:
        if not self._task_is_paused(task):
            task.setdefault("pauses", []).append(
                {"inici": current_time(), "fi": None, "motiu": reason}
            )

    def _resume_task(self, task: dict, reason: str | None = None) -> None:
        for pause in reversed(task.get("pauses", [])):
            if not pause.get("fi") and (
                reason is None or pause.get("motiu") == reason
            ):
                pause["fi"] = current_time()
                return

    def duration(self, start: str, end: str | None) -> int:
        return minutes_between(start, end or current_time())

    def assigned_minutes(self) -> int:
        return sum(
            task_minutes(task)
            for task in self.today_tasks()
        )

    def worked_minutes(self) -> int:
        day = self.today_journey()
        if not day:
            return 0
        total = minutes_between(
            day["horaIniciJornada"], day.get("horaFiJornada") or current_time()
        )
        paused = sum(
            minutes_between(pause["inici"], pause.get("fi") or current_time())
            for pause in day.get("pauses", [])
        )
        return max(0, total - paused)

    def refresh_today(self, dynamic_only: bool = False) -> None:
        day = self.today_journey()
        active_task = self.active_task()
        statuses = {
            None: "status_none",
            "en_curs": "status_running",
            "en_pausa": "status_pause",
            "finalitzada": "status_done",
        }
        self.journey_status.configure(text=self.tr(statuses.get(day.get("estat") if day else None)))
        self.journey_time.configure(
            text=(
                f"{format_time(day['horaIniciJornada'], self.date_time_format)} — "
                f"{format_time(day.get('horaFiJornada') or current_time(), self.date_time_format)}"
            )
            if day
            else "--:-- — --:--"
        )
        self.worked_value.configure(text=format_duration(self.worked_minutes()))
        self.assigned_value.configure(text=format_duration(self.assigned_minutes()))
        unassigned = self.worked_minutes() - self.assigned_minutes()
        if unassigned > 0:
            self.unassigned_label.configure(
                text=f"{self.tr('unassigned')}: {format_duration(unassigned)} · {self.tr('unassigned_warning')}",
                style="Warning.TLabel",
            )
        else:
            self.unassigned_label.configure(
                text=f"{self.tr('unassigned')}: {self.tr('unassigned_complete')}",
                style="Muted.TLabel",
            )
        self.journey_toggle_button.state(["!disabled"])
        if day and day["estat"] != "finalitzada":
            self.pause_button.state(["!disabled"])
            self.pause_button.configure(
                text=self.tr("resume") if day["estat"] == "en_pausa" else self.tr("pause")
            )
        else:
            self.pause_button.state(["disabled"])
        self.task_toggle_button.state(
            ["!disabled"]
            if active_task or (day and day["estat"] == "en_curs")
            else ["disabled"]
        )
        self.task_pause_button.state(
            ["!disabled"]
            if active_task and day and day["estat"] == "en_curs"
            else ["disabled"]
        )
        self.task_pause_button.configure(
            text=self.tr(
                "task_resume" if active_task and self._task_is_paused(active_task)
                else "task_pause"
            )
        )
        self._sync_task_button_colors()
        self._sync_journey_button_colors(day)
        if dynamic_only:
            self._render_task_tree(dynamic_only=True)
            minute_key = datetime.now().strftime("%Y-%m-%d %H:%M")
            if minute_key != self.last_dynamic_refresh_minute:
                self._render_recent_tasks()
                self._render_personal_chart()
                self.last_dynamic_refresh_minute = minute_key
            self._refresh_pomodoro()
            return
        self._render_type_picker()
        self._render_task_tree()
        self._render_recent_tasks()
        self._render_personal_chart()
        self.last_dynamic_refresh_minute = datetime.now().strftime("%Y-%m-%d %H:%M")
        self._refresh_pomodoro()

    def _render_type_picker(self) -> None:
        for child in self.type_picker.winfo_children():
            child.destroy()
        types = [item for item in self.data["tipusTasques"] if item.get("actiu")]
        for index, task_type in enumerate(types):
            name = task_type["nomEs" if self.language == "es" else "nomCa"]
            selected = task_type["id"] == self.selected_type_id
            button = tk.Button(
                self.type_picker,
                text=f"●  {name}",
                anchor="w",
                relief="solid" if selected else "flat",
                borderwidth=1 if selected else 0,
                padx=10,
                pady=8,
                fg=task_type["color"] if selected else self.palette["text"],
                bg=self.palette["soft"] if selected else self.palette["surface"],
                activebackground=self.palette["soft"],
                command=lambda item=task_type: self.select_type(item["id"]),
            )
            button.grid(row=index // 3, column=index % 3, sticky="ew", padx=4, pady=3)
            self.type_picker.grid_columnconfigure(index % 3, weight=1)

    def select_type(self, type_id: str) -> None:
        self.selected_type_id = type_id
        self._render_type_picker()

    def _render_task_tree(self, dynamic_only: bool = False) -> None:
        types = {item["id"]: item for item in self.data["tipusTasques"]}
        columns = (
            ("start", self.tr("start"), 70),
            ("end", self.tr("end"), 70),
            ("type", self.tr("type"), 135),
            ("description", self.tr("description_label"), 230),
            ("duration", self.tr("worked"), 90),
        )
        if not dynamic_only:
            for column, title, width in columns:
                indicator = ""
                if self.task_sort_column == column:
                    indicator = " ↓" if self.task_sort_descending else " ↑"
                self.task_tree.heading(
                    column,
                    text=f"{title}{indicator}",
                    command=lambda selected=column: self.sort_today_tasks(selected),
                )
                self.task_tree.column(column, width=width, minwidth=55, stretch=column == "description")
        tasks = self.today_tasks()
        if self.recent_filter:
            tasks = [
                task for task in tasks
                if (
                    task.get("tipusTascaId"),
                    task.get("descripcio", ""),
                ) == self.recent_filter
            ]
        if self.task_sort_column:
            type_names = {
                type_id: item.get("nomEs" if self.language == "es" else "nomCa", "")
                for type_id, item in types.items()
            }
            sort_keys = {
                "start": lambda task: task.get("horaInici", ""),
                "end": lambda task: task.get("horaFi") or current_time(),
                "type": lambda task: type_names.get(task["tipusTascaId"], "").casefold(),
                "description": lambda task: task.get("descripcio", "").casefold(),
                "duration": lambda task: (
                    task_minutes(task)
                ),
            }
            tasks.sort(
                key=sort_keys[self.task_sort_column],
                reverse=self.task_sort_descending,
            )
        task_ids = [task["id"] for task in tasks]
        if not dynamic_only:
            for item in self.task_tree.get_children():
                if item not in task_ids:
                    self.task_tree.delete(item)
        for task in tasks:
            task_type = types.get(task["tipusTascaId"], {})
            type_name = task_type.get("nomEs" if self.language == "es" else "nomCa", "")
            values = (
                format_time(task["horaInici"], self.date_time_format),
                (
                    format_time(task["horaFi"], self.date_time_format)
                    if task.get("horaFi")
                    else self.tr("task_pause")
                    if self._task_is_paused(task)
                    else format_time(current_time(), self.date_time_format)
                ),
                type_name,
                task.get("descripcio", ""),
                format_duration(task_minutes(task)),
            )
            if self.task_tree.exists(task["id"]):
                self.task_tree.item(task["id"], values=values)
            elif not dynamic_only:
                self.task_tree.insert(
                    "", "end", iid=task["id"], values=values
                )
        current_order = list(self.task_tree.get_children())
        if not dynamic_only and current_order != task_ids:
            for index, task_id in enumerate(task_ids):
                self.task_tree.move(task_id, "", index)

    def sort_today_tasks(self, column: str) -> None:
        if self.task_sort_column == column:
            self.task_sort_descending = not self.task_sort_descending
        else:
            self.task_sort_column = column
            self.task_sort_descending = False
        self._render_task_tree()

    def _on_task_tree_click(self, event) -> None:
        task_id = self.task_tree.identify_row(event.y)
        if not task_id:
            return
        self.task_tree.selection_set(task_id)
        self.task_tree.focus(task_id)
        if self.recent_filter:
            self.recent_filter = None
            self._render_recent_tasks()
            self._render_task_tree()

    def _render_recent_tasks(self) -> None:
        for child in self.recent_frame.winfo_children():
            child.destroy()
        tk.Label(
            self.recent_frame, text=f"{self.tr('quick')}:", bg=self.palette["surface"],
            fg=self.palette["muted"], font=("TkDefaultFont", 9),
        ).pack(side="left", padx=(2, 7))
        recent = recent_task_groups(self.data, self.current_user_id)
        for item in recent:
            type_name = self._type_name(item["tipusTascaId"])
            selected = (
                item["tipusTascaId"], item["descripcio"]
            ) == self.recent_filter
            tk.Button(
                self.recent_frame,
                text=f"{type_name} · {item['descripcio']} · Σ {format_duration(item['duradaAcumulada'])}",
                relief="flat",
                padx=9,
                pady=4,
                bg=self.palette["accent"] if selected else self.palette["soft"],
                fg=self.palette["accent_text"] if selected else self.palette["text"],
                command=lambda group=item: self.toggle_recent_filter(group),
            ).pack(side="left", padx=3)

    def toggle_recent_filter(self, group: dict) -> None:
        key = (group["tipusTascaId"], group["descripcio"])
        self.recent_filter = None if self.recent_filter == key else key
        self._render_recent_tasks()
        self._render_task_tree()

    def _render_personal_chart(self) -> None:
        self.personal_chart.delete("all")
        self.personal_legend.destroy()
        self.personal_legend = tk.Frame(self.personal_chart.master)
        self.personal_legend.pack(fill="x", padx=16, pady=(0, 14))
        distribution = self._today_distribution()
        total_minutes = sum(minutes for _task_type, minutes, _percent in distribution)
        self._draw_donut(self.personal_chart, distribution, total_minutes)
        for task_type, minutes, percent in distribution:
            row = tk.Frame(self.personal_legend, bg=self.palette["surface"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text="●", fg=task_type["color"], bg=self.palette["surface"]).pack(side="left")
            tk.Label(
                row,
                text=task_type["nomEs" if self.language == "es" else "nomCa"],
                fg=self.palette["text"], bg=self.palette["surface"],
            ).pack(side="left", padx=6)
            tk.Label(row, text=f"{percent}% · {format_duration(minutes)}", fg=self.palette["muted"], bg=self.palette["surface"]).pack(side="right")

    def _today_distribution(self) -> list[tuple[dict, int, int]]:
        tasks = self.today_tasks()
        total = sum(task_minutes(task) for task in tasks)
        result = []
        for task_type in self.data["tipusTasques"]:
            minutes = sum(
                task_minutes(task)
                for task in tasks if task["tipusTascaId"] == task_type["id"]
            )
            if minutes:
                result.append((task_type, minutes, round(minutes / total * 100) if total else 0))
        return result

    def _draw_donut(
        self,
        canvas: tk.Canvas,
        values: list[tuple],
        total_minutes: int,
        center_caption: bool = True,
    ) -> None:
        canvas.delete("all")
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 220)
        size = min(165, width - 28)
        x0 = (width - size) / 2
        y0 = 8
        x1 = x0 + size
        y1 = y0 + size
        total = sum(value[1] for value in values)
        if total:
            start = 90
            for task_type, minutes, _percent in values:
                extent = minutes / total * 360
                canvas.create_arc(
                    x0, y0, x1, y1, start=start, extent=-extent,
                    fill=task_type["color"], outline="", style="pieslice",
                )
                start -= extent
        else:
            canvas.create_oval(x0, y0, x1, y1, fill=self.palette["border"], outline="")
        inset = size * 0.31
        canvas.create_oval(
            x0 + inset, y0 + inset, x1 - inset, y1 - inset,
            fill=self.palette["canvas"], outline=self.palette["canvas"],
        )
        canvas.create_text(
            width / 2, y0 + size / 2,
            text=format_duration(total_minutes), fill=self.palette["text"],
            font=("TkDefaultFont", 13, "bold"),
        )
        if center_caption:
            canvas.create_text(
                width / 2, y0 + size / 2 + 23,
                text=self.tr("assigned"), fill=self.palette["muted"],
                font=("TkDefaultFont", 8),
            )

    def _render_daily_chart(self, values: list[tuple[str, float]]) -> None:
        canvas = self.daily_chart
        canvas.delete("all")
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 280)
        height = max(canvas.winfo_height(), 180)
        margin_left, margin_bottom, margin_top = 34, 30, 12
        chart_h = height - margin_bottom - margin_top
        chart_w = width - margin_left - 12
        maximum = max((value for _, value in values), default=1) or 1
        for index in range(4):
            y = margin_top + chart_h * index / 3
            canvas.create_line(margin_left, y, width - 8, y, fill=self.palette["border"])
            canvas.create_text(
                margin_left - 7, y, text=f"{maximum * (3 - index) / 3:.0f}",
                fill=self.palette["muted"], anchor="e", font=("TkDefaultFont", 8),
            )
        if not values:
            return
        slot = chart_w / len(values)
        bar_width = min(34, slot * 0.55)
        for index, (label, value) in enumerate(values):
            bar_h = chart_h * value / maximum
            center = margin_left + slot * (index + 0.5)
            canvas.create_rectangle(
                center - bar_width / 2, margin_top + chart_h - bar_h,
                center + bar_width / 2, margin_top + chart_h,
                fill=self.palette["accent"], outline="",
            )
            canvas.create_text(
                center, height - 12, text=label, fill=self.palette["muted"],
                font=("TkDefaultFont", 8),
            )

    def refresh_canvases(self) -> None:
        if hasattr(self, "personal_chart"):
            self._render_personal_chart()
        if hasattr(self, "analytics_donut"):
            self._draw_donut(
                self.analytics_donut,
                self.analytics_type_data(),
                self.analytics_total(),
                center_caption=False,
            )
        if hasattr(self, "daily_chart"):
            self._render_daily_chart(self.analytics_daily_data())

    def start_journey(self) -> None:
        existing = self.today_journey()
        if existing and existing["estat"] != "finalitzada":
            return
        self.data["jornades"].append(
            {
                "id": new_id("jd"),
                "usuariId": self.current_user_id,
                "data": date.today().isoformat(),
                "horaIniciJornada": current_time(),
                "horaFiJornada": None,
                "pauses": [],
                "estat": "en_curs",
            }
        )
        self.persist()

    def toggle_journey(self) -> None:
        day = self.today_journey()
        if day and day["estat"] != "finalitzada":
            self.finish_journey()
        else:
            self.start_journey()

    def toggle_pause(self) -> None:
        day = self.today_journey()
        if not day or day["estat"] == "finalitzada":
            return
        if day["estat"] == "en_pausa":
            for pause in reversed(day.get("pauses", [])):
                if not pause.get("fi"):
                    pause["fi"] = current_time()
                    break
            day["estat"] = "en_curs"
        else:
            day.setdefault("pauses", []).append({"inici": current_time(), "fi": None})
            day["estat"] = "en_pausa"
            active = self.active_task()
            if active:
                self._pause_task(active, "jornada")
            if self.pomodoro.phase == "work" and not self.pomodoro.paused:
                self.toggle_pomodoro_pause()
        if day["estat"] == "en_curs":
            active = self.active_task()
            if active:
                self._resume_task(active, "jornada")
        self.persist()

    def finish_journey(self) -> None:
        day = self.today_journey()
        if not day or day["estat"] == "finalitzada":
            return
        now = current_time()
        day["horaFiJornada"] = now
        day["estat"] = "finalitzada"
        for pause in day.get("pauses", []):
            if not pause.get("fi"):
                pause["fi"] = now
        for task in self.today_tasks():
            if not task.get("horaFi"):
                self._resume_task(task)
                task["horaFi"] = now
                task["duradaMinuts"] = task_minutes(task)
        self.pomodoro.reset()
        self.pomodoro_task_id = None
        self.persist()

    def toggle_task(self) -> None:
        active = self.active_task()
        if active:
            self.finish_active_task()
            return
        self.start_task_entry()

    def toggle_task_pause(self) -> None:
        task = self.active_task()
        day = self.today_journey()
        if not task or not day or day["estat"] != "en_curs":
            return
        was_paused = self._task_is_paused(task)
        if was_paused:
            self._resume_task(task)
        else:
            self._pause_task(task, "tasca")
        if self.pomodoro.phase == "work" and self.pomodoro_task_id == task["id"]:
            self.pomodoro.toggle_pause()
        self.persist()

    def start_task_entry(
        self,
        type_id: str | None = None,
        description: str | None = None,
    ) -> dict | None:
        day = self.today_journey()
        if not day or day["estat"] != "en_curs":
            messagebox.showinfo("RegHor", self.tr("start_first"), parent=self.root)
            return None
        if description is None:
            description = self.description_var.get().strip()
            if self.description_is_placeholder or description == self.tr("description"):
                description = ""
        if type_id is not None:
            self.selected_type_id = type_id
        task = {
            "id": new_id("task"),
            "usuariId": self.current_user_id,
            "jornadaId": day["id"],
            "tipusTascaId": self.selected_type_id,
            "horaInici": current_time(),
            "horaFi": None,
            "duradaMinuts": 0,
            "pauses": [],
            "descripcio": description or self._type_name(self.selected_type_id),
        }
        self.data["tasques"].append(task)
        self.description_var.set("")
        self.persist()
        return task

    def finish_active_task(self) -> None:
        active = self.active_task()
        if not active:
            return
        self._resume_task(active)
        active["horaFi"] = current_time()
        active["duradaMinuts"] = task_minutes(active)
        if self.pomodoro_task_id == active["id"]:
            self.pomodoro.reset()
            self.pomodoro_task_id = None
        self.persist()

    def save_pomodoro_settings(self, _event=None) -> bool:
        config_keys = {
            "work_minutes": "treballMinuts",
            "short_break_minutes": "pausaCurtaMinuts",
            "long_break_minutes": "pausaLlargaMinuts",
            "cycles_long_break": "ciclesAbansPausaLlarga",
        }
        try:
            values = [int(variable.get()) for _key, variable in self.pomodoro_setting_vars]
        except (ValueError, tk.TclError):
            messagebox.showwarning(
                "RegHor",
                self.tr("invalid_pomodoro_settings"),
                parent=self.root,
            )
            for key, variable in self.pomodoro_setting_vars:
                variable.set(self.pomodoro_config.get(config_keys[key], 25))
            return False
        if any(value < 1 or value > 120 for value in values):
            messagebox.showwarning(
                "RegHor",
                self.tr("invalid_pomodoro_settings"),
                parent=self.root,
            )
            for key, variable in self.pomodoro_setting_vars:
                variable.set(self.pomodoro_config.get(config_keys[key], 25))
            return False
        work, short_break, long_break, cycles = values
        new_config = {
            "treballMinuts": work,
            "pausaCurtaMinuts": short_break,
            "pausaLlargaMinuts": long_break,
            "ciclesAbansPausaLlarga": cycles,
        }
        if self.pomodoro.phase != "idle":
            if new_config == self.pomodoro_config:
                return True
            messagebox.showwarning(
                "RegHor",
                self.tr("invalid_pomodoro_settings"),
                parent=self.root,
            )
            return False
        if new_config == self.pomodoro_config:
            return True
        self.pomodoro_config = new_config
        self.data["configuracioPomodoro"] = self.pomodoro_config
        self.pomodoro = PomodoroTimer(work, short_break, long_break, cycles)
        atomic_save(self.data, self.path)
        self._refresh_pomodoro()
        return True

    def start_pomodoro(self) -> None:
        if self.pomodoro.phase != "idle":
            return
        day = self.today_journey()
        if not day or day["estat"] != "en_curs":
            messagebox.showinfo("RegHor", self.tr("pomodoro_need_task"), parent=self.root)
            return
        active = self.active_task()
        if active and self._task_is_paused(active):
            self._resume_task(active)
            self.persist()
        if active is None:
            template = self.pomodoro_task_template
            description = None
            if template:
                if template.get("usuariId") != self.current_user_id:
                    self.current_user_id = template["usuariId"]
                    self.refresh()
                description = template.get("descripcio", "")
            active = self.start_task_entry(
                template.get("tipusTascaId") if template else None,
                description,
            )
        if not active:
            messagebox.showinfo("RegHor", self.tr("pomodoro_need_task"), parent=self.root)
            return
        self.pomodoro_task_id = active["id"]
        self.pomodoro_task_template = {
            "usuariId": active["usuariId"],
            "tipusTascaId": active["tipusTascaId"],
            "descripcio": active["descripcio"],
        }
        self.pomodoro.start()
        self._refresh_pomodoro()

    def toggle_pomodoro_timer(self) -> None:
        if self.pomodoro.phase == "idle":
            self.start_pomodoro()
        else:
            self.reset_pomodoro()

    def toggle_pomodoro_pause(self) -> None:
        if self.pomodoro.phase == "idle":
            return
        was_paused = self.pomodoro.paused
        if self.pomodoro.phase == "work":
            task = next(
                (
                    item for item in self.data["tasques"]
                    if item["id"] == self.pomodoro_task_id
                ),
                None,
            )
            if task:
                if was_paused:
                    day = self.today_journey()
                    if day and day["estat"] == "en_pausa":
                        messagebox.showinfo(
                            "RegHor",
                            self.tr("journey_paused_first"),
                            parent=self.root,
                        )
                        return
                    self._resume_task(task)
                else:
                    self._pause_task(task, "pomodoro")
        self.pomodoro.toggle_pause()
        self.persist()

    def reset_pomodoro(self) -> None:
        if self.pomodoro.phase == "work" and self.pomodoro_task_id:
            self._close_pomodoro_task()
        self.pomodoro.reset()
        self.pomodoro_task_id = None
        self._refresh_pomodoro()

    def _close_pomodoro_task(self) -> None:
        if not self.pomodoro_task_id:
            return
        task = next(
            (item for item in self.data["tasques"] if item["id"] == self.pomodoro_task_id),
            None,
        )
        if task and not task.get("horaFi"):
            self._resume_task(task)
            task["horaFi"] = current_time()
            task["duradaMinuts"] = task_minutes(task)
        self.pomodoro_task_id = None
        self.persist()

    def _refresh_pomodoro(self) -> None:
        if not hasattr(self, "pomodoro_status"):
            return
        timer = self.pomodoro
        if timer.phase == "idle":
            status = self.tr("pomodoro_idle")
            remaining = timer.work_minutes * 60
            total = remaining
        else:
            phase_keys = {
                "work": "pomodoro_work",
                "short_break": "pomodoro_short_break",
                "long_break": "pomodoro_long_break",
            }
            status = self.tr(phase_keys[timer.phase])
            if timer.paused:
                status += f" · {self.tr('pomodoro_pause')}"
            remaining = timer.remaining
            total = {
                "work": timer.work_minutes * 60,
                "short_break": timer.short_break_minutes * 60,
                "long_break": timer.long_break_minutes * 60,
            }[timer.phase]
        self.pomodoro_status.configure(
            text=f"{status}  {remaining // 60:02d}:{remaining % 60:02d}  "
            f"·  {timer.completed_cycles}/{timer.cycles_before_long_break}"
        )
        progress = 0 if not total else (total - remaining) / total * 100
        self.pomodoro_progress.configure(value=progress)
        self.pomodoro_toggle_button.configure(
            text=self.tr(
                "pomodoro_start" if timer.phase == "idle" else "pomodoro_reset"
            )
        )
        self.pomodoro_pause_button.configure(
            text=self.tr("pomodoro_resume" if timer.paused else "pomodoro_pause")
        )
        self.pomodoro_toggle_button.state(["!disabled"])
        self.pomodoro_pause_button.state(
            ["disabled"] if timer.phase == "idle" else ["!disabled"]
        )
        self._sync_pomodoro_button_colors()
        for key, _variable in self.pomodoro_setting_vars:
            self.pomodoro_setting_vars_map[f"{key}_input"].configure(
                state="disabled" if timer.phase != "idle" else "normal"
            )

    def _on_pomodoro_event(self, result: str) -> None:
        self.root.bell()
        if result in ("short_break", "long_break"):
            self._close_pomodoro_task()
            self._refresh_pomodoro()
            messagebox.showinfo(
                "RegHor",
                self.tr("pomodoro_work_done"),
                parent=self.root,
            )
        elif result == "cycle_complete":
            self.pomodoro_task_id = None
            self._refresh_pomodoro()
            messagebox.showinfo(
                "RegHor",
                self.tr("pomodoro_break_done"),
                parent=self.root,
            )

    def _type_name(self, type_id: str) -> str:
        task_type = next((item for item in self.data["tipusTasques"] if item["id"] == type_id), {})
        return task_type.get("nomEs" if self.language == "es" else "nomCa", "")

    def selected_task(self) -> dict | None:
        selection = self.task_tree.selection()
        if not selection:
            messagebox.showinfo("RegHor", self.tr("select_task"), parent=self.root)
            return None
        task_id = selection[0]
        return next((task for task in self.data["tasques"] if task["id"] == task_id), None)

    def delete_selected_task(self) -> None:
        task = self.selected_task()
        if not task:
            return
        if messagebox.askyesno("RegHor", self.tr("confirm_delete"), parent=self.root):
            self.data["tasques"] = [item for item in self.data["tasques"] if item["id"] != task["id"]]
            self.persist()

    def resume_selected_task(self) -> None:
        task = self.selected_task()
        if task:
            self.resume_task(task)

    def resume_task(self, task: dict) -> None:
        self.resume_recent_task(task)

    def resume_recent_task(self, task: dict) -> None:
        day = self.today_journey()
        if not day or day["estat"] != "en_curs":
            messagebox.showinfo("RegHor", self.tr("start_first"), parent=self.root)
            return
        active = self.active_task()
        if active:
            self._resume_task(active)
            active["horaFi"] = current_time()
            active["duradaMinuts"] = task_minutes(active)
            if self.pomodoro_task_id == active["id"]:
                self.pomodoro.reset()
                self.pomodoro_task_id = None
        self.selected_type_id = task["tipusTascaId"]
        self.description_var.set(task.get("descripcio", ""))
        self._render_type_picker()
        self.toggle_task()

    def open_manual_task(self) -> None:
        self.open_task_editor()

    def edit_selected_task(self) -> None:
        task = self.selected_task()
        if task:
            self.open_task_editor(task)

    def open_task_editor(
        self, task: dict | None = None, task_date: str | None = None
    ) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("edit") if task else self.tr("manual"))
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        type_names = [self._type_name(item["id"]) for item in self.data["tipusTasques"]]
        type_var = tk.StringVar(value=self._type_name(task["tipusTascaId"]) if task else type_names[0])
        desc_var = tk.StringVar(value=task.get("descripcio", "") if task else "")
        journeys = {item["id"]: item for item in self.data["jornades"]}
        task_journey = journeys.get(task.get("jornadaId")) if task else None
        task_date = (
            task_journey.get("data", date.today().isoformat())
            if task_journey else task_date or date.today().isoformat()
        )
        date_var = tk.StringVar(
            value=format_date(task_date, self.date_time_format)
        )
        start_var = tk.StringVar(value=task.get("horaInici", "09:00") if task else "09:00")
        if task:
            start_var.set(format_time(task.get("horaInici", "09:00"), self.date_time_format))
            end_var = tk.StringVar(
                value=format_time(
                    task.get("horaFi") or current_time(), self.date_time_format
                )
            )
        else:
            start_var.set(format_time("09:00", self.date_time_format))
            end_var = tk.StringVar(
                value=format_time("10:00", self.date_time_format)
            )
        labels = (
            ("type", type_var),
            ("description_label", desc_var),
            ("date", date_var),
            ("start", start_var),
            ("end", end_var),
        )
        for row, (key, variable) in enumerate(labels):
            ttk.Label(frame, text=self.tr(key)).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
            if key == "type":
                widget = ttk.Combobox(frame, textvariable=variable, values=type_names, state="readonly", width=34)
            elif key == "date":
                date_controls = ttk.Frame(frame)
                date_controls.grid(row=row, column=1, sticky="w", pady=6)
                widget = ttk.Entry(
                    date_controls, textvariable=variable, width=29
                )
                widget.pack(side="left")
                date_calendar_button = ttk.Button(
                    date_controls,
                    text="▦",
                    width=2,
                    command=lambda: self._show_date_picker(
                        date_var,
                        date_calendar_button,
                        title_key="date",
                        parent=dialog,
                    ),
                )
                date_calendar_button.pack(side="left", padx=(5, 0))
            else:
                widget = ttk.Entry(frame, textvariable=variable, width=37)
            if key != "date":
                widget.grid(row=row, column=1, sticky="ew", pady=6)
        buttons = ttk.Frame(frame)
        buttons.grid(row=len(labels), column=0, columnspan=2, sticky="e", pady=(12, 0))

        def save_task() -> None:
            try:
                selected_date = parse_date(
                    date_var.get().strip(), self.date_time_format
                )
            except ValueError:
                messagebox.showerror(
                    "RegHor", self.tr("invalid_dates"), parent=dialog
                )
                return
            try:
                start_time = parse_time(start_var.get(), self.date_time_format)
                end_time = parse_time(end_var.get(), self.date_time_format)
            except ValueError:
                messagebox.showerror(
                    "RegHor", self.tr("invalid_time_format"), parent=dialog
                )
                return
            selected_type = next(
                (item for item in self.data["tipusTasques"] if self._type_name(item["id"]) == type_var.get()),
                self.data["tipusTasques"][0],
            )
            user_id = task.get("usuariId", self.current_user_id) if task else self.current_user_id
            day = self._journey_for_task_date(
                user_id,
                selected_date.isoformat(),
                start_time,
                end_time,
            )
            if task:
                for pause in task.get("pauses", []):
                    if not pause.get("fi"):
                        pause["fi"] = end_time
                task.update(
                    {
                        "jornadaId": day["id"],
                        "tipusTascaId": selected_type["id"],
                        "descripcio": desc_var.get().strip(),
                        "horaInici": start_time,
                        "horaFi": end_time,
                    }
                )
                task["duradaMinuts"] = (
                    task_minutes(task)
                    if task.get("pauses")
                    else minutes_between(start_time, end_time)
                )
            else:
                self.data["tasques"].append(
                    {
                        "id": new_id("task"),
                        "usuariId": user_id,
                        "jornadaId": day["id"],
                        "tipusTascaId": selected_type["id"],
                        "horaInici": start_time,
                        "horaFi": end_time,
                        "duradaMinuts": minutes_between(start_time, end_time),
                        "pauses": [],
                        "descripcio": desc_var.get().strip() or self._type_name(selected_type["id"]),
                    }
                )
            dialog.destroy()
            self.persist()

        ttk.Button(buttons, text=self.tr("cancel"), command=dialog.destroy).pack(side="right", padx=4)
        ttk.Button(buttons, text=self.tr("save"), style="Accent.TButton", command=save_task).pack(side="right", padx=4)
        dialog.wait_visibility()
        dialog.focus_set()

    def _journey_for_task_date(
        self, user_id: str, task_date: str, start_time: str, end_time: str
    ) -> dict:
        existing = next(
            (
                item for item in self.data["jornades"]
                if item["usuariId"] == user_id and item["data"] == task_date
            ),
            None,
        )
        if existing:
            return existing
        journey = {
            "id": new_id("jd"),
            "usuariId": user_id,
            "data": task_date,
            "horaIniciJornada": start_time,
            "horaFiJornada": end_time,
            "pauses": [],
            "estat": "finalitzada",
        }
        self.data["jornades"].append(journey)
        return journey

    def refresh_employees(self) -> None:
        if not hasattr(self, "employee_tree"):
            return
        selected = getattr(self, "_employee_focus_id", None)
        if selected is None and self.employee_tree.selection():
            selected = self.employee_tree.selection()[0]
        self.employee_tree.delete(*self.employee_tree.get_children())
        columns = (
            ("name", self.tr("person"), 160),
            ("status", self.tr("employee_status"), 80),
            ("worked", self.tr("worked"), 90),
            ("tasks", self.tr("count"), 70),
        )
        for column, heading, width in columns:
            self.employee_tree.heading(column, text=heading)
            self.employee_tree.column(column, width=width, minwidth=55)
        for user in self.data["usuaris"]:
            stats = employee_summary(self.data, user["id"])
            self.employee_tree.insert(
                "",
                "end",
                iid=user["id"],
                values=(
                    user_display_name(user),
                    self.tr("active" if user.get("actiu", True) else "archived"),
                    format_duration(stats["workedMinutes"]),
                    stats["taskCount"],
                ),
            )
        if selected and self.employee_tree.exists(selected):
            self.employee_tree.selection_set(selected)
            self.employee_tree.focus(selected)
        elif self.employee_tree.get_children():
            first = self.employee_tree.get_children()[0]
            self.employee_tree.selection_set(first)
            self.employee_tree.focus(first)
        self._employee_focus_id = None
        user = self.selected_employee()
        self.delete_employee_button.state(
            ["!disabled"] if user else ["disabled"]
        )
        self.restore_employee_button.state(
            ["!disabled"] if user and not user.get("actiu", True) else ["disabled"]
        )
        self.refresh_employee_summary()

    def selected_employee(self) -> dict | None:
        selection = self.employee_tree.selection()
        if not selection:
            return None
        return next(
            (item for item in self.data["usuaris"] if item.get("id") == selection[0]),
            None,
        )

    def refresh_employee_summary(self, _event=None) -> None:
        user = self.selected_employee()
        if not user:
            self.employee_summary_label.configure(text="")
            self.employee_photo_label.configure(image="", text="")
            self.employee_photo_label.image = None
            return
        stats = employee_summary(self.data, user["id"])
        lines = [
            f"{self.tr('employee_summary')}: {user_display_name(user)}",
            f"{self.tr('active' if user.get('actiu', True) else 'archived')}",
            f"{self.tr('summary_worked')}: {format_duration(stats['workedMinutes'])}",
            f"{stats['taskCount']} {self.tr('summary_tasks')}",
        ]
        if stats["byType"]:
            lines.append(f"{self.tr('summary_by_type')}:")
            for item in stats["byType"]:
                lines.append(
                    f"  {self._type_name(item['id'])}: {format_duration(item['minutes'])}"
                )
        hidden_fields = False
        if user.get("mostrarAdreca") and user.get("adreca"):
            lines.append(f"{self.tr('address')}: {user['adreca']}")
        elif user.get("adreca"):
            hidden_fields = True
        if user.get("mostrarAniversari") and user.get("aniversari"):
            lines.append(
                f"{self.tr('birthday')}: "
                f"{format_date(user['aniversari'], self.date_time_format)}"
            )
        elif user.get("aniversari"):
            hidden_fields = True
        if hidden_fields:
            lines.append(self.tr("summary_hidden"))
        self.employee_summary_label.configure(text="\n".join(lines))
        try:
            photo = self._decode_profile_photo(user.get("fotoBase64", ""), (96, 96))
        except (OSError, ValueError, Image.DecompressionBombError):
            self.employee_photo_label.configure(
                image="",
                text=self.tr("photo_invalid_stored")
                if user.get("fotoBase64")
                else "",
            )
            self.employee_photo_label.image = None
        else:
            self.employee_photo_label.configure(image=photo, text="")
            self.employee_photo_label.image = photo
    def _decode_profile_photo(self, encoded: str, size: tuple[int, int]):
        encoded = str(encoded or "")
        if not encoded:
            raise ValueError("No s'ha definit cap fotografia.")
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(io.BytesIO(raw)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(image, master=self.root)

    def create_employee(self) -> None:
        self.open_employee_editor()

    def edit_employee(self) -> None:
        user = self.selected_employee()
        if user:
            self.open_employee_editor(user)

    def delete_selected_employee(self) -> None:
        user = self.selected_employee()
        if not user:
            return
        if not messagebox.askyesno(
            "RegHor",
            self.tr("confirm_delete_employee").format(
                name=user_display_name(user)
            ),
            parent=self.root,
        ):
            return
        if user.get("actiu", True) and not any(
            item.get("actiu", True) and item["id"] != user["id"]
            for item in self.data["usuaris"]
        ):
            messagebox.showerror(
                "RegHor", self.tr("last_active_employee"), parent=self.root
            )
            return
        try:
            delete_user(self.data, user["id"])
        except ValueError as error:
            messagebox.showerror("RegHor", str(error), parent=self.root)
            return
        if self.current_user_id == user["id"]:
            self.current_user_id = next(
                item["id"] for item in self.data["usuaris"] if item.get("actiu")
            )
        self._employee_focus_id = None
        self.persist()

    def restore_selected_employee(self) -> None:
        user = self.selected_employee()
        if not user or user.get("actiu", True):
            return
        if not messagebox.askyesno(
            "RegHor", self.tr("confirm_restore_employee"), parent=self.root
        ):
            return
        try:
            set_user_active(self.data, user["id"], True)
        except ValueError as error:
            messagebox.showerror("RegHor", str(error), parent=self.root)
            return
        self._employee_focus_id = user["id"]
        self.persist()

    def open_employee_editor(self, user: dict | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("edit_employee") if user else self.tr("new_employee"))
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        form = ttk.Frame(dialog, padding=18)
        form.pack(fill="both", expand=True)
        form.grid_columnconfigure(1, weight=1)
        name_var = tk.StringVar(value=user.get("nom", "") if user else "")
        surnames_var = tk.StringVar(value=user.get("cognoms", "") if user else "")
        address_var = tk.StringVar(value=user.get("adreca", "") if user else "")
        birthday_var = tk.StringVar(
            value=format_date(user["aniversari"], self.date_time_format)
            if user and user.get("aniversari")
            else ""
        )
        photo_var = tk.StringVar(value=user.get("fotoBase64", "") if user else "")
        show_address_var = tk.BooleanVar(
            value=user.get("mostrarAdreca", False) if user else False
        )
        show_birthday_var = tk.BooleanVar(
            value=user.get("mostrarAniversari", False) if user else False
        )
        fields = (
            (self.tr("first_name"), name_var),
            (self.tr("surnames"), surnames_var),
            (self.tr("address"), address_var),
            (self.tr("birthday_input"), birthday_var),
        )
        for row, (label, variable) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=5)
            ttk.Entry(form, textvariable=variable, width=42).grid(
                row=row, column=1, sticky="ew", padx=(12, 0), pady=5
            )
        ttk.Label(form, text=self.tr("photo")).grid(
            row=4, column=0, sticky="nw", pady=7
        )
        photo_area = ttk.Frame(form)
        photo_area.grid(row=4, column=1, sticky="w", padx=(12, 0), pady=7)
        photo_preview = ttk.Label(photo_area, width=14)
        photo_preview.pack(side="left", padx=(0, 10))

        def display_photo() -> None:
            try:
                preview = self._decode_profile_photo(photo_var.get(), (96, 96))
            except (OSError, ValueError, Image.DecompressionBombError):
                photo_preview.configure(
                    image="",
                    text=self.tr("photo_invalid_stored") if photo_var.get() else "",
                )
                photo_preview.image = None
            else:
                photo_preview.configure(image=preview, text="")
                photo_preview.image = preview

        def choose_photo() -> None:
            selected = filedialog.askopenfilename(
                parent=dialog,
                title=self.tr("choose_photo"),
                filetypes=(
                    ("Imatges", "*.png *.jpg *.jpeg *.gif *.webp"),
                    ("Tots els fitxers", "*"),
                ),
            )
            if not selected:
                return
            try:
                with Image.open(selected) as source:
                    image = ImageOps.exif_transpose(source).convert("RGB")
                image.thumbnail((256, 256), Image.Resampling.LANCZOS)
                buffer = io.BytesIO()
                image.save(buffer, format="JPEG", quality=82, optimize=True)
            except (OSError, ValueError, Image.DecompressionBombError) as error:
                messagebox.showerror(
                    "RegHor", f"{self.tr('invalid_photo')}\n{error}", parent=dialog
                )
                return
            photo_var.set(base64.b64encode(buffer.getvalue()).decode("ascii"))
            display_photo()

        def clear_photo() -> None:
            photo_var.set("")
            display_photo()

        ttk.Button(photo_area, text=self.tr("choose_photo"), command=choose_photo).pack(
            side="left"
        )
        ttk.Button(
            photo_area,
            text=self.tr("clear_photo"),
            command=clear_photo,
        ).pack(side="left", padx=(6, 0))
        display_photo()
        ttk.Checkbutton(
            form, text=self.tr("show_address"), variable=show_address_var
        ).grid(row=5, column=1, sticky="w", padx=(12, 0), pady=4)
        ttk.Checkbutton(
            form, text=self.tr("show_birthday"), variable=show_birthday_var
        ).grid(row=6, column=1, sticky="w", padx=(12, 0), pady=4)
        buttons = ttk.Frame(form)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", pady=(14, 0))

        def save() -> None:
            birthday = birthday_var.get().strip()
            if birthday:
                try:
                    birthday = parse_date(birthday, self.date_time_format).isoformat()
                except ValueError:
                    messagebox.showerror(
                        "RegHor", self.tr("invalid_dates"), parent=dialog
                    )
                    return
            try:
                saved = save_user_profile(
                    self.data,
                    user,
                    {
                        "nom": name_var.get(),
                        "cognoms": surnames_var.get(),
                        "adreca": address_var.get(),
                        "aniversari": birthday,
                        "fotoBase64": photo_var.get(),
                        "mostrarAdreca": show_address_var.get(),
                        "mostrarAniversari": show_birthday_var.get(),
                    },
                )
            except ValueError as error:
                messagebox.showerror("RegHor", str(error), parent=dialog)
                return
            self._employee_focus_id = saved["id"]
            dialog.destroy()
            self.persist()

        ttk.Button(buttons, text=self.tr("cancel"), command=dialog.destroy).pack(
            side="right", padx=4
        )
        ttk.Button(buttons, text=self.tr("save"), style="Accent.TButton", command=save).pack(
            side="right", padx=4
        )
        dialog.wait_visibility()
        dialog.focus_set()

    def refresh_categories(self) -> None:
        if not hasattr(self, "category_tree"):
            return
        self.category_tree.delete(*self.category_tree.get_children())
        columns = (
            ("name_ca", self.tr("name_ca"), 190),
            ("name_es", self.tr("name_es"), 190),
            ("color", self.tr("color"), 90),
            ("active", "Activa" if self.language == "ca" else "Activa", 70),
        )
        for column, heading, width in columns:
            self.category_tree.heading(column, text=heading)
            self.category_tree.column(column, width=width, minwidth=65, stretch=column != "color")
        for category in self.data["tipusTasques"]:
            self.category_tree.insert(
                "", "end", iid=category["id"],
                values=(
                    category.get("nomCa", ""),
                    category.get("nomEs", ""),
                    category.get("color", ""),
                    "Sí" if category.get("actiu", True) else "No",
                ),
            )

    def selected_category(self) -> dict | None:
        selection = self.category_tree.selection()
        if not selection:
            messagebox.showinfo("RegHor", self.tr("select_task"), parent=self.root)
            return None
        category_id = selection[0]
        return next(
            (item for item in self.data["tipusTasques"] if item["id"] == category_id),
            None,
        )

    def create_category(self) -> None:
        self.open_category_editor()

    def edit_category(self) -> None:
        category = self.selected_category()
        if category:
            self.open_category_editor(category)

    def open_category_editor(self, category: dict | None = None) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title(self.tr("edit_category") if category else self.tr("new_category"))
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        ca_var = tk.StringVar(value=category.get("nomCa", "") if category else "")
        es_var = tk.StringVar(value=category.get("nomEs", "") if category else "")
        color_var = tk.StringVar(value=category.get("color", "#6857df") if category else "#6857df")
        active_var = tk.BooleanVar(value=category.get("actiu", True) if category else True)

        for row, (key, variable) in enumerate(
            (("name_ca", ca_var), ("name_es", es_var))
        ):
            ttk.Label(frame, text=self.tr(key)).grid(
                row=row, column=0, sticky="w", padx=(0, 12), pady=6
            )
            ttk.Entry(frame, textvariable=variable, width=38).grid(
                row=row, column=1, sticky="ew", pady=6
            )

        ttk.Label(frame, text=self.tr("color")).grid(
            row=2, column=0, sticky="w", padx=(0, 12), pady=6
        )
        color_button = tk.Button(
            frame,
            textvariable=color_var,
            bg=color_var.get(),
            fg="white",
            width=28,
            command=lambda: self.choose_category_color(dialog, color_var, color_button),
        )
        color_button.grid(row=2, column=1, sticky="ew", pady=6)
        ttk.Checkbutton(
            frame,
            text="Activa" if self.language == "ca" else "Activa",
            variable=active_var,
        ).grid(row=3, column=1, sticky="w", pady=6)
        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))

        def save_category() -> None:
            name_ca = ca_var.get().strip()
            name_es = es_var.get().strip()
            color = color_var.get().strip()
            if not name_ca or not name_es:
                messagebox.showerror("RegHor", "Cal indicar el nom en català i castellà.", parent=dialog)
                return
            if len(color) != 7 or not color.startswith("#"):
                messagebox.showerror("RegHor", "El color ha de ser un codi hexadecimal.", parent=dialog)
                return
            try:
                int(color[1:], 16)
            except ValueError:
                messagebox.showerror("RegHor", "El color ha de ser un codi hexadecimal.", parent=dialog)
                return
            try:
                save_task_type(
                    self.data,
                    category,
                    {
                        "nomCa": name_ca,
                        "nomEs": name_es,
                        "color": color,
                        "actiu": active_var.get(),
                    },
                )
            except ValueError as error:
                messagebox.showerror("RegHor", str(error), parent=dialog)
                return
            dialog.destroy()
            self.persist()

        ttk.Button(buttons, text=self.tr("cancel"), command=dialog.destroy).pack(
            side="right", padx=4
        )
        ttk.Button(
            buttons, text=self.tr("save"), style="Accent.TButton", command=save_category
        ).pack(side="right", padx=4)
        dialog.wait_visibility()
        dialog.focus_set()

    def choose_category_color(self, dialog, color_var, button) -> None:
        selected = colorchooser.askcolor(
            color=color_var.get(), parent=dialog, title=self.tr("color")
        )[1]
        if selected:
            color_var.set(selected)
            button.configure(bg=selected)

    def delete_category(self) -> None:
        category = self.selected_category()
        if not category:
            return
        if messagebox.askyesno(
            "RegHor", self.tr("confirm_delete_category"), parent=self.root
        ):
            try:
                result = delete_task_type(self.data, category["id"])
            except ValueError as error:
                messagebox.showerror("RegHor", str(error), parent=self.root)
                return
            active_types = [
                item for item in self.data["tipusTasques"] if item.get("actiu", True)
            ]
            if self.selected_type_id == category["id"] and active_types:
                self.selected_type_id = active_types[0]["id"]
            self.persist()
            messagebox.showinfo(
                "RegHor",
                self.tr("category_archived" if result == "archived" else "category_deleted"),
                parent=self.root,
            )

    def _refresh_analytics_user_choices(self) -> None:
        if not hasattr(self, "analytics_user_box"):
            return
        active_users = [
            user for user in self.data["usuaris"] if user.get("actiu", True)
        ]
        name_counts = {}
        for user in active_users:
            name = user_display_name(user)
            name_counts[name] = name_counts.get(name, 0) + 1
        labels_by_id = {}
        all_team_label = self.tr("all_team")
        for user in active_users:
            name = user_display_name(user)
            labels_by_id[user["id"]] = (
                f"{name} · {user['id'][-4:]}"
                if name_counts[name] > 1 or name == all_team_label
                else name
            )
        self.analytics_user_by_label = {all_team_label: None}
        self.analytics_user_by_label.update(
            {labels_by_id[user["id"]]: user["id"] for user in active_users}
        )
        users = [all_team_label] + list(labels_by_id.values())
        self.analytics_user_box.configure(values=users)
        if self.analytics_user_var.get() not in users:
            self.analytics_user_var.set(
                self.tr("all_team")
                if self.user["rol"] == "admin"
                else labels_by_id.get(self.user["id"], "")
            )
        self.analytics_user_box.configure(state="readonly" if self.user["rol"] == "admin" else "disabled")
        if self.user["rol"] != "admin":
            self.analytics_user_var.set(labels_by_id.get(self.user["id"], ""))
        period_keys = (
            "today", "week", "fortnight", "month", "last_month",
            "quarter", "year", "custom",
        )
        self.period_box.configure(values=tuple(self.tr(key) for key in period_keys))
        self.period_box.current(period_keys.index(self.period_key))

    def _analytics_range(self) -> tuple[date, date]:
        period = self.period_key
        today = date.today()
        if period == "week":
            return today - timedelta(days=6), today
        if period == "fortnight":
            return today - timedelta(days=13), today
        if period == "month":
            return today.replace(day=1), today
        if period == "last_month":
            first_this_month = today.replace(day=1)
            last_previous_month = first_this_month - timedelta(days=1)
            return last_previous_month.replace(day=1), last_previous_month
        if period == "quarter":
            first_month = ((today.month - 1) // 3) * 3 + 1
            return today.replace(month=first_month, day=1), today
        if period == "year":
            return today.replace(month=1, day=1), today
        if period == "custom":
            try:
                start = parse_date(
                    self.custom_start_var.get(), self.date_time_format
                )
                end = parse_date(self.custom_end_var.get(), self.date_time_format)
                return min(start, end), max(start, end)
            except (TypeError, ValueError):
                return today, today
        return today, today

    def _set_analytics_dates(self, start: date, end: date) -> None:
        self.custom_start_var.set(
            format_date(start.isoformat(), self.date_time_format)
        )
        self.custom_end_var.set(
            format_date(end.isoformat(), self.date_time_format)
        )

    def on_period_change(self, _event=None) -> None:
        keys = (
            "today", "week", "fortnight", "month", "last_month",
            "quarter", "year", "custom",
        )
        index = self.period_box.current()
        if 0 <= index < len(keys):
            self.period_key = keys[index]
        if self.period_key != "custom":
            self._set_analytics_dates(*self._analytics_range())
        self.refresh_analytics()

    def on_custom_date_change(self, _event=None) -> None:
        try:
            start = parse_date(
                self.custom_start_var.get().strip(), self.date_time_format
            )
            end = parse_date(self.custom_end_var.get().strip(), self.date_time_format)
        except (TypeError, ValueError):
            messagebox.showwarning(
                "RegHor", self.tr("invalid_dates"), parent=self.root
            )
            return
        if end < start:
            start, end = end, start
        self._set_analytics_dates(start, end)
        self.period_key = "custom"
        self.period_box.current(7)
        self.refresh_analytics()

    def _show_date_picker(
        self,
        variable: tk.StringVar,
        anchor,
        after_select=None,
        title_key: str | None = None,
        parent=None,
    ) -> None:
        try:
            selected = parse_date(variable.get(), self.date_time_format)
        except (TypeError, ValueError):
            selected = date.today()
        parent = parent or self.root
        window = tk.Toplevel(parent)
        window.title(
            self.tr(
                title_key
                or (
                    "start_date" if variable is self.custom_start_var
                    else "end_date" if variable is self.custom_end_var
                    else "date"
                )
            )
        )
        window.transient(parent)
        window.resizable(False, False)
        container = ttk.Frame(window, padding=10)
        container.pack(fill="both", expand=True)
        header = ttk.Frame(container)
        header.grid(row=0, column=0, columnspan=7, sticky="ew", pady=(0, 7))
        month_label = ttk.Label(header, anchor="center")
        month_label.pack(side="left", fill="x", expand=True)
        month_state = {"year": selected.year, "month": selected.month}
        weekdays = CALENDAR_WEEKDAYS[self.language]
        for column, weekday in enumerate(weekdays):
            ttk.Label(
                container, text=weekday, anchor="center", width=4
            ).grid(row=1, column=column, padx=1, pady=(0, 3))
        days_frame = ttk.Frame(container)
        days_frame.grid(row=2, column=0, columnspan=7)

        def move_month(delta: int) -> None:
            month_state["month"] += delta
            if month_state["month"] < 1:
                month_state["month"] = 12
                month_state["year"] -= 1
            elif month_state["month"] > 12:
                month_state["month"] = 1
                month_state["year"] += 1
            render_month()

        ttk.Button(header, text="<", width=3, command=lambda: move_month(-1)).pack(
            side="left", before=month_label
        )
        ttk.Button(header, text=">", width=3, command=lambda: move_month(1)).pack(
            side="right"
        )

        def choose_day(day: int) -> None:
            chosen = date(month_state["year"], month_state["month"], day)
            variable.set(format_date(chosen.isoformat(), self.date_time_format))
            window.destroy()
            if after_select:
                after_select()

        def render_month() -> None:
            month_label.configure(
                text=f"{CALENDAR_MONTHS[self.language][month_state['month'] - 1]} "
                f"{month_state['year']}"
            )
            for child in days_frame.winfo_children():
                child.destroy()
            weeks = calendar.Calendar(
                firstweekday=calendar.MONDAY
            ).monthdayscalendar(month_state["year"], month_state["month"])
            for row, week in enumerate(weeks):
                for column, day in enumerate(week):
                    if day:
                        this_date = date(
                            month_state["year"], month_state["month"], day
                        )
                        ttk.Button(
                            days_frame,
                            text=str(day),
                            width=3,
                            style=(
                                "Accent.TButton" if this_date == selected else "TButton"
                            ),
                            command=lambda value=day: choose_day(value),
                        ).grid(row=row, column=column, padx=1, pady=1)
                    else:
                        ttk.Label(days_frame, text="", width=4).grid(
                            row=row, column=column
                        )

        render_month()
        window.update_idletasks()
        x = anchor.winfo_rootx()
        y = anchor.winfo_rooty() + anchor.winfo_height()
        x = max(0, min(x, window.winfo_screenwidth() - window.winfo_reqwidth()))
        y = max(0, min(y, window.winfo_screenheight() - window.winfo_reqheight()))
        window.geometry(f"+{x}+{y}")
        window.grab_set()
        window.focus_set()

    def analytics_entries(self) -> list[dict]:
        start, end = self._analytics_range()
        selected_user = self.analytics_user_var.get()
        user_id = self.analytics_user_by_label.get(selected_user)
        journeys = [
            item for item in self.data["jornades"]
            if start.isoformat() <= item["data"] <= end.isoformat()
            and (user_id is None or item["usuariId"] == user_id)
        ]
        journey_ids = {item["id"] for item in journeys}
        return [item for item in self.data["tasques"] if item["jornadaId"] in journey_ids]

    def analytics_type_data(self) -> list[tuple[dict, int, int]]:
        entries = self.analytics_entries()
        total = sum(task_minutes(item) for item in entries)
        result = []
        for task_type in self.data["tipusTasques"]:
            minutes = sum(
                task_minutes(item)
                for item in entries
                if item["tipusTascaId"] == task_type["id"]
            )
            if minutes:
                result.append((task_type, minutes, round(minutes / total * 100) if total else 0))
        return result

    def analytics_total(self) -> int:
        return sum(item[1] for item in self.analytics_type_data())

    def analytics_daily_data(self) -> list[tuple[str, float]]:
        entries = self.analytics_entries()
        journeys = {item["id"]: item for item in self.data["jornades"]}
        grouped = {}
        for task in entries:
            day = journeys.get(task["jornadaId"], {}).get("data")
            if day:
                minutes = task_minutes(task)
                grouped[day] = grouped.get(day, 0) + minutes
        date_pattern = "%m/%d" if self.date_time_format == "english" else (
            "%d/%m" if self.date_time_format == "european" else "%m-%d"
        )
        return [
            (date.fromisoformat(key).strftime(date_pattern), value / 60)
            for key, value in sorted(grouped.items())
        ]

    def refresh_analytics(self) -> None:
        if not hasattr(self, "analytics_tree"):
            return
        self._refresh_analytics_user_choices()
        for label, key in self.section_labels:
            label.configure(text=self.tr(key))
        for item in self.analytics_tree.get_children():
            self.analytics_tree.delete(item)
        type_names = {"type": self.tr("type"), "count": self.tr("count"), "hours": self.tr("hours"), "percent": self.tr("percent")}
        for column, title in type_names.items():
            self.analytics_tree.heading(column, text=title)
            self.analytics_tree.column(column, width=145, anchor="w")
        entries = self.analytics_entries()
        totals = {task_type["id"]: 0 for task_type in self.data["tipusTasques"]}
        counts = {task_type["id"]: 0 for task_type in self.data["tipusTasques"]}
        for task in entries:
            totals[task["tipusTascaId"]] = totals.get(task["tipusTascaId"], 0) + task_minutes(task)
            counts[task["tipusTascaId"]] = counts.get(task["tipusTascaId"], 0) + 1
        total = sum(totals.values())
        for task_type in self.data["tipusTasques"]:
            minutes = totals.get(task_type["id"], 0)
            if minutes:
                self.analytics_tree.insert(
                    "",
                    "end",
                    values=(
                        task_type["nomEs" if self.language == "es" else "nomCa"],
                        counts[task_type["id"]],
                        format_duration(minutes),
                        f"{round(minutes / total * 100) if total else 0}%",
                    ),
                )
        analytics_types = self.analytics_type_data()
        self._draw_donut(
            self.analytics_donut,
            analytics_types,
            total,
            center_caption=False,
        )
        self._render_analytics_legend(analytics_types)
        self._render_daily_chart(self.analytics_daily_data())

    def _render_analytics_legend(self, values: list[tuple]) -> None:
        for child in self.analytics_legend.winfo_children():
            child.destroy()
        for task_type, minutes, percent in values:
            row = tk.Frame(self.analytics_legend, bg=self.palette["surface"])
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text="●",
                fg=task_type["color"],
                bg=self.palette["surface"],
                font=("TkDefaultFont", 11, "bold"),
            ).pack(side="left")
            tk.Label(
                row,
                text=task_type["nomEs" if self.language == "es" else "nomCa"],
                fg=self.palette["text"],
                bg=self.palette["surface"],
                anchor="w",
            ).pack(side="left", padx=6)
            tk.Label(
                row,
                text=f"{percent}% · {format_duration(minutes)}",
                fg=self.palette["muted"],
                bg=self.palette["surface"],
            ).pack(side="right")

    def persist(self) -> None:
        atomic_save(self.data, self.path)
        self._create_periodic_backups()
        self.refresh()

    def change_data_path(self) -> None:
        selected = filedialog.asksaveasfilename(
            parent=self.root,
            title=self.tr("change_file"),
            initialfile=FILE_NAME,
            defaultextension=".json",
            filetypes=(("RegHor JSON", "*.json"),),
        )
        if not selected:
            return
        new_path = Path(selected)
        if new_path.resolve() != self.path.resolve():
            if new_path.exists():
                if not messagebox.askyesno(
                    "RegHor",
                    f"{new_path} ja existeix. Vols substituir-lo amb les dades actuals?",
                    parent=self.root,
                ):
                    return
            self.path = new_path
            atomic_save(self.data, self.path)
            self._create_periodic_backups()
            self.refresh()

    def open_data_folder(self) -> None:
        folder = str(self.path.parent)
        try:
            if sys.platform.startswith("win"):
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except OSError as error:
            messagebox.showerror("RegHor", str(error), parent=self.root)

    def import_json(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self.root,
            title=self.tr("import"),
            filetypes=(("RegHor JSON", "*.json"), ("JSON", "*.json")),
        )
        if not selected:
            return
        try:
            with open(selected, "r", encoding="utf-8-sig") as handle:
                incoming = json.load(handle)
            self.data = merge_data(self.data, incoming)
            self.persist()
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            messagebox.showerror(self.tr("invalid_json"), str(error), parent=self.root)

    def save_csv(self) -> None:
        selected = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".csv",
            initialfile=f"reghor-{date.today().isoformat()}.csv",
            filetypes=(("CSV", "*.csv"),),
        )
        if not selected:
            return
        export_csv(
            {**self.data, "tasques": self.analytics_entries()},
            selected,
            self.language,
            self.date_time_format,
        )
        messagebox.showinfo("RegHor", self.tr("file_saved"), parent=self.root)

    def save_pdf(self) -> None:
        selected = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".pdf",
            initialfile=f"reghor-{date.today().isoformat()}.pdf",
            filetypes=(("PDF", "*.pdf"),),
        )
        if not selected:
            return
        if not messagebox.askyesno(
            "RegHor",
            f"{self.tr('confirm_save_pdf')}\n\n{selected}",
            parent=self.root,
        ):
            return
        target = Path(selected)
        if target.exists() and not messagebox.askyesno(
            "RegHor", self.tr("confirm_overwrite_pdf"), parent=self.root
        ):
            return
        report_data = {
            **self.data,
            "tasques": self.analytics_entries(),
            "reportPeriod": self._analytics_range(),
        }
        selected_user_id = self.analytics_user_by_label.get(
            self.analytics_user_var.get()
        )
        report_name = next(
            (
                user_display_name(user)
                for user in self.data["usuaris"]
                if user["id"] == selected_user_id
            ),
            self.tr("all_team"),
        )
        try:
            export_pdf(
                report_data,
                target,
                self.tr("report_title_for").format(name=report_name),
                self.language,
                self.date_time_format,
            )
        except ImportError:
            messagebox.showerror(
                "RegHor",
                "Cal instal·lar reportlab: python -m pip install -r requirements.txt",
                parent=self.root,
            )
            return
        except OSError as error:
            messagebox.showerror("RegHor", str(error), parent=self.root)
            return
        messagebox.showinfo("RegHor", self.tr("file_saved"), parent=self.root)
        if messagebox.askyesno("RegHor", self.tr("open_pdf"), parent=self.root):
            try:
                if sys.platform.startswith("win"):
                    os.startfile(str(target))
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", str(target)])
                else:
                    subprocess.Popen(["xdg-open", str(target)])
            except OSError as error:
                messagebox.showerror(
                    "RegHor", f"{self.tr('pdf_open_error')}: {error}", parent=self.root
                )

    def tick(self) -> None:
        pomodoro_event = self.pomodoro.tick()
        self._refresh_pomodoro()
        if pomodoro_event:
            self._on_pomodoro_event(pomodoro_event)
        now = datetime.now()
        if now.date() != getattr(self, "last_backup_date", None):
            self._create_periodic_backups()
        if hasattr(self, "clock_label"):
            self.clock_label.configure(
                text=format_time(now.strftime("%H:%M:%S"), self.date_time_format, seconds=True)
            )
        if hasattr(self, "date_label"):
            self.date_label.configure(text=format_date(now.date().isoformat(), self.date_time_format))
        if self.view == "today":
            self.refresh_today(dynamic_only=True)
        elif self.view == "calendar":
            minute_key = now.strftime("%Y-%m-%d %H:%M")
            if minute_key != self.last_calendar_refresh_minute:
                self.refresh_calendar()
        self.root.after(1000, self.tick)


def main() -> None:
    root = tk.Tk()
    RegHorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
