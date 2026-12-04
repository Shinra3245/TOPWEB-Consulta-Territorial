<?php

namespace Tests\Feature;

use Tests\TestCase;

class VerificarOrigenTest extends TestCase
{
    public function test_origen_directo_se_rechaza_y_solo_salud_queda_publica(): void
    {
        $this->app['env'] = 'production';
        config(['services.origin_shared_secret' => str_repeat('s', 40)]);

        $this->get('/salud')->assertOk();
        $this->get('/salud/bd')->assertStatus(403)->assertJson(['error' => 'ORIGIN_FORBIDDEN']);
        $this->withHeaders(['X-CT-Origin-Key' => 'cabecera-forjada'])->get('/acceso')->assertStatus(403);
        $this->withHeaders(['X-Forwarded-For' => '127.0.0.1', 'X-Forwarded-Proto' => 'https'])->get('/acceso')->assertStatus(403);
        $this->withHeaders(['X-CT-Origin-Key' => str_repeat('s', 40)])->get('/acceso')->assertOk();
    }

    public function test_falla_cerrado_si_no_se_configura_un_secreto_fuerte(): void
    {
        $this->app['env'] = 'production';
        foreach ([null, '', 'corto'] as $secreto) {
            config(['services.origin_shared_secret' => $secreto]);
            $this->withHeaders(['X-CT-Origin-Key' => (string) $secreto])->get('/acceso')->assertStatus(403);
        }
    }
}
