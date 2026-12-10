import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { AuthService } from '../../services/auth';
import { ComercializacionService } from '../../services/comercializacion.service';
import { CrmService } from '../../services/crm.service';
import { PlanesPagoService } from '../../services/planes-pago.service';
import { PlanesPagoComponent } from './planes-pago';

describe('PlanesPagoComponent (CU44)', () => {
  afterEach(() => TestBed.resetTestingModule());

  function crear(rol: string) {
    const planDemo = {
      id_plan_pago: 7,
      id_empresa: 3,
      id_unidad: 101,
      unidad_codigo: 'DPTO-101',
      id_obra: 10,
      obra_nombre: 'Torre Equipetrol',
      id_cliente: 501,
      cliente_nombre: 'María Fernández',
      codigo: 'PP-DPTO-101-01',
      moneda: 'USD',
      monto_total: 100000,
      cuota_inicial: 20000,
      monto_financiado: 80000,
      total_cobrado_cuotas: 0,
      total_recaudado: 20000,
      saldo_pendiente: 80000,
      monto_en_mora: 0,
      numero_cuotas: 4,
      cuotas_pagadas: 0,
      cuotas_vencidas: 0,
      tiene_mora: false,
      porcentaje_cobro_cuotas: 0,
      frecuencia: 'MENSUAL',
      fecha_inicio: '2026-12-15',
      estado: 'ACTIVO',
      observaciones: null,
      motivo_anulacion: null,
      creado_en: '2026-12-10T10:00:00Z',
      actualizado_en: '2026-12-10T10:00:00Z',
      cuotas: [
        {
          id_cuota: 91,
          id_plan_pago: 7,
          numero_cuota: 1,
          fecha_vencimiento: '2026-12-15',
          monto_programado: 20000,
          monto_pagado: 0,
          saldo_cuota: 20000,
          estado: 'PENDIENTE',
          estado_efectivo: 'PENDIENTE',
          en_mora: false,
          fecha_ultimo_pago: null,
          metodo_pago: null,
          referencia_pago: null,
          observacion_pago: null,
          id_usuario_cobro: null,
        },
      ],
    };

    const api = {
      catalogos: vi.fn(() =>
        of({
          success: true,
          data: {
            monedas: ['BOB', 'USD'],
            frecuencias: ['MENSUAL', 'QUINCENAL', 'TRIMESTRAL'],
            estados_plan: ['ACTIVO', 'COMPLETADO', 'ANULADO'],
            estados_cuota: ['PENDIENTE', 'PARCIAL', 'PAGADA', 'ANULADA'],
            metodos_pago: ['TRANSFERENCIA', 'QR', 'EFECTIVO'],
          },
        }),
      ),
      resumen: vi.fn(() =>
        of({
          success: true,
          data: {
            fecha_corte: '2026-12-10',
            planes_activos: 1,
            planes_completados: 0,
            planes_anulados: 0,
            planes_con_mora: 0,
            por_moneda: [
              {
                moneda: 'USD',
                cantidad_planes: 1,
                monto_total_pactado: 100000,
                total_cuotas_iniciales: 20000,
                total_financiado: 80000,
                total_cobrado_cuotas: 0,
                total_recaudado: 20000,
                saldo_por_cobrar: 80000,
                monto_en_mora: 0,
                cuotas_vencidas: 0,
              },
            ],
          },
        }),
      ),
      listar: vi.fn(() => of({ success: true, data: [planDemo] })),
      obtener: vi.fn(() => of({ success: true, data: planDemo })),
      crear: vi.fn(() => of({ success: true, data: planDemo })),
      registrarCobro: vi.fn(() => of({ success: true, data: planDemo })),
      anular: vi.fn(() => of({ success: true, data: { ...planDemo, estado: 'ANULADO' } })),
    };

    const comercial = {
      listarUnidades: vi.fn(() => of({ data: [], total: 0, page: 1, limit: 100 })),
    };
    const crm = {
      listarClientes: vi.fn(() =>
        of({
          success: true,
          data: [
            {
              id_cliente: 501,
              nombre_completo: 'María Fernández',
              ci: '1234567',
              tipo_cliente: 'CLIENTE',
              estado: 'ACTIVO',
            },
          ],
          pagination: null,
        }),
      ),
    };

    TestBed.configureTestingModule({
      imports: [PlanesPagoComponent],
      providers: [
        {
          provide: AuthService,
          useValue: {
            obtenerRolNormalizado: () => rol,
            hasAnyPermission: () => rol !== 'CLIENTE',
            obtenerIdEmpresaActiva: () => 3,
          },
        },
        { provide: PlanesPagoService, useValue: api },
        { provide: ComercializacionService, useValue: comercial },
        { provide: CrmService, useValue: crm },
      ],
    });
    const fixture = TestBed.createComponent(PlanesPagoComponent);
    fixture.detectChanges();
    return { fixture, component: fixture.componentInstance, api, comercial, crm };
  }

  it('carga cartera y permite registrar cobro sobre una cuota para ADMINISTRADOR_EMPRESA', () => {
    const { fixture, component, api } = crear('ADMINISTRADOR_EMPRESA');
    expect(component.esGestion).toBe(true);
    expect(fixture.nativeElement.textContent).toContain('PP-DPTO-101-01');

    component.verCronograma(component.planes()[0]);
    const cuota = component.seleccionado()!.cuotas![0];
    component.abrirCobro(cuota);
    component.cobroForm.monto_abono = 10000;
    component.cobroForm.metodo_pago = 'QR';
    component.cobroForm.referencia_pago = 'QR-777';
    component.confirmarCobro();

    expect(api.registrarCobro).toHaveBeenCalledWith(7, 91, {
      monto_abono: 10000,
      metodo_pago: 'QR',
      referencia_pago: 'QR-777',
      observacion_pago: null,
    });
  });

  it('muestra modo de solo lectura para CLIENTE sin invocar catálogos internos comerciales', () => {
    const { fixture, component, comercial, crm } = crear('CLIENTE');
    expect(component.esCliente).toBe(true);
    expect(component.esGestion).toBe(false);
    expect(comercial.listarUnidades).not.toHaveBeenCalled();
    expect(crm.listarClientes).not.toHaveBeenCalled();
    expect(fixture.nativeElement.textContent).toContain('Mi estado de cuenta y cuotas');
  });

  it('muestra nombres de clientes activos vinculados sin permitir ingresar IDs manualmente', () => {
    const { fixture, component, crm } = crear('ADMINISTRADOR_EMPRESA');
    component.tab.set('nuevo');
    fixture.detectChanges();

    expect(crm.listarClientes).toHaveBeenCalledWith({
      tipo_cliente: 'CLIENTE',
      estado: 'ACTIVO',
      limit: 100,
      id_empresa: 3,
    });
    const select = fixture.nativeElement.querySelector('select[name="pCliente"]') as HTMLSelectElement;
    expect(select).not.toBeNull();
    expect(select.disabled).toBe(false);
    expect(select.options[1].textContent).toContain('María Fernández');
    expect(fixture.nativeElement.querySelector('input[name="pClienteId"]')).toBeNull();
  });
});
