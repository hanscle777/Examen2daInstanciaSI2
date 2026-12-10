import { TestBed } from '@angular/core/testing';

import { DocumentosTecnicosService } from './documentos-tecnicos';

describe('DocumentosTecnicos', () => {
  let service: DocumentosTecnicosService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(DocumentosTecnicosService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
