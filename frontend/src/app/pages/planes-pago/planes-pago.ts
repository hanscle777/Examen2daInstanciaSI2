import { CommonModule } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { catchError, forkJoin, of } from 'rxjs';
import { EmptyStateComponent } from '../../components/ui/empty-state';
import { StatusBadgeComponent } from '../../components/ui/status-badge';
import { AuthService } from '../../services/auth';
import { ComercializacionService, UnidadComercial } from '../../services/comercializacion.service';
import { ClienteCRM, CrmService } from '../../services/crm.service';
import {
  CuotaUnidad,
  PlanPagoUnidad,
  PlanesPagoService,
  ResumenCarteraPlanes,
} from '../../services/planes-pago.service';

@Component({
  standalone: true,
  selector: 'app-planes-pago',
  imports: [CommonModule, FormsModule, EmptyStateComponent, StatusBadgeComponent],
  templateUrl: './planes-pago.html',
  styleUrl: './planes-pago.css',
})
export class PlanesPagoComponent implements OnInit {
  private api = inject(PlanesPagoService);
  private comercialApi = inject(ComercializacionService);
  private crmApi = inject(CrmService);
  private auth = inject(AuthService);
  private destroyRef = inject(DestroyRef);

  readonly rol = this.auth.obtenerRolNormalizado();
  readonly esCliente = this.rol === 'CLIENTE';
  readonly esGestion =
    !this.esCliente &&
    (['ADMINISTRADOR', 'ADMINISTRADOR_EMPRESA', 'JEFE_DE_OBRA'].includes(this.rol) ||
      this.auth.hasAnyPermission(['Modificar_clientes', 'Registrar_clientes', 'Registrar_costos_ejecutados']));

  tab = signal<'planes' | 'nuevo'>('planes');
  cargando = signal(true);
  guardando = signal(false);
  error = signal('');
  mensaje = signal('');

  monedas = signal<string[]>(['BOB', 'USD']);
  frecuencias = signal<string[]>(['MENSUAL', 'QUINCENAL', 'TRIMESTRAL']);
  estadosPlan = signal<string[]>(['ACTIVO', 'COMPLETADO', 'ANULADO']);
  metodosPago = signal<string[]>(['TRANSFERENCIA', 'EFECTIVO', 'CHEQUE', 'TARJETA', 'DEPOSITO', 'QR']);

  resumen = signal<ResumenCarteraPlanes | null>(null);
  planes = signal<PlanPagoUnidad[]>([]);
  seleccionado = signal<PlanPagoUnidad | null>(null);
  cuotaSeleccionada = signal<CuotaUnidad | null>(null);

  unidadesCatalogo = signal<UnidadComercial[]>([]);
  clientesCatalogo = signal<ClienteCRM[]>([]);

  filtroEstado = '';
  filtroMoneda = '';
  filtroSoloMora = false;

  nuevoPlan = this.crearFormularioPlan();

  cobroForm = {
    monto_abono: 0,
    metodo_pago: 'TRANSFERENCIA',
    referencia_pago: '',
    observacion_pago: '',
  };

  mostrarAnulacion = signal(false);
  motivoAnulacion = '';

  ngOnInit(): void {
    this.cargarTodo();
  }

  private crearFormularioPlan() {
    const hoy = new Date().toISOString().slice(0, 10);
    return {
      id_unidad: null as number | null,
      id_cliente: null as number | null,
      codigo: '',
      moneda: 'USD',
      monto_total: 0,
      cuota_inicial: 0,
      numero_cuotas: 12,
      frecuencia: 'MENSUAL',
      fecha_inicio: hoy,
      observaciones: '',
    };
  }

  get montoFinanciadoPreview(): number {
    const total = Number(this.nuevoPlan.monto_total || 0);
    const inicial = Number(this.nuevoPlan.cuota_inicial || 0);
    return Math.max(0, Number((total - inicial).toFixed(2)));
  }

  get cuotaEstimadaPreview(): number {
    const n = Number(this.nuevoPlan.numero_cuotas || 0);
    if (n <= 0 || this.montoFinanciadoPreview <= 0) return 0;
    return Math.floor((this.montoFinanciadoPreview / n) * 100) / 100;
  }

  alSeleccionarUnidad(): void {
    const idU = Number(this.nuevoPlan.id_unidad || 0);
    const unidad = this.unidadesCatalogo().find(u => u.id_unidad === idU);
    if (unidad) {
      if (unidad.precio_venta && Number(this.nuevoPlan.monto_total || 0) === 0) {
        this.nuevoPlan.monto_total = Number(unidad.precio_venta);
      }
      if (unidad.moneda_comercial) {
        this.nuevoPlan.moneda = unidad.moneda_comercial;
      }
    }
  }

  cargarTodo(): void {
    this.cargando.set(true);
    this.error.set('');
    const idEmpresa = this.auth.obtenerIdEmpresaActiva() || null;

    const unidades$ = this.esGestion
      ? this.comercialApi
          .listarUnidades({ limit: 100, id_empresa: idEmpresa || undefined })
          .pipe(catchError(() => of({ data: [] as UnidadComercial[], total: 0, page: 1, limit: 100 })))
      : of({ data: [] as UnidadComercial[], total: 0, page: 1, limit: 100 });

    const clientes$ = this.esGestion
      ? this.crmApi
          .listarClientes({
            tipo_cliente: 'CLIENTE',
            estado: 'ACTIVO',
            limit: 100,
            id_empresa: idEmpresa || undefined,
          })
          .pipe(catchError(() => of({ success: true, data: [] as ClienteCRM[], pagination: null })))
      : of({ success: true, data: [] as ClienteCRM[], pagination: null });

    forkJoin({
      catalogos: this.api.catalogos(),
      resumen: this.api.resumen({ id_empresa: idEmpresa }),
      planes: this.api.listar({
        estado: this.filtroEstado || undefined,
        moneda: this.filtroMoneda || undefined,
        solo_mora: this.filtroSoloMora,
        id_empresa: idEmpresa,
      }),
      unidades: unidades$,
      clientes: clientes$,
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: ({ catalogos, resumen, planes, unidades, clientes }) => {
          if (catalogos.data) {
            this.monedas.set(catalogos.data.monedas || ['BOB', 'USD']);
            this.frecuencias.set(catalogos.data.frecuencias || ['MENSUAL', 'QUINCENAL', 'TRIMESTRAL']);
            this.estadosPlan.set(catalogos.data.estados_plan || ['ACTIVO', 'COMPLETADO', 'ANULADO']);
            this.metodosPago.set(catalogos.data.metodos_pago || ['TRANSFERENCIA', 'EFECTIVO', 'QR']);
          }
          this.resumen.set(resumen.data || null);
          this.planes.set(planes.data || []);
          this.unidadesCatalogo.set(unidades.data || []);
          this.clientesCatalogo.set(clientes.data || []);
          this.cargando.set(false);
        },
        error: err => {
          this.error.set(err?.error?.detail || 'No se pudo cargar el módulo de planes de cuotas y cobros.');
          this.cargando.set(false);
        },
      });
  }

  filtrar(): void {
    this.cargando.set(true);
    this.error.set('');
    const idEmpresa = this.auth.obtenerIdEmpresaActiva() || null;
    forkJoin({
      resumen: this.api.resumen({ id_empresa: idEmpresa }),
      planes: this.api.listar({
        estado: this.filtroEstado || undefined,
        moneda: this.filtroMoneda || undefined,
        solo_mora: this.filtroSoloMora,
        id_empresa: idEmpresa,
      }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: ({ resumen, planes }) => {
          this.resumen.set(resumen.data || null);
          this.planes.set(planes.data || []);
          this.cargando.set(false);
        },
        error: err => {
          this.error.set(err?.error?.detail || 'No se pudo actualizar la lista de planes.');
          this.cargando.set(false);
        },
      });
  }

  verCronograma(plan: PlanPagoUnidad): void {
    this.error.set('');
    this.cuotaSeleccionada.set(null);
    this.mostrarAnulacion.set(false);
    this.motivoAnulacion = '';
    this.api
      .obtener(plan.id_plan_pago)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => this.seleccionado.set(res.data),
        error: err => this.error.set(err?.error?.detail || 'No se pudo cargar el cronograma de cuotas.'),
      });
  }

  crearPlan(): void {
    if (!this.esGestion || !this.nuevoPlan.id_unidad || !this.nuevoPlan.id_cliente) {
      this.error.set('Seleccione la unidad inmobiliaria y el cliente comprador.');
      return;
    }
    this.guardando.set(true);
    this.error.set('');
    this.mensaje.set('');

    this.api
      .crear({
        id_unidad: Number(this.nuevoPlan.id_unidad),
        id_cliente: Number(this.nuevoPlan.id_cliente),
        codigo: this.nuevoPlan.codigo.trim() || null,
        moneda: this.nuevoPlan.moneda,
        monto_total: Number(this.nuevoPlan.monto_total),
        cuota_inicial: Number(this.nuevoPlan.cuota_inicial || 0),
        numero_cuotas: Number(this.nuevoPlan.numero_cuotas),
        frecuencia: this.nuevoPlan.frecuencia,
        fecha_inicio: this.nuevoPlan.fecha_inicio,
        observaciones: this.nuevoPlan.observaciones.trim() || null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.guardando.set(false);
          this.mensaje.set(`Plan de pago ${res.data.codigo || '#' + res.data.id_plan_pago} generado con éxito.`);
          this.seleccionado.set(res.data);
          this.nuevoPlan = this.crearFormularioPlan();
          this.tab.set('planes');
          this.filtrar();
        },
        error: err => {
          this.guardando.set(false);
          this.error.set(err?.error?.detail || 'No se pudo crear el plan de cuotas.');
        },
      });
  }

  abrirCobro(cuota: CuotaUnidad): void {
    if (!this.esGestion) return;
    this.cuotaSeleccionada.set(cuota);
    this.cobroForm = {
      monto_abono: Number(cuota.saldo_cuota.toFixed(2)),
      metodo_pago: 'TRANSFERENCIA',
      referencia_pago: '',
      observacion_pago: '',
    };
    this.error.set('');
    this.mensaje.set('');
  }

  confirmarCobro(): void {
    const plan = this.seleccionado();
    const cuota = this.cuotaSeleccionada();
    if (!this.esGestion || !plan || !cuota) return;

    this.guardando.set(true);
    this.error.set('');
    this.mensaje.set('');

    this.api
      .registrarCobro(plan.id_plan_pago, cuota.id_cuota, {
        monto_abono: Number(this.cobroForm.monto_abono),
        metodo_pago: this.cobroForm.metodo_pago,
        referencia_pago: this.cobroForm.referencia_pago.trim() || null,
        observacion_pago: this.cobroForm.observacion_pago.trim() || null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.guardando.set(false);
          this.seleccionado.set(res.data);
          this.cuotaSeleccionada.set(null);
          this.mensaje.set(`Cobro registrado en la cuota #${cuota.numero_cuota}.`);
          this.filtrar();
        },
        error: err => {
          this.guardando.set(false);
          this.error.set(err?.error?.detail || 'No se pudo registrar el cobro.');
        },
      });
  }

  confirmarAnulacion(): void {
    const plan = this.seleccionado();
    if (!this.esGestion || !plan || !this.motivoAnulacion.trim()) {
      this.error.set('Indique el motivo de anulación del plan.');
      return;
    }
    this.guardando.set(true);
    this.error.set('');
    this.mensaje.set('');

    this.api
      .anular(plan.id_plan_pago, this.motivoAnulacion.trim())
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.guardando.set(false);
          this.seleccionado.set(res.data);
          this.mostrarAnulacion.set(false);
          this.motivoAnulacion = '';
          this.mensaje.set('Plan de pago anulado correctamente.');
          this.filtrar();
        },
        error: err => {
          this.guardando.set(false);
          this.error.set(err?.error?.detail || 'No se pudo anular el plan de pago.');
        },
      });
  }
}
