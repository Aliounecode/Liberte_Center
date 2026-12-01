import { estCloudinary, srcsetOptimise, urlOptimisee } from './cloudinary';

const URL = 'https://res.cloudinary.com/demo/image/upload/v1/liberte_center/a.jpg';

describe('cloudinary', () => {
  it('reconnaît les URLs Cloudinary', () => {
    expect(estCloudinary(URL)).toBe(true);
    expect(estCloudinary('/images/hero-bg.jpg')).toBe(false);
    expect(estCloudinary(null)).toBe(false);
  });

  it('insère les transformations', () => {
    expect(urlOptimisee(URL, 600, 400)).toBe(
      'https://res.cloudinary.com/demo/image/upload/f_auto,q_auto,c_fill,g_auto,w_600,h_400/v1/liberte_center/a.jpg',
    );
  });

  it('laisse les autres URLs intactes', () => {
    expect(urlOptimisee('/images/hero-bg.jpg')).toBe('/images/hero-bg.jpg');
    expect(urlOptimisee(null)).toBe('');
    expect(srcsetOptimise('/images/hero-bg.jpg')).toBeNull();
  });

  it('génère un srcset', () => {
    expect(srcsetOptimise(URL, [400, 800])).toContain('w_800');
    expect(srcsetOptimise(URL, [400, 800])?.split(', ').length).toBe(2);
  });
});
