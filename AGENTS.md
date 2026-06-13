# Nexia

## Descripcion del proyecto

Nexia es un agente inteligente de atencion al cliente para una empresa del sector retail especializada en productos electronicos, incluyendo celulares, computadores, televisores y accesorios tecnologicos.

El objetivo del agente es asistir a los clientes durante el proceso de compra y postventa, utilizando inteligencia artificial generativa y herramientas integradas para resolver solicitudes de forma autonoma.

## Stack tecnologico

- Python
- FastAPI
- React

## Dominios principales

- `src/agents`: logica agentes, orquestacion, estado y nodos de ejecucion.
- `src/api`: backend y capa de integracion para exponer servicios y herramientas.
- `src/web`: interfaz web para los canales digitales.
- `src/core`: utilidades y piezas compartidas entre modulos.

## Estructura actual

```text
src/
  agents/
  api/
  core/
  web/
```

## Enrutamiento por contexto

Cuando una solicitud se centre en un area especifica, revisar primero el `AGENTS.md` mas cercano al modulo afectado:

- `src/agents/AGENTS.md`: cambios sobre comportamiento del agente, flujos, herramientas, memoria, estado o nodos.
- `src/api/AGENTS.md`: cambios sobre endpoints, contratos backend, integraciones y exposicion de servicios.
- `src/web/AGENTS.md`: cambios sobre interfaz React, experiencia de usuario y consumo de APIs.

Si una tarea cruza varias capas, usar este orden de lectura:

1. Este `AGENTS.md` raiz para entender el panorama general.
2. El `AGENTS.md` del modulo principal afectado.
3. Los `AGENTS.md` de los modulos relacionados si la tarea implica integracion entre agente, backend y web.

## Criterios de trabajo

- Mantener separadas las responsabilidades entre agente, API y frontend.
- Favorecer integraciones claras entre el agente y el backend.
- Diseñar la web como consumidor del backend y punto de interaccion del cliente.
- Documentar decisiones nuevas en el `AGENTS.md` del modulo correspondiente cuando cambie su responsabilidad.
