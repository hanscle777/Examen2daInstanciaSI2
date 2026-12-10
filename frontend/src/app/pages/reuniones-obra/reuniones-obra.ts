import { CommonModule } from '@angular/common';
import { Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { catchError, forkJoin, of } from 'rxjs';
import { EmptyStateComponent } from '../../components/ui/empty-state';
import { StatusBadgeComponent } from '../../components/ui/status-badge';
import { AuthService } from '../../services/auth';
import { ContextoOperativo } from '../../services/contexto-operativo';
import { Proyecto, ProyectosService } from '../../services/proyectos';
import { ReunionObra, ReunionesObraService } from '../../services/reuniones-obra.service';

@Component({
  standalone: true,
  selector: 'app-reuniones-obra',
  imports: [CommonModule, FormsModule, EmptyStateComponent, StatusBadgeComponent],
  templateUrl: './reuniones-obra.html',
  styleUrl: './reuniones-obra.css',
})
export class ReunionesObraComponent implements OnInit {
  private api = inject(ReunionesObraService);
  private proyectosApi = inject(ProyectosService);
  private auth = inject(AuthService);
  private contexto = inject(ContextoOperativo);
  private route = inject(ActivatedRoute);
  private destroyRef = inject(DestroyRef);

  readonly rol = this.auth.obtenerRolNormalizado();
  readonly puedeEscribir =
    ['ADMINISTRADOR', 'ADMINISTRADOR_EMPRESA', 'JEFE_DE_OBRA', 'SUPERVISOR_OBRA'].includes(this.rol) ||
    this.auth.hasAnyPermission(['Modificar_obras', 'Registrar_obras']);

  tab = signal<'listado' | 'formulario'>('listado');
  cargando = signal(true);
  guardando = signal(false);
  error = signal('');
  mensaje = signal('');

  obras = signal<Proyecto[]>([]);
  tiposReunion = signal<string[]>(['COMITE_OBRA', 'TECNICA', 'SEGURIDAD', 'COORDINACION', 'CIERRE']);
  estados = signal<string[]>(['PROGRAMADA', 'ABIERTA', 'CERRADA', 'CANCELADA']);
  reuniones = signal<ReunionObra[]>([]);
  seleccionada = signal<ReunionObra | null>(null);
  editandoId = signal<number | null>(null);

  filtroObra: number | null = null;
  filtroEstado = '';
  filtroTipo = '';
  filtroTexto = '';

  form = this.crearFormularioBase();
  acuerdosCierre = '';
  obsCambioEstado = '';

  readonly totalProgramadasAbiertas = computed(
    () => this.reuniones().filter(r => r.estado === 'PROGRAMADA' || r.estado === 'ABIERTA').length,
  );
  readonly totalCerradas = computed(
    () => this.reuniones().filter(r => r.estado === 'CERRADA').length,
  );

  ngOnInit(): void {
    const idRuta = Number(this.route.snapshot.paramMap.get('id') || 0);
    if (idRuta > 0) {
      this.filtroObra = idRuta;
      this.form.id_obra = idRuta;
    } else if (this.contexto.obra?.id_obra) {
      this.filtroObra = this.contexto.obra.id_obra;
      this.form.id_obra = this.contexto.obra.id_obra;
    }
    this.cargarDatosIniciales();
  }

  private crearFormularioBase() {
    const hoy = new Date().toISOString().slice(0, 10);
    return {
      id_obra: this.filtroObra,
      codigo: '',
      titulo: '',
      tipo_reunion: 'COMITE_OBRA',
      fecha_reunion: hoy,
      hora_inicio: '09:00',
      ubicacion: '',
      participantes: '',
      agenda: '',
      acuerdos: '',
      observaciones: '',
      estado: 'PROGRAMADA',
    };
  }

  etiquetaTipo(tipo: string): string {
    const mapa: Record<string, string> = {
      COMITE_OBRA: 'Comité de obra',
      TECNICA: 'Reunión técnica',
      SEGURIDAD: 'Seguridad industrial',
      COORDINACION: 'Coordinación',
      CIERRE: 'Cierre de etapa',
    };
    return mapa[tipo] || tipo;
  }

  cargarDatosIniciales(): void {
    this.cargando.set(true);
    this.error.set('');
    const idEmpresa = this.rol === 'ADMINISTRADOR' ? this.auth.obtenerIdEmpresaActiva() : null;

    forkJoin({
      catalogos: this.api.catalogos().pipe(
        catchError(() =>
          of({
            success: true,
            data: {
              tipos_reunion: ['COMITE_OBRA', 'TECNICA', 'SEGURIDAD', 'COORDINACION', 'CIERRE'],
              estados: ['PROGRAMADA', 'ABIERTA', 'CERRADA', 'CANCELADA'],
            },
          }),
        ),
      ),
      obras: this.proyectosApi.listarProyectos().pipe(catchError(() => of({ success: true, data: [] as Proyecto[] }))),
      reuniones: this.api.listar({
        id_obra: this.filtroObra,
        estado: this.filtroEstado || undefined,
        tipo_reunion: this.filtroTipo || undefined,
        q: this.filtroTexto.trim() || undefined,
        id_empresa: idEmpresa,
      }),
    })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: ({ catalogos, obras, reuniones }) => {
          if (catalogos.data?.tipos_reunion?.length) this.tiposReunion.set(catalogos.data.tipos_reunion);
          if (catalogos.data?.estados?.length) this.estados.set(catalogos.data.estados);
          this.obras.set(obras.data || []);
          this.reuniones.set(reuniones.data || []);
          this.cargando.set(false);
        },
        error: err => {
          this.error.set(err?.error?.detail || 'No se pudieron cargar las reuniones de obra.');
          this.cargando.set(false);
        },
      });
  }

  buscar(): void {
    this.cargando.set(true);
    this.error.set('');
    const idEmpresa = this.rol === 'ADMINISTRADOR' ? this.auth.obtenerIdEmpresaActiva() : null;
    this.api
      .listar({
        id_obra: this.filtroObra,
        estado: this.filtroEstado || undefined,
        tipo_reunion: this.filtroTipo || undefined,
        q: this.filtroTexto.trim() || undefined,
        id_empresa: idEmpresa,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.reuniones.set(res.data || []);
          this.cargando.set(false);
        },
        error: err => {
          this.error.set(err?.error?.detail || 'No se pudo actualizar el listado de reuniones.');
          this.cargando.set(false);
        },
      });
  }

  nuevaReunion(): void {
    this.editandoId.set(null);
    this.form = this.crearFormularioBase();
    this.error.set('');
    this.mensaje.set('');
    this.tab.set('formulario');
  }

  prepararEdicion(item: ReunionObra): void {
    if (!this.puedeEscribir || item.estado === 'CERRADA' || item.estado === 'CANCELADA') return;
    this.editandoId.set(item.id_reunion);
    this.form = {
      id_obra: item.id_obra,
      codigo: item.codigo || '',
      titulo: item.titulo,
      tipo_reunion: item.tipo_reunion,
      fecha_reunion: item.fecha_reunion,
      hora_inicio: item.hora_inicio || '',
      ubicacion: item.ubicacion || '',
      participantes: item.participantes,
      agenda: item.agenda || '',
      acuerdos: item.acuerdos,
      observaciones: item.observaciones || '',
      estado: item.estado,
    };
    this.error.set('');
    this.mensaje.set('');
    this.tab.set('formulario');
  }

  verDetalle(item: ReunionObra): void {
    this.error.set('');
    this.api
      .obtener(item.id_reunion)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.seleccionada.set(res.data);
          this.acuerdosCierre = res.data.acuerdos || '';
          this.obsCambioEstado = res.data.observaciones || '';
        },
        error: err => this.error.set(err?.error?.detail || 'No se pudo cargar el detalle de la minuta.'),
      });
  }

  guardar(): void {
    if (!this.puedeEscribir || !this.form.id_obra) {
      this.error.set('Seleccione una obra válida para registrar la reunión.');
      return;
    }
    this.guardando.set(true);
    this.error.set('');
    this.mensaje.set('');

    const payload = {
      id_obra: Number(this.form.id_obra),
      codigo: this.form.codigo.trim() || null,
      titulo: this.form.titulo.trim(),
      tipo_reunion: this.form.tipo_reunion,
      fecha_reunion: this.form.fecha_reunion,
      hora_inicio: this.form.hora_inicio.trim() || null,
      ubicacion: this.form.ubicacion.trim() || null,
      participantes: this.form.participantes.trim(),
      agenda: this.form.agenda.trim() || null,
      acuerdos: this.form.acuerdos.trim(),
      observaciones: this.form.observaciones.trim() || null,
      estado: this.form.estado,
    };

    const idEdicion = this.editandoId();
    const peticion$ = idEdicion ? this.api.actualizar(idEdicion, payload) : this.api.registrar(payload);

    peticion$.pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: res => {
        this.guardando.set(false);
        this.mensaje.set(
          idEdicion ? 'Minuta de reunión actualizada correctamente.' : 'Reunión de obra registrada correctamente.',
        );
        this.seleccionada.set(res.data);
        this.editandoId.set(null);
        this.tab.set('listado');
        this.buscar();
      },
      error: err => {
        this.guardando.set(false);
        this.error.set(err?.error?.detail || 'No se pudo guardar la reunión de obra.');
      },
    });
  }

  cambiarEstado(nuevoEstado: string): void {
    const sel = this.seleccionada();
    if (!sel || !this.puedeEscribir) return;
    this.error.set('');
    this.mensaje.set('');

    this.api
      .cambiarEstado(sel.id_reunion, {
        estado: nuevoEstado,
        acuerdos: nuevoEstado === 'CERRADA' ? this.acuerdosCierre.trim() || sel.acuerdos : undefined,
        observaciones: this.obsCambioEstado.trim() || null,
      })
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: res => {
          this.seleccionada.set(res.data);
          this.mensaje.set(`Estado de la reunión actualizado a ${nuevoEstado}.`);
          this.buscar();
        },
        error: err => this.error.set(err?.error?.detail || 'No se pudo actualizar el estado de la reunión.'),
      });
  }
}
