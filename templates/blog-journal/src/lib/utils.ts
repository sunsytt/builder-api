import type { CollectionEntry } from 'astro:content';

export type Post = CollectionEntry<'blog'>;

export const readTime = (post: Post) =>
  Math.max(1, Math.round(post.body.split(/\s+/).length / 200));

export const shortDate = (d: Date) =>
  d.toLocaleDateString('es-MX', { day: 'numeric', month: 'short', year: 'numeric' });

// Elige uno de los 3 patrones según el título, para que cada artículo tenga el suyo.
export const patternFor = (title: string) => ['p-dots', 'p-check', 'p-stripe'][title.length % 3];
