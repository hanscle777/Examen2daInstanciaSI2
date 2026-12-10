import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { environment } from '../../environments/environment';

export interface CuotaUnidad {
  id_cuota: number;
  id_plan_pago: number;
  numero_cuota: number;
  fecha_vencimiento: string;
  monto_programado: number;
  monto_pagado: number;
  saldo_cuota: number;
  estado: string;
  estado_efectivo: string;
  en_mora: boolean;
  fecha_ultimo_pago: string | null;
  metodo_pago: string | null;
  referencia_pago: string | null;
  observacion_pago: string | null;
  id_usuario_cobro: number | null;
  cobrador_nombre?: string | null;
}

export interface PlanPagoUnidad {
  id_plan_pago: number;
  id_empresa: number;
  id_unidad: number;
  unidad_codigo?: string;
  unidad_nombre?: string;
  id_obra: number;
  obra_codigo?: string;
  obra_nombre?: string;
  id_cliente: number;
  cliente_nombre?: string;
  cliente_ci?: string;
  cliente_email?: string;
  codigo: string | null;
  moneda: 'BOB' | 'USD' | string;
  monto_total: number;
  cuota_inicial: number;
  monto_financiado: number;
  total_cobrado_cuotas: number;
  total_recaudado: number;
  saldo_pendiente: number;
  monto_en_mora: number;
  numero_cuotas: number;
  cuotas_pagadas: number;
  cuotas_vencidas: number;
  tiene_mora: boolean;
  porcentaje_cobro_cuotas: number;
  frecuencia: string;
  fecha_inicio: string;
  estado: 'ACTIVO' | 'COMPLETADO' | 'ANULADO' | string;
  observaciones: string | null;
  motivo_anulacion: string | null;
  creador_nombre?: string | null;
  creado_en: string;
  actualizado_en: string;
  cuotas?: CuotaUnidad[];
}

export interface ResumenMonedaCartera {
  moneda: string;
  cantidad_planes: number;
  monto_total_pactado: number;
  total_cuotas_iniciales: number;
  total_financiado: number;
  total_cobrado_cuotas: number;
  total_recaudado: number;
  saldo_por_cobrar: number;
  monto_en_mora: number;
  cuotas_vencidas: number;
}

export interface ResumenCarteraPlanes {
  fecha_corte: string;
  planes_activos: number;
  planes_completados: number;
  planes_anulados: number;
  planes_con_mora: number;
  por_moneda: ResumenMonedaCartera[];
}

interface RespuestaApi<T> {
  success: boolean;
  data: T;
}

@Injectable({ providedIn: 'root' })
export class PlanesPagoService {
  private http = inject(HttpClient);
  private url = `${environment.apiUrl}/api/planes-pago`;

  catalogos() {
    return this.http.get<
      RespuestaApi<{
        monedas: string[];
        frecuencias: string[];
        estados_plan: string[];
        estados_cuota: string[];
        metodos_pago: string[];
      }>
    >(`${this.url}/catalogos`);
  }

  resumen(filtros: { id_obra?: number | null; id_empresa?: number | null } = {}) {
    let params = new HttpParams();
    if (filtros.id_obra) params = params.set('id_obra', String(filtros.id_obra));
    if (filtros.id_empresa) params = params.set('id_empresa', String(filtros.id_empresa));
    return this.http.get<RespuestaApi<ResumenCarteraPlanes>>(`${this.url}/resumen`, { params });
  }

  listar(filtros: {
    id_obra?: number | null;
    id_unidad?: number | null;
    id_cliente?: number | null;
    estado?: string;
    moneda?: string;
    solo_mora?: boolean;
    id_empresa?: number | null;
  } = {}) {
    let params = new HttpParams();
    if (filtros.id_obra) params = params.set('id_obra', String(filtros.id_obra));
    if (filtros.id_unidad) params = params.set('id_unidad', String(filtros.id_unidad));
    if (filtros.id_cliente) params = params.set('id_cliente', String(filtros.id_cliente));
    if (filtros.estado) params = params.set('estado', filtros.estado);
    if (filtros.moneda) params = params.set('moneda', filtros.moneda);
    if (filtros.solo_mora) params = params.set('solo_mora', 'true');
    if (filtros.id_empresa) params = params.set('id_empresa', String(filtros.id_empresa));
    return this.http.get<RespuestaApi<PlanPagoUnidad[]>>(this.url, { params });
  }

  obtener(idPlanPago: number) {
    return this.http.get<RespuestaApi<PlanPagoUnidad>>(`${this.url}/${idPlanPago}`);
  }

  crear(payload: {
    id_unidad: number;
    id_cliente: number;
    codigo?: string | null;
    moneda: string;
    monto_total: number;
    cuota_inicial: number;
    numero_cuotas: number;
    frecuencia: string;
    fecha_inicio: string;
    observaciones?: string | null;
  }) {
    return this.http.post<RespuestaApi<PlanPagoUnidad>>(this.url, payload);
  }

  registrarCobro(
    idPlanPago: number,
    idCuota: number,
    payload: {
      monto_abono: number;
      metodo_pago: string;
      referencia_pago?: string | null;
      observacion_pago?: string | null;
    },
  ) {
    return this.http.post<RespuestaApi<PlanPagoUnidad>>(
      `${this.url}/${idPlanPago}/cuotas/${idCuota}/cobros`,
      payload,
    );
  }

  anular(idPlanPago: number, motivo: string) {
    return this.http.patch<RespuestaApi<PlanPagoUnidad>>(`${this.url}/${idPlanPago}/anular`, { motivo });
  }
}
