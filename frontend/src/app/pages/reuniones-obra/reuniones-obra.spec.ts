import { TestBed } from '@angular/core/testing';
import { ActivatedRoute } from '@angular/router';
import { BehaviorSubject, of } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthService } from '../../services/auth';
import { ContextoOperativo } from '../../services/contexto-operativo';
import { ProyectosService } from '../../services/proyectos';
import { ReunionesObraService } from '../../services/reuniones-obra.service';
import { ReunionesObraComponent } from './reuniones-obra';

describe('ReunionesObraComponent (CU43)', () => {
  afterEach(() => TestBed.resetTestingModule());

  function crear(rol = 'ADMINISTRADOR_EMPRESA') {
    const api = {
      catalogos: vi.fn(() =>
        of({
          success: true,
          data: {
            tipos_reunion: ['COMITE_OBRA', 'TECNICA', 'SEGURIDAD'],
            estados: ['PROGRAMADA', 'ABIERTA', 'CERRADA', 'CANCELADA'],
          },
        }),
      ),
      listar: vi.fn(() =>
        of({
          success: true,
          data: [
            {
              id_reunion: 1,
              id_empresa: 3,
              id_obra: 10,
              obra_codigo: 'SCZ-01',
              obra_nombre: 'Edificio Equipetrol',
              codigo: 'MIN-SCZ-01-001',
              titulo: 'Comité estructural piso 4',
              tipo_reunion: 'COMITE_OBRA',
              fecha_reunion: '2026-12-10',
              hora_inicio: '09:00',
              ubicacion: 'Sala técnica',
              participantes: 'Residente, Supervisor',
              agenda: 'Avance de losas',
              acuerdos: 'Validar curado de hormigón',
              observaciones: null,
              estado: 'ABIERTA',
              id_usuario_registro: 10,
              creado_en: '2026-12-10T09:00:00Z',
              actualizado_en: '2026-12-10T09:00:00Z',
            },
          ],
        }),
      ),
      obtener: vi.fn(() =>
        of({
          success: true,
          data: {
            id_reunion: 1,
            id_empresa: 3,
            id_obra: 10,
            obra_nombre: 'Edificio Equipetrol',
            codigo: 'MIN-SCZ-01-001',
            titulo: 'Comité estructural piso 4',
            tipo_reunion: 'COMITE_OBRA',
            fecha_reunion: '2026-12-10',
            hora_inicio: '09:00',
            ubicacion: 'Sala técnica',
            participantes: 'Residente, Supervisor',
            agenda: 'Avance de losas',
            acuerdos: 'Validar curado de hormigón',
            observaciones: null,
            estado: 'ABIERTA',
            id_usuario_registro: 10,
            creado_en: '2026-12-10T09:00:00Z',
            actualizado_en: '2026-12-10T09:00:00Z',
          },
        }),
      ),
      registrar: vi.fn(() => of({ success: true, data: { id_reunion: 2, estado: 'PROGRAMADA' } })),
      actualizar: vi.fn(() => of({ success: true, data: { id_reunion: 1, estado: 'ABIERTA' } })),
      cambiarEstado: vi.fn(() => of({ success: true, data: { id_reunion: 1, estado: 'CERRADA' } })),
    };

    const emp$ = new BehaviorSubject(3);
    TestBed.configureTestingModule({
      imports: [ReunionesObraComponent],
      providers: [
        {
          provide: AuthService,
          useValue: {
            obtenerRolNormalizado: () => rol,
            hasAnyPermission: () => true,
            obtenerIdEmpresaActiva: () => 3,
            empresaActiva$: emp$,
          },
        },
        { provide: ReunionesObraService, useValue: api },
        {
          provide: ProyectosService,
          useValue: {
            listarProyectos: () =>
              of({ success: true, data: [{ id_obra: 10, codigo: 'SCZ-01', nombre: 'Edificio Equipetrol' }] }),
          },
        },
        { provide: ContextoOperativo, useValue: { obra: null } },
        { provide: ActivatedRoute, useValue: { snapshot: { paramMap: { get: () => null } } } },
      ],
    });
    const fixture = TestBed.createComponent(ReunionesObraComponent);
    fixture.detectChanges();
    return { fixture, component: fixture.componentInstance, api };
  }

  it('carga minutas y permite ver acta y cerrar reunión', () => {
    const { fixture, component, api } = crear();
    expect(fixture.nativeElement.textContent).toContain('Comité estructural piso 4');

    component.verDetalle(component.reuniones()[0]);
    expect(api.obtener).toHaveBeenCalledWith(1);

    component.acuerdosCierre = 'Acuerdo definitivo firmado';
    component.cambiarEstado('CERRADA');
    expect(api.cambiarEstado).toHaveBeenCalledWith(1, {
      estado: 'CERRADA',
      acuerdos: 'Acuerdo definitivo firmado',
      observaciones: null,
    });
  });

  it('registra una nueva minuta de obra con los campos requeridos', () => {
    const { component, api } = crear();
    component.nuevaReunion();
    component.form.id_obra = 10;
    component.form.titulo = 'Reunión de seguridad';
    component.form.tipo_reunion = 'SEGURIDAD';
    component.form.fecha_reunion = '2026-12-12';
    component.form.participantes = 'Jefe de obra y cuadrillas';
    component.form.acuerdos = 'Uso obligatorio de línea de vida';
    component.guardar();

    expect(api.registrar).toHaveBeenCalled();
  });
});
