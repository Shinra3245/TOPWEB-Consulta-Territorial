<?php

// Clave efímera generada en cada ejecución: el repositorio no guarda ninguna APP_KEY.
require __DIR__.'/../vendor/autoload.php';

if (getenv('APP_KEY') === false || getenv('APP_KEY') === '') {
    $clave = 'base64:'.base64_encode(random_bytes(32));
    putenv("APP_KEY={$clave}");
    $_ENV['APP_KEY'] = $_SERVER['APP_KEY'] = $clave;
}
