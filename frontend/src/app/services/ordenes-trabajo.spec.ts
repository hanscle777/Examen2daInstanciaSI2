import { TestBed } from '@angular/core/testing';

import { OrdenesTrabajoService } from './ordenes-trabajo';

describe('OrdenesTrabajo', () => {
  let service: OrdenesTrabajoService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(OrdenesTrabajoService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
