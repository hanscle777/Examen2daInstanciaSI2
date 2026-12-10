import { ComponentFixture, TestBed } from '@angular/core/testing';

import { OrdenTrabajoResponsablesComponent } from './orden-trabajo-responsables';

describe('OrdenTrabajoResponsables', () => {
  let component: OrdenTrabajoResponsablesComponent;
  let fixture: ComponentFixture<OrdenTrabajoResponsablesComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [OrdenTrabajoResponsablesComponent],
    }).compileComponents();

    fixture = TestBed.createComponent(OrdenTrabajoResponsablesComponent);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
