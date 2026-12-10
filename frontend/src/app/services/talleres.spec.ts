import { TestBed } from '@angular/core/testing';

import { TalleresService } from './talleres';

describe('Talleres', () => {
  let service: TalleresService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(TalleresService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
