<?php
// Devuelve únicamente el resultado agregado obtenido al arrancar, sin repetir conexiones.
header('Content-Type: application/json');
header('Cache-Control: no-store');
readfile('/tmp/resultado.json');
