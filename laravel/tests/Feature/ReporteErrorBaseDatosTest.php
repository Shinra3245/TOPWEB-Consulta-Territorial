<?php

namespace Tests\Feature;

use App\Support\ReporteErrorBaseDatos;
use Illuminate\Contracts\Debug\ExceptionHandler;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\Log;
use PDOException;
use RuntimeException;
use Tests\TestCase;

class ReporteErrorBaseDatosTest extends TestCase
{
    public function test_reporta_falla_bd_sin_datos_sensibles(): void
    {
        Log::shouldReceive('error')->once()->with('database_exception', ['sqlstate' => '08006']);
        $pdo = new PDOException('password=valor-ficticio sql=select-dato-ficticio', 8006);
        $pdo->errorInfo = ['08006', 7, 'dato-ficticio'];
        $error = new QueryException('pgsql', 'SELECT ?', ['dato-ficticio'], $pdo);
        app(ExceptionHandler::class)->report($error);
    }

    public function test_excepcion_encadenada_se_sanitiza(): void
    {
        Log::shouldReceive('error')->once()->with('database_exception', ['sqlstate' => null]);
        app(ExceptionHandler::class)->report(new RuntimeException('envoltura-ficticia', 0, new PDOException('clave-ficticia')));
    }

    public function test_otras_excepciones_no_son_silenciadas(): void
    {
        $this->assertNull(ReporteErrorBaseDatos::reportar(new RuntimeException('otro error')));
    }
}
