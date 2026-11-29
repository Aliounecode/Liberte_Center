/**
 * Utilitaires Cloudinary : insère des transformations (format/qualité auto, recadrage)
 * dans une URL déjà hébergée sur res.cloudinary.com. Les autres URLs sont renvoyées telles quelles.
 */
const MARQUEUR = '/image/upload/';

export function estCloudinary(url: string | null | undefined): url is string {
  return !!url && url.includes('res.cloudinary.com') && url.includes(MARQUEUR);
}

export function urlOptimisee(
  url: string | null | undefined,
  largeur = 800,
  hauteur?: number,
): string {
  if (!url) return '';
  if (!estCloudinary(url)) return url;
  const transformations = ['f_auto', 'q_auto', 'c_fill', 'g_auto', `w_${largeur}`];
  if (hauteur) transformations.push(`h_${hauteur}`);
  return url.replace(MARQUEUR, `${MARQUEUR}${transformations.join(',')}/`);
}

/** Génère un attribut srcset (largeurs en pixels) pour les images Cloudinary. */
export function srcsetOptimise(
  url: string | null | undefined,
  largeurs: number[] = [400, 800, 1200],
): string | null {
  if (!estCloudinary(url)) return null;
  return largeurs.map((l) => `${urlOptimisee(url, l)} ${l}w`).join(', ');
}
