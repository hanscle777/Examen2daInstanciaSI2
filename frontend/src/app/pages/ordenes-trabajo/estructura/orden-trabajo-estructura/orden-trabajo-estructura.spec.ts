import { ComponentFixture, TestBed } from '@angular/core/testing';

import { OrdenTrabajoEstructuraComponent } from './orden-trabajo-estructura';

describe('OrdenTrabajoEstructura', () => {
  let component: OrdenTrabajoEstructuraComponent;
  let fixture: ComponentFixture<OrdenTrabajoEstructuraComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [OrdenTrabajoEstructuraComponent],
    }).compileComponents();

    fixture = TestBed.createComponent(OrdenTrabajoEstructuraComponent);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
