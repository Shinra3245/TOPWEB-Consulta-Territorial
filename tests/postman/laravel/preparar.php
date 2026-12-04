<?php
/**
 * Prepara el ensayo Newman contra Laravel: genera un par RSA y un certificado autofirmado EFÍMEROS,
 * registra en la base DESECHABLE (ya migrada y con T02) un usuario `consulta` y uno `administrador`
 * ficticios, y escribe en DIR: cert.pem (público) y tokens.json (0600, O_EXCL; tokens simulados de 1 h).
 * La clave privada solo vive en memoria. Uso: php preparar.php DIR   (variables DB_* y FIREBASE_PROJECT_ID)
 */
umask(0077);
$dir = $argv[1] ?? '';
$proyecto = getenv('FIREBASE_PROJECT_ID');
$host = getenv('DB_HOST');
if (! is_dir($dir) || ! is_string($proyecto) || ! str_starts_with($proyecto, 'proyecto-simulado-') || ! in_array($host, ['127.0.0.1', 'localhost', '::1'], true)) {
    fwrite(STDERR, "preparar.php: requiere DIR existente, FIREBASE_PROJECT_ID simulado y DB_HOST local\n");
    exit(2);
}
$privada = openssl_pkey_new(['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA]);
$csr = openssl_csr_new(['commonName' => 'postman-simulado.invalid'], $privada, ['digest_alg' => 'sha256']);
openssl_x509_export(openssl_csr_sign($csr, null, $privada, 1, ['digest_alg' => 'sha256']), $cert);

$pdo = new PDO(sprintf('pgsql:host=%s;port=%s;dbname=%s', $host, getenv('DB_PORT'), getenv('DB_DATABASE')), getenv('DB_USERNAME'), getenv('DB_PASSWORD'),
    [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
if ((int) $pdo->query('select count(*) from usuarios')->fetchColumn() !== 0) {
    fwrite(STDERR, "preparar.php: la tabla usuarios no está vacía; no es una base desechable nueva\n");
    exit(2);
}
$ins = $pdo->prepare('insert into usuarios (firebase_uid, nombre, correo, rol) values (?, ?, ?, ?)');
$ins->execute(['pm-consulta', 'Consulta Ficticia', 'consulta@example.com', 'consulta']);
$ins->execute(['pm-admin', 'Admin Ficticio', 'admin@example.com', 'administrador']);

$b = fn (string $s) => rtrim(strtr(base64_encode($s), '+/', '-_'), '=');
$token = function (string $uid, string $correo) use ($b, $privada, $proyecto) {
    $ahora = time();
    $h = $b(json_encode(['alg' => 'RS256', 'kid' => 'kid-postman-simulado', 'typ' => 'JWT']));
    $p = $b(json_encode(['iss' => 'https://securetoken.google.com/'.$proyecto, 'aud' => $proyecto, 'sub' => $uid,
        'iat' => $ahora - 60, 'auth_time' => $ahora - 60, 'exp' => $ahora + 3600, 'email' => $correo, 'email_verified' => true,
        'firebase' => ['sign_in_provider' => 'password']]));
    openssl_sign("{$h}.{$p}", $firma, $privada, OPENSSL_ALGO_SHA256);

    return "{$h}.{$p}.".$b($firma);
};
file_put_contents("{$dir}/cert.pem", $cert, LOCK_EX);
$f = fopen("{$dir}/tokens.json", 'x');
chmod("{$dir}/tokens.json", 0600);
fwrite($f, json_encode(['consulta' => $token('pm-consulta', 'consulta@example.com'), 'administrador' => $token('pm-admin', 'admin@example.com')]));
fclose($f);
echo "usuarios ficticios: 2; tokens simulados escritos (no se imprimen)\n";
