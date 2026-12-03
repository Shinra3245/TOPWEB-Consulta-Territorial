<?php

namespace Tests\Unit;

use App\Models\Observacion;
use App\Models\Usuario;
use PHPUnit\Framework\TestCase;

class ModelosTest extends TestCase
{
    public function test_roles_y_estados_coinciden_con_el_dominio(): void
    {
        $this->assertSame(['consulta', 'administrador'], Usuario::ROLES);
        $this->assertSame(['DISPONIBLE', 'SIN_DATO', 'RESERVADO', 'NO_APLICA'], Observacion::ESTADOS);
    }

    public function test_usuario_no_permite_asignar_rol_ni_tiene_contrasena(): void
    {
        $u = new Usuario;
        $this->assertNotContains('rol', $u->getFillable());
        $this->assertNotContains('password', $u->getFillable());
    }

    public function test_migraciones_no_contienen_contrasenas_ni_datos(): void
    {
        foreach (glob(dirname(__DIR__, 2).'/database/migrations/*.php') as $archivo) {
            $sql = strtolower(file_get_contents($archivo));
            $this->assertStringNotContainsString('password', $sql, basename($archivo));
            $this->assertStringNotContainsString('insert into', $sql, basename($archivo));
        }
    }
}
