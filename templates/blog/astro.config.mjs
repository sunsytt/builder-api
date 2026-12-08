import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';
import sitemap from '@astrojs/sitemap';

// Cambia este valor por tu dominio real antes de desplegar.
// El sitemap y las etiquetas canonical dependen de este valor para
// generar URLs absolutas correctas.
const SITE_URL = process.env.SITE_URL || 'https://github.com/sunsytt/sunsytt.github.io.git';

// Si la URL pública tiene ruta (ej. https://usuario.github.io/mi-repo), esa ruta es la base del sitio:
// sin ella, el CSS, los scripts y los enlaces apuntarían a la raíz del dominio y no cargarían.
const url = new URL(SITE_URL);
const BASE = url.pathname.replace(/\/+$/, '') || '/';

export default defineConfig({
  site: url.origin,
  base: BASE,
  integrations: [
    tailwind({
      // Aplicamos nuestros estilos base manualmente en global.css,
      // así que desactivamos el reset por defecto de la integración
      // para tener control total sobre la paleta y tipografía.
      applyBaseStyles: false,
    }),
    sitemap(),
  ],
  markdown: {
    shikiConfig: {
      theme: 'github-dark',
      wrap: true,
    },
  },
});
