// Antepone la ruta base del sitio (por ejemplo /mi-repo) a los enlaces internos.
// Sin base (dominio propio o repo usuario.github.io) devuelve la ruta tal cual.
export const withBase = (path: string): string => {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  return path.startsWith('/') && !path.startsWith('//') ? `${base}${path}` : path;
};
