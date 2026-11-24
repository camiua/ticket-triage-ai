# Aprendizajes

Problemas resueltos y lecciones aprendidas durante el proyecto. Se actualiza al cerrar cada nivel (`.specify/2_plan.md` §2.10).

# T-0.13 --- Medición de un LLM local

## Objetivo

Evaluar un modelo de lenguaje ejecutado localmente mediante Ollama,
utilizando cinco tickets de ejemplo. Registrar el tiempo de respuesta y
observar la calidad del español y la utilidad de las clasificaciones
generadas.

## Entorno de prueba

-   Herramienta: Ollama
-   Versión de Ollama: 0.40.18
-   Modelo propuesto en la prueba: Qwen 2.5 3B (`qwen2.5:3b`)
-   Tipo de prueba: interacción directa desde la línea de comandos con
    `ollama run`
-   Número de tickets: 5
-   Idioma de las respuestas: español

> Nota: confirmar que el modelo descargado y ejecutado fue exactamente
> `qwen2.5:3b` antes de cerrar la documentación.

## Metodología

Se enviaron cinco tickets de ejemplo al modelo. Para cada uno se utilizó
la misma instrucción: identificar categoría, prioridad (baja, media,
alta o crítica), equipo recomendado, motivo de la clasificación y
resumen breve. Se solicitó una respuesta en español claro y profesional
y que no se inventara información ausente del ticket.

El tiempo se midió desde el envío del ticket hasta que el modelo terminó
de generar la respuesta.

## Resultados de velocidad

  Ticket      Caso                                                 Tiempo de respuesta
  ----------- -------------------------------------------------- ---------------------
  1           Problema de acceso a una cuenta                                  16,00 s
  2           Caída de la plataforma para varios departamentos                  5,90 s
  3           Cobro duplicado                                                   5,00 s
  4           Desconexiones de VPN                                              4,50 s
  5           Solicitud de cambio de correo corporativo                         4,26 s
  **Media**   **5 tickets**                                                 **7,13 s**

La media se calculó con las cinco mediciones: (16 + 5,90 + 5 + 4,50 +
4,26) / 5 = 7,132 segundos.

El primer ticket tuvo el tiempo más alto (16 segundos). Los cuatro
siguientes tardaron entre 4,26 y 5,90 segundos. Una posible explicación
es que la primera consulta incluyera el tiempo de carga inicial del
modelo en memoria, pero esta causa no se ha confirmado. Para comprobarlo
habría que repetir las mediciones distinguiendo una primera ejecución en
frío de consultas posteriores.

## Observaciones sobre las respuestas

### Ticket 1 --- Acceso a una cuenta

-   Categoría propuesta: soporte de cuenta.
-   Prioridad propuesta: alta.
-   El modelo identificó que el usuario no podía acceder pese a intentar
    restablecer la contraseña.
-   La explicación es comprensible, aunque la frase «alto riesgo para la
    operación de la cuenta» resulta algo imprecisa.

### Ticket 2 --- Caída de la plataforma

-   Categoría propuesta: infraestructura o servicio.
-   Prioridad propuesta: alta.
-   El modelo reconoció que la incidencia afectaba a varios
    departamentos y detenía las operaciones.
-   Observación: conviene revisar si, según las reglas de Syntax, una
    caída general con operaciones completamente detenidas debería
    clasificarse como crítica y no como alta.

### Ticket 3 --- Cobro duplicado

-   Categoría propuesta: facturación o cobranza.
-   Prioridad propuesta: media.
-   El modelo identificó correctamente el cobro duplicado y la solicitud
    de devolución.
-   Observación de redacción: utilizó «no considera un alto riesgo»; una
    formulación más natural sería «no se considera un riesgo alto».

### Ticket 4 --- Desconexiones de VPN

-   Categoría propuesta: conexión de red o problemas de VPN.
-   Prioridad propuesta: media.
-   El modelo distinguió que el empleado conservaba acceso a Internet,
    pero perdía el acceso a recursos internos.
-   La explicación y el resumen son comprensibles.

### Ticket 5 --- Cambio de correo corporativo

-   Categoría propuesta: configuración de perfil o cambio de dirección
    de correo.
-   Prioridad propuesta: baja.
-   El modelo distinguió una solicitud administrativa de una incidencia
    que impide trabajar.
-   La respuesta es comprensible y coherente con la información del
    ticket.

## Evaluación general

### Velocidad

El tiempo medio observado fue de 7,13 segundos por ticket. La primera
respuesta fue considerablemente más lenta que las cuatro siguientes. Es
necesario repetir la prueba para determinar si la diferencia se debe a
la carga inicial del modelo o a otros factores.

### Calidad del español

Las cinco respuestas fueron comprensibles y mantuvieron un tono
generalmente profesional. Se observaron algunas construcciones poco
naturales o gramaticalmente mejorables, por lo que la calidad del
español puede considerarse funcional, pero no perfecta.

### Calidad de la clasificación

El modelo diferenció los cinco tipos de solicitudes e incidencias y
propuso prioridades distintas. Sin embargo, no se puede determinar la
exactitud real de las prioridades ni de los equipos asignados sin
disponer de las categorías, reglas de prioridad y estructura de equipos
oficiales de Syntax.

En particular, la caída de la plataforma que detenía las operaciones fue
clasificada como prioridad alta. Este caso debería contrastarse con los
criterios del cliente.

### Limitaciones de la prueba

-   Se utilizaron cinco tickets de ejemplo, no un conjunto de datos real
    de Syntax.
-   No se dispone todavía de las reglas oficiales de clasificación y
    prioridad.
-   Los nombres de los equipos fueron sugeridos por el modelo y no están
    verificados.
-   La medición fue manual y puede incluir pequeñas variaciones.
-   No se separó el tiempo de carga inicial del tiempo de generación.
-   Una prueba de cinco ejemplos no permite concluir que el modelo tenga
    una precisión general determinada.

## Conclusión y próximos pasos

En esta prueba, Qwen 2.5 3B mediante Ollama pudo analizar cinco tickets
y generar propuestas de categoría, prioridad, equipo, motivo y resumen
en español. El tiempo medio observado fue de 7,13 segundos.

Los resultados indican que el modelo puede ser útil como referencia
exploratoria, pero esta prueba no demuestra que sustituya al
clasificador de Machine Learning que se entrenará con los tickets
etiquetados del proyecto.

Próximos pasos recomendados:

1.  Confirmar las reglas de categoría y prioridad con Syntax.
2.  Repetir la prueba para separar el tiempo de carga inicial del tiempo
    habitual de respuesta.
3.  Contrastar las respuestas con etiquetas de referencia acordadas por
    el equipo.
4.  Utilizar estos resultados como evidencia para decidir si merece la
    pena seguir evaluando un LLM local.
