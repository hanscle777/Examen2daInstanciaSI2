import { TestBed } from '@angular/core/testing';

import { TriajeService } from './triaje';

describe('Triaje', () => {
  let service: TriajeService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(TriajeService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
