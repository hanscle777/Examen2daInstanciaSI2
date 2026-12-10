import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { environment } from '../../environments/environment';

export interface ReunionObra {
  id_reunion: number;
  id_empresa: number;
  id_obra: number;
  obra_codigo?: string | null;
  obra_nombre?: string | null;
  codigo: string | null;
  titulo: string;
  tipo_reunion: string;
  fecha_reunion: string;
  hora_inicio: string | null;
  ubicacion: string | null;
  participantes: string;
  agenda: string | null;
  acuerdos: string;
  observaciones: string | null;
  estado: 'PROGRAMADA' | 'ABIERTA' | 'CERRADA' | 'CANCELADA' | string;
  id_usuario_registro: number;
  creador_nombre?: string | null;
  id_usuario_cierre?: number | null;
  cerrador_nombre?: string | null;
  fecha_cierre?: string | null;
  creado_en: string;
  actualizado_en: string;
}

export interface ReunionObraPayload {
  id_obra: number;
  codigo?: string | null;
  titulo: string;
  tipo_reunion: string;
  fecha_reunion: string;
  hora_inicio?: string | null;
  ubicacion?: string | null;
  participantes: string;
  agenda?: string | null;
  acuerdos: string;
  observaciones?: string | null;
  estado?: string;
}

interface RespuestaApi<T> {
  success: boolean;
  data: T;
}

@Injectable({ providedIn: 'root' })
export class ReunionesObraService {
  private http = inject(HttpClient);
  private url = `${environment.apiUrl}/api/reuniones-obra`;

  catalogos() {
    return this.http.get<RespuestaApi<{ tipos_reunion: string[]; estados: string[] }>>(`${this.url}/catalogos`);
  }

  listar(filtros: {
    id_obra?: number | null;
    estado?: string;
    tipo_reunion?: string;
    fecha_desde?: string;
    fecha_hasta?: string;
    q?: string;
    id_empresa?: number | null;
  } = {}) {
    let params = new HttpParams();
    if (filtros.id_obra) params = params.set('id_obra', String(filtros.id_obra));
    if (filtros.estado) params = params.set('estado', filtros.estado);
    if (filtros.tipo_reunion) params = params.set('tipo_reunion', filtros.tipo_reunion);
    if (filtros.fecha_desde) params = params.set('fecha_desde', filtros.fecha_desde);
    if (filtros.fecha_hasta) params = params.set('fecha_hasta', filtros.fecha_hasta);
    if (filtros.q) params = params.set('q', filtros.q);
    if (filtros.id_empresa) params = params.set('id_empresa', String(filtros.id_empresa));
    return this.http.get<RespuestaApi<ReunionObra[]>>(this.url, { params });
  }

  obtener(idReunion: number) {
    return this.http.get<RespuestaApi<ReunionObra>>(`${this.url}/${idReunion}`);
  }

  registrar(payload: ReunionObraPayload) {
    return this.http.post<RespuestaApi<ReunionObra>>(this.url, payload);
  }

  actualizar(idReunion: number, payload: Partial<ReunionObraPayload>) {
    return this.http.put<RespuestaApi<ReunionObra>>(`${this.url}/${idReunion}`, payload);
  }

  cambiarEstado(idReunion: number, payload: { estado: string; acuerdos?: string; observaciones?: string | null }) {
    return this.http.patch<RespuestaApi<ReunionObra>>(`${this.url}/${idReunion}/estado`, payload);
  }
}
