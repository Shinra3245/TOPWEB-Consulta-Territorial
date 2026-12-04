<?php
// Genera PDFs de muestra con datos de prueba (valores de ITER 2020 del dataset público; nota «ficticio»; sin identidad humana).
// FIXTURE DEMOSTRATIVO: valores alterados a propósito (0, RESERVADO, sin observación) para mostrar estados; NO es el dataset T02.
// Uso desde laravel/: php tests/fichas-muestra.php . <dir_salida>
require $argv[1].'/vendor/autoload.php';
$app = require $argv[1].'/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$out = $argv[2]; @mkdir($out, 0777, true);
$g = new App\Fichas\GeneradorFichas; $em = new DateTimeImmutable('2026-12-04');
$U1 = 'Total de personas que residen habitualmente en el país, la entidad federativa, el municipio o la demarcación territorial y la localidad. Incluye la estimación del número de personas en viviendas particulares sin información de ocupantes. Incluye a la población que no especificó su edad.';
$U2 = 'Viviendas particulares habitadas de cualquier clase: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio; local no construido para habitación, vivienda móvil; refugio y no especificado de vivienda particular. Excluye a las viviendas particulares sin información de ocupantes.';
$U3 = 'Viviendas particulares habitadas que tienen energía eléctrica. Comprende las viviendas particulares para las que se captaron las características de la vivienda, clasificadas como: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería y vivienda en cuarto de azotea de un edificio.';
$cat = [['clave'=>'POBTOT','descripcion'=>'Población total','unidad'=>'persona','universo'=>$U1],['clave'=>'VIVPAR_HAB','descripcion'=>'Viviendas particulares habitadas','unidad'=>'vivienda','universo'=>$U2],['clave'=>'VPH_C_ELEC','descripcion'=>'Viviendas particulares habitadas que disponen de energía eléctrica','unidad'=>'vivienda','universo'=>$U3]];
$f = [['codigo'=>'INEGI_CENSO_2020','institucion'=>'Instituto Nacional de Estadística y Geografía, INEGI','titulo'=>'Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020. Datos oportunos. Guanajuato','edicion'=>'Datos oportunos; diccionario cuarta edición','enlace'=>'https://www.inegi.org.mx/app/descarga/','fecha_consulta'=>'2026-11-23']];
$o = fn($i,$v,$e='DISPONIBLE',$n=null)=>['indicador'=>$i['clave'],'unidad'=>$i['unidad'],'universo'=>$i['universo'],'periodo'=>2020,'valor'=>$v,'estado'=>$e,'fuente'=>'INEGI_CENSO_2020','nota'=>$n];
$A = ['clave_oficial'=>'110070001','nombre'=>'Celaya [FIXTURE DEMOSTRATIVO: valores alterados, no T02]','municipio'=>'Celaya','latitud'=>20.5215239,'longitud'=>-100.8135731];
$B = ['clave_oficial'=>'110070102','nombre'=>'Gasca [FIXTURE DEMOSTRATIVO]','municipio'=>'Celaya','latitud'=>20.6044169,'longitud'=>-100.856];
file_put_contents("$out/individual.pdf", $g->localidad(['periodo'=>2020,'localidad'=>$A,'observaciones'=>[$o($cat[0],378143),$o($cat[1],102775),$o($cat[2],0)],'fuentes'=>$f], $cat, $em));
file_put_contents("$out/comparacion.pdf", $g->comparacion(['periodo'=>2020,'localidad_a'=>$A,'localidad_b'=>$B,'indicadores'=>[
 ['indicador'=>$cat[0],'a'=>$o($cat[0],378143),'b'=>$o($cat[0],2254)],
 ['indicador'=>$cat[1],'a'=>$o($cat[1],102775),'b'=>$o($cat[1],null,'RESERVADO','Dato reservado por confidencialidad (ficticio).')],
 ['indicador'=>$cat[2],'a'=>$o($cat[2],0),'b'=>null]],'fuentes'=>$f], $em));
$larga = fn($p,$n)=>implode(' ', array_map(fn($k)=>sprintf('%s%05d',$p,$k), range(1, intdiv($n,7))));
$cx = [['clave'=>'IND_EXT','descripcion'=>'Indicador extremo','unidad'=>'persona','universo'=>$larga('u',10000)]];
file_put_contents("$out/limite-comparacion.pdf", $g->comparacion(['periodo'=>2020,'localidad_a'=>$A,'localidad_b'=>$B,'indicadores'=>[
 ['indicador'=>$cx[0],'a'=>$o($cx[0],null,'RESERVADO',$larga('a',10000)),'b'=>$o($cx[0],5,'DISPONIBLE',str_repeat('Ж',10000))]],'fuentes'=>$f], $em));
echo "ok\n";
