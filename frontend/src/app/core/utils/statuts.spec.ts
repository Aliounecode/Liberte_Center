import { libelleModePaiement, libelleStatutPaiement, libelleStatutReservation } from './statuts';

describe('statuts', () => {
  it('libellés des réservations', () => {
    expect(libelleStatutReservation('confirmee')).toBe('Confirmée');
    expect(libelleStatutReservation('validee')).toBe('Validée · paiement attendu');
    expect(libelleStatutReservation('validee', true)).toBe('Validée');
    expect(libelleStatutReservation('inconnu')).toBe('inconnu');
  });

  it('libellés des paiements', () => {
    expect(libelleStatutPaiement('en_verification')).toBe('En vérification');
    expect(libelleModePaiement('orange_money')).toBe('Orange Money');
  });
});
