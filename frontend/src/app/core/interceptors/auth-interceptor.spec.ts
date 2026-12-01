import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { authInterceptor } from './auth-interceptor';

describe('authInterceptor', () => {
  let http: HttpClient;
  let ctrl: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([authInterceptor])), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpClient);
    ctrl = TestBed.inject(HttpTestingController);
  });
  afterEach(() => ctrl.verify());

  it('ajoute le jeton Bearer quand il existe', () => {
    localStorage.setItem('lc_token', 'abc');
    http.get('/x').subscribe();
    const req = ctrl.expectOne('/x');
    expect(req.request.headers.get('Authorization')).toBe('Bearer abc');
    req.flush({});
  });

  it('n\'ajoute rien sans jeton ni sur /auth/login', () => {
    http.get('/y').subscribe();
    expect(ctrl.expectOne('/y').request.headers.has('Authorization')).toBe(false);
    localStorage.setItem('lc_token', 'abc');
    http.post('/auth/login', {}).subscribe();
    expect(ctrl.expectOne('/auth/login').request.headers.has('Authorization')).toBe(false);
  });
});
