// Reverse proxy propuesto; requiere un origen HTTPS fijo, configurado fuera del código.
export function crearWorker(fetchOrigen = fetch) {
  const seguro = respuesta => {
    const salida = new Response(respuesta.body, respuesta);
    salida.headers.set('Strict-Transport-Security', 'max-age=31536000');
    return salida;
  };
  return {
    async fetch(request, env) {
      const entrada = new URL(request.url);
      if (entrada.protocol !== 'https:') return new Response('HTTPS requerido', { status: 400 });
      let origen;
      try {
        origen = new URL(env.RENDER_ORIGIN);
        if (origen.protocol !== 'https:' || origen.username || origen.password ||
            origen.pathname !== '/' || origen.search || origen.hash || origen.port) throw new Error();
        if (typeof env.ORIGIN_SHARED_SECRET !== 'string' || env.ORIGIN_SHARED_SECRET.length < 32) throw new Error();
      } catch {
        return seguro(new Response('Origen no configurado', { status: 503, headers: { 'Cache-Control': 'no-store' } }));
      }
      const destino = new URL(origen);
      destino.pathname = entrada.pathname;
      destino.search = entrada.search;
      const cabeceras = new Headers(request.headers);
      // Sobrescribir siempre: la cabecera suministrada por el cliente no es fiable.
      cabeceras.set('X-CT-Origin-Key', env.ORIGIN_SHARED_SECRET);
      for (const nombre of ['Forwarded', 'X-Forwarded-For', 'X-Forwarded-Host', 'X-Forwarded-Proto', 'X-Forwarded-Port', 'X-Forwarded-Prefix']) {
        cabeceras.delete(nombre);
      }
      try {
        const respuesta = await fetchOrigen(new Request(destino, { method: request.method,
          headers: cabeceras, body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body,
          redirect: 'manual', duplex: 'half' }));
        if ([301, 302, 303, 307, 308].includes(respuesta.status)) {
          return seguro(new Response('Redirección del origen rechazada', { status: 502, headers: { 'Cache-Control': 'no-store' } }));
        }
        return seguro(respuesta);
      } catch {
        return seguro(new Response('Origen no disponible', { status: 502, headers: { 'Cache-Control': 'no-store' } }));
      }
    },
  };
}

export default crearWorker();
