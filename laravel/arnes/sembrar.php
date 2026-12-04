<?php

// Registra la cuenta humana del arnés como `consulta` en la base DESECHABLE del arnés.
// El UID llega por entorno (arnes/privado.env); no se imprime completo.
require '/var/www/html/vendor/autoload.php';
$app = require '/var/www/html/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

if (config('database.connections.pgsql.database') !== 'consulta_arnes') {
    fwrite(STDERR, "Base inesperada: solo se siembra consulta_arnes.\n");
    exit(1);
}
$uid = (string) getenv('ARNES_UID_CONSULTA');
if (! preg_match('/^[A-Za-z0-9]{1,128}$/D', $uid)) {
    fwrite(STDERR, "ARNES_UID_CONSULTA ausente o con formato inválido.\n");
    exit(1);
}
$u = App\Models\Usuario::query()->firstOrNew(['firebase_uid' => $uid]);
$u->fill(['nombre' => 'Cuenta de prueba del arnés', 'correo' => 'arnes@invalid.example']);
$u->rol = 'consulta';
$u->save();
echo "Usuario consulta registrado.\n";
