import { defineCollection, z } from 'astro:content';

// Schema del blog. Zod valida en tiempo de build: si un artículo en
// Markdown no cumple este formato, `astro build` falla con un error
// claro en vez de romperse en producción.
const blogCollection = defineCollection({
  type: 'content',
  schema: () =>
    z.object({
      title: z.string(),
      description: z.string().max(160, {
        message: 'La descripción no debe superar 160 caracteres (SEO)',
      }),
      pubDate: z.coerce.date(),
      updatedDate: z.coerce.date().optional(),
      heroImage: z.string().optional(),
      tags: z.array(z.string()).default([]),
      category: z.string(),
      draft: z.boolean().default(false),
      // Slug de la plantilla de diseño del artículo (la define el CMS); sin él se usa la predeterminada del sitio.
      template: z.string().optional(),
    }),
});

export const collections = {
  blog: blogCollection,
};
