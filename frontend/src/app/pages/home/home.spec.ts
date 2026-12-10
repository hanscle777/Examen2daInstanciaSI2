import { ComponentFixture, TestBed } from '@angular/core/testing';
import { NO_ERRORS_SCHEMA } from '@angular/core';
import { of } from 'rxjs';
import { provideRouter } from '@angular/router';
import { vi } from 'vitest';

import { HomeComponent } from './home';
import { AuthService } from '../../services/auth';
import { ContextoOperativo } from '../../services/contexto-operativo';

describe('Home', () => {
  let component: HomeComponent;
  let fixture: ComponentFixture<HomeComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [HomeComponent],
      schemas: [NO_ERRORS_SCHEMA],
      providers: [
        provideRouter([]),
        {
          provide: AuthService,
          useValue: {
            usuario$: of(null),
            empresaActiva$: of(null),
            obtenerUsuario: vi.fn(() => null),
            obtenerIdEmpresaActiva: vi.fn(() => null),
            tokenExpirado: vi.fn(() => false),
            cerrarSesion: vi.fn(),
          },
        },
        {
          provide: ContextoOperativo,
          useValue: {
            empresa$: of(null),
            operativo$: of(null),
            obra$: of(null),
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(HomeComponent);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
