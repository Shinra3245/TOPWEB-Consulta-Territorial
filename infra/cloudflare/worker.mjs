// Reverse proxy propuesto; requiere un origen HTTPS fijo, configurado fuera del código.
export function crearWorker(fetchOrigen = fetch) {
  return {
    async fetch(request, env) {
      let origen;
      try {
        origen = new URL(env.RENDER_ORIGIN);
        if (origen.protocol !== 'https:' || origen.username || origen.password ||
            origen.pathname !== '/' || origen.search || origen.hash || origen.port) throw new Error();
      } catch {
        return new Response('Origen no configurado', { status: 503 });
      }
      const entrada = new URL(request.url);
      if (entrada.protocol !== 'https:') return new Response('HTTPS requerido', { status: 400 });
      const destino = new URL(origen);
      destino.pathname = entrada.pathname;
      destino.search = entrada.search;
      try {
        const respuesta = await fetchOrigen(new Request(destino, { method: request.method,
          headers: request.headers, body: ['GET', 'HEAD'].includes(request.method) ? undefined : request.body,
          redirect: 'manual', duplex: 'half' }));
        if ([301, 302, 303, 307, 308].includes(respuesta.status)) {
          return new Response('Redirección del origen rechazada', { status: 502, headers: { 'Cache-Control': 'no-store' } });
        }
        return respuesta;
      } catch {
        return new Response('Origen no disponible', { status: 502, headers: { 'Cache-Control': 'no-store' } });
      }
    },
  };
}

export default crearWorker();
