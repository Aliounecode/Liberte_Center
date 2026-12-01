import { formaterHeure, libelleCreneau, plageHoraire, ttc, versApi } from './tarification';

describe('tarification', () => {
  it('calcule le TTC avec 18 % de TVA arrondie à l\'unité', () => {
    expect(ttc(20000)).toBe(23600);
    expect(ttc(12000)).toBe(14160);
    expect(ttc(null)).toBeNull();
    expect(ttc(1001)).toBe(1001 + 180); // 180,18 -> 180
  });

  it('traduit le choix du client en type de location + créneau', () => {
    expect(versApi('matin')).toEqual({ type_location: 'demi_journee', creneau: 'matin' });
    expect(versApi('apres_midi')).toEqual({ type_location: 'demi_journee', creneau: 'apres_midi' });
    expect(versApi('journee')).toEqual({ type_location: 'journee', creneau: null });
    expect(versApi('mois')).toEqual({ type_location: 'mois', creneau: null });
  });

  it('formate les heures', () => {
    expect(formaterHeure('09:00:00')).toBe('9h');
    expect(formaterHeure('13:30:00')).toBe('13h30');
    expect(formaterHeure(null)).toBe('');
    expect(plageHoraire('14:00:00', '18:00:00')).toBe('14h–18h');
  });

  it('libellé de créneau', () => {
    expect(libelleCreneau('demi_journee', 'apres_midi', '14:00:00', '18:00:00')).toBe('Après-midi · 14h–18h');
    expect(libelleCreneau('journee', null, '09:00:00', '18:00:00')).toBe('Journée entière · 09h–18h');
    expect(libelleCreneau('journee')).toBe('Journée entière');
  });
});
