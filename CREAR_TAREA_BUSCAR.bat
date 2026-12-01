@echo off
rem Crea la tarea "LeParfum_Buscar": cada minuto contesta las busquedas por internet pedidas desde el celular.
rem Sin esta tarea tambien funciona, pero contesta cada 5 minutos (lo lanza LeParfum_Reconstruir).
rem Para quitarla: schtasks /delete /tn LeParfum_Buscar /f
schtasks /create /tn LeParfum_Buscar /xml "%~dp0tarea_buscar.xml" /f
pause
