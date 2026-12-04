<?php
// Sonda temporal: solo informa booleanos, nunca credenciales, host, consultas ni errores.
error_reporting(0);
$r = ['config_ready' => false, 'dns_ipv6' => false, 'tcp_ipv6' => false, 'tcp_error' => null, 'verify_full' => false, 'select_one' => false, 'postgres_tls' => null];
$ref = getenv('PROJECT_REF');
$database = getenv('PROBE_DB_NAME');
$password = getenv('PROBE_DB_PASSWORD');
$ca = '/etc/secrets/supabase-ca.crt';
if (! preg_match('/^[a-z0-9]{20}$/', (string) $ref)) {
    echo json_encode($r);
    exit;
}
$host = 'db.'.$ref.'.supabase.co';
$records = @dns_get_record($host, DNS_AAAA) ?: [];
foreach ($records as $record) {
    if (empty($record['ipv6'])) continue;
    $r['dns_ipv6'] = true;
    $socket = @stream_socket_client('tcp://['.$record['ipv6'].']:5432', $errno, $error, 4);
    if ($socket) { $r['tcp_ipv6'] = true; fclose($socket); break; }
    $r['tcp_error'] = match ($errno) { 101, 51 => 'network_unreachable', 110, 60 => 'timeout', default => 'other' };
}
$r['config_ready'] = (bool) ($database && $password && is_readable($ca));
if ($r['tcp_ipv6'] && $r['config_ready']) {
    foreach (['PGHOST' => $host, 'PGPORT' => '5432', 'PGDATABASE' => $database, 'PGUSER' => 'postgres',
        'PGPASSWORD' => $password, 'PGSSLMODE' => 'verify-full', 'PGSSLROOTCERT' => $ca, 'PGCONNECT_TIMEOUT' => '8'] as $k => $v) putenv($k.'='.$v);
    $db = @pg_connect('');
    if ($db) {
        $r['verify_full'] = true;
        $one = @pg_query($db, 'SELECT 1');
        $r['select_one'] = $one && pg_fetch_result($one, 0, 0) === '1';
        $tls = @pg_query($db, 'SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()');
        $r['postgres_tls'] = $tls ? pg_fetch_result($tls, 0, 0) === 't' : null;
        pg_close($db);
    }
}
echo json_encode($r);
