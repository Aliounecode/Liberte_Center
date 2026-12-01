import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { API_URL } from './api.config';
import { PaiementsService } from './paiements';
import { EvenementsService } from './evenements';

describe('services HTTP (workflow paiement, événements)', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => http.verify());

  it('lit un événement public par identifiant', () => {
    TestBed.inject(EvenementsService).obtenir(7).subscribe();
    const req = http.expectOne(`${API_URL}/evenements/7`);
    expect(req.request.method).toBe('GET');
    req.flush({});
  });

  it("s'inscrit à un événement sans jeton requis", () => {
    TestBed.inject(EvenementsService).sInscrire(3, { nom: 'Awa', telephone: '770000000', nb_places: 2 }).subscribe();
    const req = http.expectOne(`${API_URL}/evenements/3/inscriptions`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body.nb_places).toBe(2);
    req.flush({});
  });

  it('déclare un paiement mobile', () => {
    const service = TestBed.inject(PaiementsService) as any;
    const nom = ['declarer', 'declarerPaiement'].find((n) => typeof service[n] === 'function')!;
    service[nom]({
      id_reservation: 1, montant: 100, mode_paiement: 'wave', type_paiement: 'acompte',
      reference: 'TX123456', telephone_payeur: '770000000',
    }).subscribe();
    const req = http.expectOne(`${API_URL}/paiements/declarer`);
    expect(req.request.method).toBe('POST');
    req.flush({});
  });
});
