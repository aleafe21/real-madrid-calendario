# Calendario del Real Madrid

Feed iCalendar de partidos oficiales del primer equipo masculino. Compatible con Google Calendar y Outlook.

## Archivos públicos

- Calendario: `https://aleafe21.github.io/real-madrid-calendario/real-madrid.ics`
- Estado: `https://aleafe21.github.io/real-madrid-calendario/status.json`
- Página: `https://aleafe21.github.io/real-madrid-calendario/`

## Actualización local

```powershell
python scripts/update_calendar.py --check
python scripts/update_calendar.py --update
python -m unittest discover -s tests -v
```

`--check` consulta la fuente y muestra diferencias sin escribir. `--update` genera `site/real-madrid.ics` y `site/status.json`.

## Publicación inicial

1. Crear repositorio público `aleafe21/real-madrid-calendario`.
2. Subir la rama `main`.
3. Abrir **Actions → Actualizar calendario → Run workflow**.
4. Si GitHub no habilita Pages automáticamente, seleccionar **Settings → Pages → Source: GitHub Actions** y repetir el workflow.

El workflow consulta el calendario diariamente a las 10:17 UTC y también admite ejecución manual. GitHub puede desactivar workflows programados en repositorios públicos sin actividad durante 60 días; en ese caso, reactivarlo desde **Actions**.

El workflow prepara el calendario y publica el artefacto en un job posterior. Si Pages falla al publicar, espera 60 segundos y vuelve a intentarlo con el mismo artefacto. Si falla de nuevo, revisar **Actions** y lanzar una ejecución nueva desde `main`. El estado público muestra la última comprobación publicada.

El día 1 de cada mes a las 09:17 de Buenos Aires (12:17 UTC), GitHub Actions contrasta los próximos cruces de Champions con UEFA y compara el calendario del club con el público. Solo publica si hay cambios en el feed oficial del club. Las diferencias con UEFA quedan en el resumen de la ejecución. Para probar esta ruta desde **Run workflow**, marcar **Revisar UEFA y publicar solo si hay cambios pendientes**.

GitHub Actions avisa si falla la revisión mensual. El workflow **Aviso de fechas de Champions** compara UEFA con el calendario público cada día a las 08:17 de Buenos Aires (11:17 UTC). Si detecta una fecha u horario que falta, marca la ejecución como fallida y deja el partido en el resumen. Evita repetir el mismo aviso mientras GitHub conserva su registro. Los avisos se entregan según las [preferencias de notificación de GitHub Actions](https://github.com/settings/notifications).

## Fuente y reglas

- Fuente: feed iCalendar oficial del Real Madrid.
- Si la fuente no devuelve un calendario completo con partidos oficiales y UID únicos, se conserva el último calendario válido y se informa el error.
- Se excluyen amistosos y entrenamientos según `DESCRIPTION` o `CATEGORIES`.
- Horario `00:00 UTC` sin información adicional se interpreta como fecha provisional y se publica como día completo.
- Eventos confirmados duran dos horas cuando la fuente no informa finalización.
- Se eliminan alarmas del origen; cada usuario configura notificaciones en su calendario.
