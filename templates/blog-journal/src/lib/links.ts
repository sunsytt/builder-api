// Íconos de línea (estilo Lucide) y utilidades para los enlaces de contacto que vienen del CMS.
export const ICONS = {
  mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
  github: '<path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.4 5.4 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4"/><path d="M9 18c-4.51 2-5-2-7-2"/>',
  linkedin: '<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/><rect x="2" y="9" width="4" height="12"/><circle cx="4" cy="4" r="2"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
} as const;

export interface ContactLink {
  label: string;
  url: string;
}

export const iconFor = (link: ContactLink): keyof typeof ICONS => {
  const text = `${link.label} ${link.url}`.toLowerCase();
  if (text.includes('mailto:') || /correo|e-?mail/.test(text)) return 'mail';
  if (text.includes('github')) return 'github';
  if (text.includes('linkedin')) return 'linkedin';
  return 'link';
};

export const emailFrom = (links: ContactLink[]): string | undefined => {
  const mail = links.find((l) => l.url.toLowerCase().startsWith('mailto:'));
  return mail ? mail.url.slice('mailto:'.length).split('?')[0] : undefined;
};

export const isExternal = (url: string) => /^https?:\/\//i.test(url);

// Texto corto que se muestra bajo el nombre del enlace (sin protocolo).
export const shortUrl = (url: string) =>
  url.replace(/^mailto:/i, '').replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, '');
