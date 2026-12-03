# Rediseño UI/UX de SecureAccess
Rama: codex/secureaccess-ui. Entrega local por fases. Verificación: Django check, pytest y revisión visual responsiva.
Referencia: maqueta del usuario y brief «Rediseño integral UI/UX de SecureAccess». Las cifras de la maqueta no son datos.

## Specs

- S1. «Definir paleta de colores y Design System».
- S2. «Implementar sidebar colapsable» e «Implementar header y menú de perfil».
- S3. «Rediseñar dashboard administrativo» y «Rediseñar dashboard del usuario común».
- S4. «Rediseñar tabla de usuarios», «Rediseñar formularios de creación y edición» y «Rediseñar roles y permisos».
- S5. «Rediseñar auditoría», «Rediseñar mi cuenta», «Rediseñar inicio de sesión» y «Rediseñar páginas de error».
- S6. «Comprobar diseño responsive» y «Ejecutar pruebas funcionales y de seguridad».
- S7. «Conserva las rutas, nombres de URL, permisos y mecanismos de autenticación.» «No inventes datos estadísticos ni funcionalidades que no estén implementadas.»

- S8. «Sí, pero es que creo que te estabas confundiendo poniendo varios, o sea información que debería ir en el dashboard en mi cuenta. Por favor, corrige eso, ¿sí? Ya que quiero el dashboard que se vea como la captura que te envío aquí. Por favor»

- S9. «directo al Login y si cierro seccion igual directo al login»; «que salga en toda la pantalla ese login»; «para motrar la contraseña usa el icono del ojo».

## Tasks

- T1 — S1, S7 · inline · completado en esta entrega local: tokens CSS y adopción en los estilos comunes.
- T2 — S2, S7 · inline · completado en la entrega de navegación: barra lateral, cabecera y perfil.
- T3 — S3, S7 · inline · paneles, indicadores y actividad real implementados; riesgo 2 (visibilidad de datos administrativos), verificación independiente realizada.
- T4 — S4, S7 · inline · entrega visual verificada: directorio, formularios y roles. Conteos globales por rol no incluidos; el listado cuenta solo las cuentas asignables.
- T5 — S5, S7 · inline · implementado y verificado: auditoría, perfil, contraseña, login, errores y avisos públicos.
- T6 — S6, S7 · verificado: revisión transversal en Chrome, corrección de foco y suite completa en PostgreSQL aislado.

- T7 — S3, S7, S8 · inline · implementado: separación de Inicio y Mi cuenta; prueba funcional e independiente aprobadas. Riesgo 2: nueva ruta con datos administrativos, conserva el control existente.

- T8 — S7, S9 · verificado: entrada, cierre de sesión y login a pantalla completa; sin modificar la validación ni la eliminación de sesión.

## Log

- L1: «perfecto ahora si vamos arreglar para que visual se vea mucho mas bonito si porfavor» y lista de alcance en S1–S6.
- L2: base inspeccionada: Django Templates con base compartida, perfiles en /panel/ y estilos locales. No se modifica .vscode ni se publica a GitHub. Espejo Engram pendiente: dos proyectos candidatos.
- L3: contraste de seis pares validado (se corrigió el texto de error tras la primera medición), Django check sin incidencias, pytest 22 aprobadas y 65 omitidas por requerir integración. Verificación visual en navegador pendiente.
- L4: shell autenticado, navegación por permisos existentes y cierre por POST/CSRF conservado. Prueba de plantilla: RED antes del cambio, 2/2 luego. Chrome con cuenta ficticia: escritorio y ancho móvil, controles, Escape, almacenamiento visual y ausencia de desbordamiento. Django check sin problemas, Ruff correcto, pytest 24 pasan y 65 omitidas. La revisión visual de todas las pantallas sigue pendiente.
- L5: el panel usa la decisión de visibilidad existente y no ejecuta consultas nuevas ni muestra cifras de la maqueta. Dos pruebas RED/GREEN; 26 pasan y 65 omiten integración. Chrome confirmó cuatro variantes de perfil y ancho con datos ficticios, sin desbordamiento.
- L6: resumen con cuentas gestionables, roles configurados, últimos siete días de autenticación y hasta seis eventos de auditoría. Se verificó el bloqueo del actor vigente, el alcance de cuentas y los casos sin autorización. 98 pruebas en PostgreSQL aislado; verificador independiente 17/17; Chrome escritorio y móvil. Sin cambios de esquema ni publicación. Gráficos nativos accesibles para estos datos; no preparado el gráfico por rol.
- L7: revisión de 510d244 aprobada y acuse nativo registrado. Pendientes no bloqueantes separados: ordenar eventos explícitamente, desacoplar la visibilidad de auditoría del gráfico, evitar pruebas dependientes de hora real y decidir fallback para timeout de auditoría.
- L8: directorio con iniciales y nombres, correo visible al desplazar la tabla, filtros y estados vacíos diferenciados. Las rutas, los permisos y los formularios de cambio de estado con CSRF no se tocaron. Dos pruebas RED/GREEN; 100 pruebas en PostgreSQL aislado, Chrome de escritorio y móvil, Django check, Ruff y diff check.
- L9: formularios agrupados con columnas adaptables, estado de solo lectura en edición, errores de Django junto al campo y mostrar/ocultar solo en alta. No cambia el backend, CSRF ni la política de contraseñas. Dos comprobaciones de plantilla; 102 pruebas en PostgreSQL aislado y cuatro renderizados Chromium (alta/edición en escritorio/móvil).
- L10: catálogo de roles dividido de la asignación, distintivos, conteo del listado realmente asignable y formulario con aviso de cierre de sesiones. Se conservan rutas, valores del selector, método POST, CSRF y reglas RBAC. 104 pruebas en PostgreSQL aislado; cuatro comprobaciones Chrome (listado y formulario en escritorio y móvil).
- L11: Auditoría de solo lectura con contador de resultados, rango de página, resultados explícitos con icono y texto, y filas adaptadas a móvil. Conserva filtro, paginación, metadatos previamente visibles y autorización. 106 pruebas en PostgreSQL aislado; Chrome en escritorio, tableta y móvil con una IPv6 larga.
- L12: perfil reutilizable con iniciales y datos de solo lectura, sección de seguridad separada y aviso de cierre de otras sesiones al cambiar contraseña. Se mantienen campos, POST, CSRF, reglas, ruta y backend de autenticación. 108 pruebas en PostgreSQL aislado, cuatro variantes en Chrome e inspección de Django/Ruff.
- L13: «Sí, pero es que creo que te estabas confundiendo poniendo varios, o sea información que debería ir en el dashboard en mi cuenta. Por favor, corrige eso, ¿sí? Ya que quiero el dashboard que se vea como la captura que te envío aquí. Por favor».
- L14: /panel/ conserva Mi cuenta y /panel/inicio/ se protege con la misma revalidación de la vista administrativa. La maqueta dirige la composición, no aporta datos. El gráfico ofrece las cifras por día en una tabla expandible.
- L15: verificación independiente de 25 casos sin bloqueadores, 110 pruebas en PostgreSQL aislado, Chrome en 1366/928/390. La ruta personal no consulta la bitácora y la nueva ruta no incluye el perfil. No cambia el destino de inicio de sesión ni se publica.
- L16: login con composición propia, formulario y protecciones existentes, visibilidad de contraseña desde el control local y prioridad al formulario en móvil. 403/404/500 y avisos comparten presentación pública y no requieren recuperar el usuario. Se confirmaron estados HTTP y 113 pruebas en PostgreSQL aislado; Chrome verificó login y 500 en móvil y escritorio.
- L17: verificación transversal de 16 vistas y 5 anchos (320, 390, 768, 928 y 1440 px): 80 combinaciones sin fallos en las comprobaciones definidas de ancho, etiquetas, foco visible seleccionado, un encabezado principal, IDs únicos, controles y contraste muestreado. La primera pasada estable reprodujo la pérdida del contorno de foco en el buscador de Roles en los cinco tamaños; se restauró con el selector compartido de filtros y se repitieron las 80 combinaciones. Ruff, Django check, migraciones sin cambios y 113 pruebas en PostgreSQL aislado. No equivale a certificación WCAG ni revisión completa con lectores de pantalla u otros motores; no se incluyeron conteos globales por rol.
- L18: se elimina la portada intermedia. La raíz redirige al login o a Mi cuenta si ya existe sesión; el logout sigue siendo POST con CSRF y apunta al login. El ojo conserva el nombre accesible, alterna sus dos iconos y vuelve a enmascarar al salir. Chrome verificó login y alta en dos anchos; 113 pruebas en PostgreSQL aislado. Sin publicación posterior a ad96db7.
