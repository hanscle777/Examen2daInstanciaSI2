import { TestBed } from '@angular/core/testing';

import { EquipoMaquinariaService } from './equipo-maquinaria';

describe('EquipoMaquinaria', () => {
  let service: EquipoMaquinariaService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(EquipoMaquinariaService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
